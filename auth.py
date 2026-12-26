"""Registration, login, logout and the logged-in user."""

import re

from email_validator import EmailNotValidError, validate_email
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from sqlalchemy import func, insert, or_, select
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from database import engine, users

auth_bp = Blueprint("auth", __name__)


# ---------- The logged-in user ----------


def get_current_user():
    """Return the logged-in user's row, or None for a guest."""
    user_id = session.get("user_id")
    if user_id is None:
        return None

    with engine.begin() as conn:
        user = conn.execute(
            select(users).where(users.c.id == user_id)
        ).mappings().first()

    if user is None:
        session.clear()  # the account no longer exists
    return user


def log_in(user_id):
    # Start with an empty session, so nothing from before the login survives.
    session.clear()
    session["user_id"] = user_id


def redirect_to_login():
    flash("Log in to use your favorites.", "info")
    # After login only a GET page can be opened again.
    next_url = None
    if request.method == "GET":
        next_url = request.path
    return redirect(url_for("auth.login", next=next_url))


def get_next_url():
    """Return the page to open after login.

    Only addresses inside this site are accepted. Otherwise a link such as
    /login?next=https://evil.example could send users to a fake page.
    """
    next_url = request.args.get("next", "")

    if not next_url.startswith("/") or next_url.startswith("//"):
        return url_for("movies.index")
    # Browsers can read "\" as "/" and they ignore tabs and new lines.
    if "\\" in next_url or not next_url.isprintable():
        return url_for("movies.index")
    return next_url


# ---------- Validation ----------


def validate_registration(username, email, password, confirm_password):
    """Return a dictionary of errors, for example {"email": "..."}."""
    errors = {}

    if len(username) < 3 or len(username) > 30:
        errors["username"] = "Username must be 3 to 30 characters long."
    elif not re.fullmatch(r"[A-Za-z0-9_.-]+", username):
        errors["username"] = "Use only letters, numbers, dots, dashes and underscores."

    if len(email) > 254:
        errors["email"] = "Email address is too long."
    else:
        try:
            validate_email(email, check_deliverability=False)
        except EmailNotValidError:
            errors["email"] = "Enter a valid email address."

    if len(password) < 8 or len(password) > 128:
        errors["password"] = "Password must be 8 to 128 characters long."

    if password != confirm_password:
        errors["confirm_password"] = "Passwords do not match."

    # Check for an existing account only if the value itself is correct.
    with engine.begin() as conn:
        if "username" not in errors:
            # Compare in lowercase, so "Ana" and "ana" cannot both exist.
            query = select(users.c.id).where(
                func.lower(users.c.username) == username.lower()
            )
            if conn.execute(query).first():
                errors["username"] = "That username is already taken."

        if "email" not in errors:
            query = select(users.c.id).where(users.c.email == email)
            if conn.execute(query).first():
                errors["email"] = "An account with that email already exists."

    return errors


# ---------- Routes ----------


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if get_current_user():
        return redirect(url_for("movies.index"))

    errors = {}

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        errors = validate_registration(username, email, password, confirm_password)

        if not errors:
            try:
                with engine.begin() as conn:
                    result = conn.execute(
                        insert(users).values(
                            username=username,
                            email=email,
                            password_hash=generate_password_hash(password),
                        )
                    )
                    user_id = result.inserted_primary_key[0]
            except IntegrityError:
                # Someone took the same name between the check and the insert.
                flash("That username or email is already taken.", "error")
            else:
                log_in(user_id)
                flash(f"Welcome, {username}! Your account is ready.", "success")
                return redirect(get_next_url())

    return render_template("register.html", errors=errors)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if get_current_user():
        return redirect(url_for("movies.index"))

    errors = {}

    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip().lower()
        password = request.form.get("password", "")

        if not identifier:
            errors["identifier"] = "Enter your username or email."
        if not password:
            errors["password"] = "Enter your password."

        if not errors:
            query = select(users).where(
                or_(
                    func.lower(users.c.username) == identifier,
                    users.c.email == identifier,
                )
            )
            with engine.begin() as conn:
                user = conn.execute(query).mappings().first()

            if user and check_password_hash(user["password_hash"], password):
                log_in(user["id"])
                flash(f"Welcome back, {user['username']}!", "success")
                return redirect(get_next_url())

            # One message for both cases, so it does not show which accounts exist.
            flash("Wrong username, email or password.", "error")

    return render_template("login.html", errors=errors)


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("movies.index"))
