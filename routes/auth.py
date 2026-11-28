import re

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user

from extensions import bcrypt, db
from models import User
from services import create_default_categories

auth = Blueprint("auth", __name__)

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def safe_next(target):
    """Only allow redirects to pages on this site."""
    if (target and target.startswith("/") and not target.startswith("//")
            and "\\" not in target and target.isprintable()):
        return target
    return url_for("dashboard.index")


@auth.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        error = None

        if not name or len(name) > 100:
            error = "Enter your name (up to 100 characters)."
        elif len(email) > 150 or not EMAIL_PATTERN.match(email):
            error = "Enter a valid email address."
        elif len(password) < 8 or len(password.encode()) > 72:
            error = "Password must be 8 to 72 characters."
        elif password != request.form.get("confirm_password", ""):
            error = "Passwords do not match."
        elif User.first(email=email):
            error = "An account with that email already exists."

        if error is None:
            user = User(
                name=name, email=email,
                password_hash=bcrypt.generate_password_hash(password).decode(),
            )
            db.add(user)
            create_default_categories(user.id)
            db.commit()
            flash("Account created. Please log in.", "success")
            return redirect(url_for("auth.login"))

        flash(error, "error")

    return render_template("register.html")


@auth.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.first(email=email)

        if (user and len(password.encode()) <= 72
                and bcrypt.check_password_hash(user.password_hash, password)):
            session.clear()
            login_user(user, remember=bool(request.form.get("remember")))
            return redirect(safe_next(request.args.get("next")))

        flash("Incorrect email or password.", "error")

    return render_template("login.html")


@auth.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "success")
    return redirect(url_for("auth.login"))
