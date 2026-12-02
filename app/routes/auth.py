from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from flask_wtf import FlaskForm
from wtforms import EmailField, PasswordField, StringField
from wtforms.validators import DataRequired, Email, EqualTo, Length

from ..extensions import db
from ..models import User

bp = Blueprint("auth", __name__)


class RegisterForm(FlaskForm):
    full_name = StringField("Nume complet", validators=[DataRequired("Numele este obligatoriu."), Length(2, 100)])
    email = EmailField("Email", validators=[DataRequired("Emailul este obligatoriu."), Email("Email invalid."), Length(max=255)])
    password = PasswordField(
        "Parola", validators=[DataRequired("Parola este obligatorie."), Length(8, 128, "Parola trebuie sa aiba minimum 8 caractere.")]
    )
    confirm = PasswordField("Confirma parola", validators=[EqualTo("password", "Parolele nu coincid.")])


class LoginForm(FlaskForm):
    email = EmailField("Email", validators=[DataRequired("Emailul este obligatoriu."), Email("Email invalid.")])
    password = PasswordField("Parola", validators=[DataRequired("Parola este obligatorie.")])


def _safe_next(target: str | None) -> str | None:
    if target and target.startswith("/") and not target.startswith("//"):
        return target
    return None


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("agenda.agenda"))
    form = RegisterForm()
    status = 200
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        if User.query.filter_by(email=email).first():
            form.email.errors.append("Exista deja un cont cu acest email.")
            return render_template("auth/register.html", form=form), 409
        user = User(full_name=form.full_name.data.strip(), email=email, role="PARTICIPANT")
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash("Cont creat. Te poti autentifica.", "success")
        return redirect(url_for("auth.login"))
    if request.method == "POST":
        status = 400
    return render_template("auth/register.html", form=form), status


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("agenda.agenda"))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.strip().lower()).first()
        if user is None or not user.check_password(form.password.data):
            flash("Email sau parola gresita.", "danger")
            return render_template("auth/login.html", form=form), 401
        login_user(user)
        flash(f"Bine ai venit, {user.full_name}!", "success")
        return redirect(_safe_next(request.args.get("next")) or url_for("agenda.agenda"))
    status = 400 if request.method == "POST" else 200
    return render_template("auth/login.html", form=form), status


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("Te-ai deconectat.", "info")
    return redirect(url_for("agenda.agenda"))
