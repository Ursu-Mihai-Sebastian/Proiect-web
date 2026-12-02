from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user
from flask_wtf import FlaskForm
from wtforms import DateTimeLocalField, IntegerField, SelectField, StringField, TextAreaField
from wtforms.validators import DataRequired, Length, NumberRange, Optional

from ..decorators import role_required
from ..extensions import db
from ..models import LEVELS, Category, Room, Session
from ..services import ServiceError
from ..services.scheduling import approve_proposal, reject_proposal

bp = Blueprint("proposals", __name__)


class ProposalForm(FlaskForm):
    title = StringField("Titlu", validators=[DataRequired("Titlul este obligatoriu."), Length(3, 200)])
    category_id = SelectField("Categorie tehnica", coerce=int, validators=[DataRequired("Alege o categorie.")])
    level = SelectField("Nivel de dificultate", choices=list(LEVELS.items()))
    duration_minutes = IntegerField(
        "Durata estimata (minute)",
        validators=[DataRequired("Durata este obligatorie."), NumberRange(15, 480, "Durata trebuie sa fie intre 15 si 480 de minute.")],
    )
    prerequisites = StringField("Prerechizite tehnice", validators=[Optional(), Length(max=500)])
    preferred_schedule = StringField("Disponibilitate orara preferata", validators=[Optional(), Length(max=150)])
    description = TextAreaField(
        "Descriere extinsa", validators=[DataRequired("Descrierea este obligatorie."), Length(20, 5000, "Descrierea trebuie sa aiba minimum 20 de caractere.")]
    )


class ApproveForm(FlaskForm):
    room_id = SelectField("Sala", coerce=int, validators=[DataRequired("Alege o sala.")])
    start_time = DateTimeLocalField(
        "Data si ora de inceput", format="%Y-%m-%dT%H:%M", validators=[DataRequired("Data si ora sunt obligatorii.")]
    )


class RejectForm(FlaskForm):
    reason = TextAreaField("Motivul respingerii", validators=[DataRequired("Motivul este obligatoriu."), Length(5, 1000)])


@bp.route("/proposals")
@role_required("SPEAKER")
def my_proposals():
    proposals = Session.query.filter_by(speaker_id=current_user.id).order_by(Session.created_at.desc()).all()
    return render_template("proposals/list.html", proposals=proposals)


@bp.route("/proposals/new", methods=["GET", "POST"])
@role_required("SPEAKER")
def new_proposal():
    form = ProposalForm()
    form.category_id.choices = [(c.id, c.name) for c in Category.query.order_by(Category.name)]
    if form.validate_on_submit():
        proposal = Session(
            speaker_id=current_user.id,
            category_id=form.category_id.data,
            title=form.title.data.strip(),
            description=form.description.data.strip(),
            level=form.level.data,
            duration_minutes=form.duration_minutes.data,
            prerequisites=(form.prerequisites.data or "").strip() or None,
            preferred_schedule=(form.preferred_schedule.data or "").strip() or None,
            status="PENDING",
        )
        db.session.add(proposal)
        db.session.commit()
        flash("Propunerea a fost trimisa. Administratorul o va analiza.", "success")
        return redirect(url_for("proposals.my_proposals"))
    status = 400 if request.method == "POST" else 200
    return render_template("proposals/new.html", form=form), status


def _get_proposal_or_404(session_id: int) -> Session:
    proposal = db.session.get(Session, session_id)
    if proposal is None:
        abort(404)
    return proposal


def _review_forms(approve=None, reject=None):
    approve = approve or ApproveForm(prefix="ap")
    approve.room_id.choices = [(r.id, f"{r.name} ({r.capacity} locuri)") for r in Room.query.order_by(Room.name)]
    return approve, reject or RejectForm(prefix="rj")


@bp.route("/admin/proposals")
@role_required("ADMIN")
def admin_list():
    status = request.args.get("status", "PENDING")
    query = Session.query
    if status in ("PENDING", "SCHEDULED", "REJECTED"):
        query = query.filter_by(status=status)
    return render_template("admin/proposals.html", proposals=query.order_by(Session.created_at).all(), status=status)


@bp.route("/admin/proposals/<int:session_id>")
@role_required("ADMIN")
def admin_review(session_id):
    proposal = _get_proposal_or_404(session_id)
    approve, reject = _review_forms()
    return render_template("admin/review.html", p=proposal, approve=approve, reject=reject)


@bp.route("/admin/proposals/<int:session_id>/approve", methods=["POST"])
@role_required("ADMIN")
def admin_approve(session_id):
    proposal = _get_proposal_or_404(session_id)
    approve, reject = _review_forms()
    if not approve.validate_on_submit():
        return render_template("admin/review.html", p=proposal, approve=approve, reject=reject), 400
    room = db.session.get(Room, approve.room_id.data)
    if room is None:
        abort(404)
    try:
        approve_proposal(proposal, room, approve.start_time.data)
    except ServiceError as err:
        db.session.rollback()
        flash(err.message, "danger")
        return render_template("admin/review.html", p=proposal, approve=approve, reject=reject), err.status
    flash(f"„{proposal.title}” a fost programata in {room.name}.", "success")
    return redirect(url_for("proposals.admin_list"))


@bp.route("/admin/proposals/<int:session_id>/reject", methods=["POST"])
@role_required("ADMIN")
def admin_reject(session_id):
    proposal = _get_proposal_or_404(session_id)
    approve, reject = _review_forms()
    if not reject.validate_on_submit():
        return render_template("admin/review.html", p=proposal, approve=approve, reject=reject), 400
    try:
        reject_proposal(proposal, reject.reason.data)
    except ServiceError as err:
        db.session.rollback()
        flash(err.message, "danger")
        return render_template("admin/review.html", p=proposal, approve=approve, reject=reject), err.status
    flash(f"„{proposal.title}” a fost respinsa.", "info")
    return redirect(url_for("proposals.admin_list"))
