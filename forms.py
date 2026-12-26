"""Registration and login forms with server-side validation."""

from flask_wtf import FlaskForm
from sqlalchemy import func
from wtforms import EmailField, PasswordField, StringField
from wtforms.validators import (
    DataRequired,
    Email,
    EqualTo,
    Length,
    Regexp,
    ValidationError,
)

from extensions import db
from models import User


def strip_text(value):
    return value.strip() if value else value


def normalize_email(value):
    return value.strip().lower() if value else value


class RegistrationForm(FlaskForm):
    username = StringField(
        "Username",
        filters=[strip_text],
        validators=[
            DataRequired("Enter a username."),
            Length(3, 30, "Username must be 3 to 30 characters long."),
            Regexp(
                r"^[A-Za-z0-9_.-]+\Z",
                message="Use only letters, numbers, dots, dashes and underscores.",
            ),
        ],
    )
    email = EmailField(
        "Email",
        filters=[normalize_email],
        validators=[
            DataRequired("Enter your email address."),
            Length(max=254, message="Email address is too long."),
            Email("Enter a valid email address."),
        ],
    )
    password = PasswordField(
        "Password",
        validators=[
            DataRequired("Enter a password."),
            Length(8, 128, "Password must be 8 to 128 characters long."),
        ],
    )
    confirm_password = PasswordField(
        "Confirm password",
        validators=[
            DataRequired("Enter the password again."),
            EqualTo("password", "Passwords do not match."),
        ],
    )

    def validate_username(self, field):
        # Compare in lowercase so "Ana" and "ana" cannot be two accounts.
        query = db.select(User).where(func.lower(User.username) == field.data.lower())
        if db.session.scalar(query):
            raise ValidationError("That username is already taken.")

    def validate_email(self, field):
        if db.session.scalar(db.select(User).where(User.email == field.data)):
            raise ValidationError("An account with that email already exists.")


class LoginForm(FlaskForm):
    identifier = StringField(
        "Username or email",
        filters=[strip_text],
        validators=[DataRequired("Enter your username or email.")],
    )
    password = PasswordField("Password", validators=[DataRequired("Enter your password.")])
