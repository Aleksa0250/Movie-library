from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from sqlalchemy import insert, or_, select
from werkzeug.security import check_password_hash, generate_password_hash

from database import engine, users

auth_bp = Blueprint("auth", __name__)


# Returns a dictionary of errors. An empty dictionary means everything is fine.
def validate_registration(username, email, password, confirm_password):
    errors = {}

    if len(username) < 3 or len(username) > 30:
        errors["username"] = "Username must be 3 to 30 characters long."
    for character in username:
        if not character.isalnum() and character not in "_.-":
            errors["username"] = "Use only letters, numbers, dots, dashes and underscores."

    if "@" not in email or "." not in email or " " in email or len(email) > 254:
        errors["email"] = "Enter a valid email address."

    if len(password) < 8 or len(password) > 128:
        errors["password"] = "Password must be 8 to 128 characters long."

    if password != confirm_password:
        errors["confirm_password"] = "Passwords do not match."

    with engine.connect() as conn:
        query = select(users).where(users.c.username == username)
        if conn.execute(query).mappings().first():
            errors["username"] = "That username is already taken."

        query = select(users).where(users.c.email == email)
        if conn.execute(query).mappings().first():
            errors["email"] = "An account with that email already exists."

    return errors


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("index"))

    errors = {}

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        errors = validate_registration(username, email, password, confirm_password)

        if not errors:
            query = insert(users).values(
                username=username,
                email=email,
                password_hash=generate_password_hash(password),
            )
            with engine.begin() as conn:
                result = conn.execute(query)

            session.clear()
            session["user_id"] = result.inserted_primary_key[0]
            session["username"] = username
            flash(f"Welcome, {username}! Your account is ready.", "success")
            return redirect(url_for("index"))

    return render_template("register.html", errors=errors)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("index"))

    errors = {}

    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip()
        password = request.form.get("password", "")

        if not identifier:
            errors["identifier"] = "Enter your username or email."
        if not password:
            errors["password"] = "Enter your password."

        if not errors:
            query = select(users).where(
                or_(users.c.username == identifier, users.c.email == identifier.lower())
            )
            with engine.connect() as conn:
                user = conn.execute(query).mappings().first()

            if user and check_password_hash(user["password_hash"], password):
                session.clear()
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                flash(f"Welcome back, {user['username']}!", "success")
                return redirect(url_for("index"))

            # The same message for a wrong name and a wrong password,
            # so nobody can find out which accounts exist.
            flash("Wrong username, email or password.", "error")

    return render_template("login.html", errors=errors)


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))
