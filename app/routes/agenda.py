from datetime import datetime

from flask import Blueprint, abort, jsonify, redirect, render_template, request, url_for
from flask_login import current_user

from ..decorators import role_required
from ..extensions import db
from ..models import LEVELS, Category, Registration, Session
from ..services import ServiceError
from ..services.booking import book_seat, cancel_seat

bp = Blueprint("agenda", __name__)


def _scheduled_sessions(category_id=None, level=None):
    query = Session.query.filter(Session.status == "SCHEDULED")
    if category_id:
        query = query.filter(Session.category_id == category_id)
    if level:
        query = query.filter(Session.level == level)
    return query.order_by(Session.start_time).all()


def _get_scheduled_or_404(session_id: int) -> Session:
    session = db.session.get(Session, session_id)
    if session is None or session.status != "SCHEDULED":
        abort(404)
    return session


def _my_session_ids() -> set[int]:
    if not current_user.is_authenticated:
        return set()
    rows = Registration.query.filter(
        Registration.user_id == current_user.id, Registration.status.in_(("REGISTERED", "ATTENDED"))
    ).all()
    return {r.session_id for r in rows}


@bp.route("/")
def index():
    return redirect(url_for("agenda.agenda"))


@bp.route("/agenda")
def agenda():
    categories = Category.query.order_by(Category.name).all()
    return render_template(
        "agenda/agenda.html",
        sessions=_scheduled_sessions(),
        categories=categories,
        my_ids=_my_session_ids(),
    )


@bp.route("/agenda/<int:session_id>")
def session_detail(session_id):
    session = _get_scheduled_or_404(session_id)
    return render_template("agenda/detail.html", s=session, booked=session.id in _my_session_ids())


@bp.route("/my-schedule")
@role_required("PARTICIPANT")
def my_schedule():
    registrations = (
        Registration.query.join(Session)
        .filter(Registration.user_id == current_user.id, Registration.status.in_(("REGISTERED", "ATTENDED")))
        .order_by(Session.start_time)
        .all()
    )
    return render_template("agenda/my_schedule.html", registrations=registrations, now=datetime.now())


@bp.route("/api/sessions")
def api_sessions():
    category = request.args.get("category", "").strip()
    level = request.args.get("level", "").strip()
    if category and not category.isdigit():
        return jsonify({"ok": False, "error": "Categoria trebuie sa fie un numar."}), 400
    if level and level not in LEVELS:
        return jsonify({"ok": False, "error": "Nivel necunoscut."}), 400
    sessions = _scheduled_sessions(int(category) if category else None, level or None)
    my_ids = _my_session_ids()
    data = [dict(s.to_dict(), booked=s.id in my_ids) for s in sessions]
    return jsonify({"ok": True, "sessions": data})


@bp.route("/api/sessions/<int:session_id>/book", methods=["POST"])
@role_required("PARTICIPANT")
def api_book(session_id):
    session = _get_scheduled_or_404(session_id)
    try:
        book_seat(current_user, session)
    except ServiceError as err:
        return jsonify({"ok": False, "error": err.message}), err.status
    return jsonify({"ok": True, "message": "Loc rezervat.", "seats_left": session.seats_left()}), 201


@bp.route("/api/sessions/<int:session_id>/cancel", methods=["POST"])
@role_required("PARTICIPANT")
def api_cancel(session_id):
    session = _get_scheduled_or_404(session_id)
    try:
        cancel_seat(current_user, session)
    except ServiceError as err:
        return jsonify({"ok": False, "error": err.message}), err.status
    return jsonify({"ok": True, "message": "Locul a fost eliberat.", "seats_left": session.seats_left()})
