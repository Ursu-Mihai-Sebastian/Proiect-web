from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user
from flask_wtf import FlaskForm
from wtforms import IntegerField, SelectField, StringField
from wtforms.validators import DataRequired, Length, NumberRange

from ..decorators import role_required
from ..extensions import db
from ..models import ROLES, Category, Registration, Room, Session, User

bp = Blueprint("admin", __name__, url_prefix="/admin")


class RoomForm(FlaskForm):
    name = StringField("Nume sala", validators=[DataRequired("Numele este obligatoriu."), Length(2, 100)])
    location = StringField("Locatie", validators=[DataRequired("Locatia este obligatorie."), Length(2, 150)])
    capacity = IntegerField(
        "Capacitate", validators=[DataRequired("Capacitatea este obligatorie."), NumberRange(1, 500, "Capacitatea trebuie sa fie intre 1 si 500.")]
    )


class CategoryForm(FlaskForm):
    name = StringField("Nume categorie", validators=[DataRequired("Numele este obligatoriu."), Length(2, 80)])


class RoleForm(FlaskForm):
    role = SelectField("Rol", choices=[(r, r) for r in ROLES])


@bp.route("/")
@role_required("ADMIN")
def dashboard():
    stats = {
        "pending": Session.query.filter_by(status="PENDING").count(),
        "scheduled": Session.query.filter_by(status="SCHEDULED").count(),
        "registrations": Registration.query.filter(Registration.status.in_(("REGISTERED", "ATTENDED"))).count(),
        "users": User.query.count(),
    }
    return render_template("admin/dashboard.html", stats=stats)


@bp.route("/rooms", methods=["GET", "POST"])
@role_required("ADMIN")
def rooms():
    form = RoomForm()
    status = 200
    if form.validate_on_submit():
        name = form.name.data.strip()
        if Room.query.filter_by(name=name).first():
            form.name.errors.append("Exista deja o sala cu acest nume.")
            status = 409
        else:
            db.session.add(Room(name=name, location=form.location.data.strip(), capacity=form.capacity.data))
            db.session.commit()
            flash(f"Sala {name} a fost adaugata.", "success")
            return redirect(url_for("admin.rooms"))
    elif request.method == "POST":
        status = 400
    return render_template("admin/rooms.html", form=form, rooms=Room.query.order_by(Room.name).all()), status


@bp.route("/rooms/<int:room_id>/delete", methods=["POST"])
@role_required("ADMIN")
def delete_room(room_id):
    room = db.session.get(Room, room_id) or abort(404)
    if Session.query.filter_by(room_id=room.id).first():
        flash("Sala nu poate fi stearsa: are sesiuni programate.", "danger")
        return redirect(url_for("admin.rooms"))
    db.session.delete(room)
    db.session.commit()
    flash(f"Sala {room.name} a fost stearsa.", "info")
    return redirect(url_for("admin.rooms"))


@bp.route("/categories", methods=["GET", "POST"])
@role_required("ADMIN")
def categories():
    form = CategoryForm()
    status = 200
    if form.validate_on_submit():
        name = form.name.data.strip()
        if Category.query.filter_by(name=name).first():
            form.name.errors.append("Exista deja o categorie cu acest nume.")
            status = 409
        else:
            db.session.add(Category(name=name))
            db.session.commit()
            flash(f"Categoria {name} a fost adaugata.", "success")
            return redirect(url_for("admin.categories"))
    elif request.method == "POST":
        status = 400
    return render_template("admin/categories.html", form=form, categories=Category.query.order_by(Category.name).all()), status


@bp.route("/categories/<int:category_id>/delete", methods=["POST"])
@role_required("ADMIN")
def delete_category(category_id):
    category = db.session.get(Category, category_id) or abort(404)
    if Session.query.filter_by(category_id=category.id).first():
        flash("Categoria nu poate fi stearsa: este folosita de sesiuni.", "danger")
        return redirect(url_for("admin.categories"))
    db.session.delete(category)
    db.session.commit()
    flash(f"Categoria {category.name} a fost stearsa.", "info")
    return redirect(url_for("admin.categories"))


@bp.route("/users")
@role_required("ADMIN")
def users():
    return render_template("admin/users.html", users=User.query.order_by(User.full_name).all(), form=RoleForm())


@bp.route("/users/<int:user_id>/role", methods=["POST"])
@role_required("ADMIN")
def change_role(user_id):
    user = db.session.get(User, user_id) or abort(404)
    form = RoleForm()
    if not form.validate_on_submit():
        flash("Rol invalid.", "danger")
        return redirect(url_for("admin.users"))
    if user.id == current_user.id and form.role.data != "ADMIN":
        flash("Nu iti poti elimina singur rolul de administrator.", "danger")
        return redirect(url_for("admin.users"))
    user.role = form.role.data
    db.session.commit()
    flash(f"{user.full_name} are acum rolul {user.role}.", "success")
    return redirect(url_for("admin.users"))
