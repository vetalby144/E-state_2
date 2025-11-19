from flask import Flask, render_template, redirect, url_for, request, flash, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from config import Config

# ----------------------
#   APP + CONFIG
# ----------------------
app = Flask(__name__)
app.config.from_object(Config)

db = SQLAlchemy(app)


# ----------------------
#   MODEL: User
# ----------------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), default="user")  # "user" або "admin"


# ----------------------
#   ROUTES
# ----------------------

@app.route("/")
def index():
    return render_template("index.html")


# === REGISTER ===
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":

        username = request.form.get("username")
        email = request.form.get("email")
        password = request.form.get("password")
        role = request.form.get("role")  # <-- роль тепер обирається вручну

        if not username or not email or not password or not role:
            flash("Заповніть усі поля!", "danger")
            return redirect(url_for("register"))

        if User.query.filter_by(email=email).first():
            flash("Користувач з таким email вже існує!", "warning")
            return redirect(url_for("register"))

        hashed_password = generate_password_hash(password)

        user = User(
            username=username,
            email=email,
            password=hashed_password,
            role=role
        )

        db.session.add(user)
        db.session.commit()

        flash("Реєстрація успішна!", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


# === LOGIN ===
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":

        username = request.form.get("username")
        password = request.form.get("password")

        # Перевірка користувача
        user = User.query.filter_by(username=username).first()

        if not user:
            flash("Користувача з таким логіном не знайдено!", "danger")
            return redirect(url_for("login"))

        # Перевірка пароля
        if not check_password_hash(user.password, password):
            flash("Невірний пароль!", "danger")
            return redirect(url_for("login"))

        # Успішний вхід
        session["user_id"] = user.id
        session["role"] = user.role

        flash("Вхід виконано!", "success")

        if user.role == "admin":
            return redirect(url_for("admin_home"))
        else:
            return redirect(url_for("user_home"))

    return render_template("login.html")


# === LOGOUT ===
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


# === USER HOME ===
@app.route("/user_home")
def user_home():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") == "admin":
        return redirect(url_for("admin_home"))

    user = User.query.get(session["user_id"])
    return render_template("user_home.html", user=user)


# === ADMIN HOME ===
@app.route("/admin_home")
def admin_home():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "admin":
        flash("Доступ заборонено!", "danger")
        return redirect(url_for("index"))

    user = User.query.get(session["user_id"])
    return render_template("admin_home.html", user=user)


# ----------------------
#   CLI: create admin
# ----------------------
@app.cli.command("create-admin")
def create_admin():
    """Створення адміністратора з консолі"""

    username = input("Логін адміністратора: ").strip()
    email = input("Email адміністратора: ").strip()
    password = input("Пароль: ").strip()

    if User.query.filter_by(email=email).first():
        print("❌ Користувач з таким email вже існує!")
        return

    admin = User(
        username=username,
        email=email,
        password=generate_password_hash(password),
        role="admin"
    )

    db.session.add(admin)
    db.session.commit()

    print("✅ Адміністратора створено!")


# ----------------------
#   RUN APP
# ----------------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
