"""Registration, login and logout."""

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_user, logout_user
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError

from extensions import db, login_manager
from forms import LoginForm, RegistrationForm
from models import User

auth_bp = Blueprint("auth", __name__)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


@login_manager.unauthorized_handler
def handle_unauthorized():
    flash("Log in to use your favorites.", "info")
    # After login, only a GET page can be opened again.
    next_url = request.path if request.method == "GET" else None
    return redirect(url_for("auth.login", next=next_url))


def get_next_url():
    """Return the page to open after login.

    Only paths inside this site are accepted. Otherwise a link such as
    /login?next=https://evil.example could send users to a fake page.
    """
    target = request.args.get("next", "")
    is_local_path = target.startswith("/") and not target.startswith("//")
    if is_local_path and "\\" not in target and target.isprintable():
        return target
    return url_for("movies.index")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("movies.index"))

    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(username=form.username.data, email=form.email.data)
        user.set_password(form.password.data)
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            # Someone took the same name between validation and saving.
            db.session.rollback()
            flash("That username or email is already taken.", "error")
        else:
            login_user(user)
            flash(f"Welcome, {user.username}! Your account is ready.", "success")
            return redirect(get_next_url())

    return render_template("register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("movies.index"))

    form = LoginForm()
    if form.validate_on_submit():
        identifier = form.identifier.data.lower()
        user = db.session.scalar(
            db.select(User).where(
                or_(func.lower(User.username) == identifier, User.email == identifier)
            )
        )
        if user and user.check_password(form.password.data):
            login_user(user)
            flash(f"Welcome back, {user.username}!", "success")
            return redirect(get_next_url())
        # One message for both cases, so it does not reveal which accounts exist.
        flash("Wrong username, email or password.", "error")

    return render_template("login.html", form=form)


@auth_bp.post("/logout")
def logout():
    logout_user()
    flash("You have been logged out.", "success")
    return redirect(url_for("movies.index"))
