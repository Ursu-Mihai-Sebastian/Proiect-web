from datetime import datetime

from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import Registration, Session, User
from . import ServiceError

ACTIVE = ("REGISTERED", "ATTENDED")


def book_seat(user: User, session: Session) -> Registration:
    if session.status != "SCHEDULED":
        raise ServiceError("Sesiunea nu este disponibila pentru rezervari.", 404)
    if session.start_time <= datetime.now():
        raise ServiceError("Sesiunea a inceput deja.", 400)

    existing = Registration.query.filter_by(user_id=user.id, session_id=session.id).first()
    if existing and existing.status in ACTIVE:
        raise ServiceError("Esti deja inscris la aceasta sesiune.", 409)

    if session.seats_left() <= 0:
        raise ServiceError("Locurile pentru aceasta sesiune s-au epuizat.", 409)

    overlap = (
        Registration.query.join(Session)
        .filter(
            Registration.user_id == user.id,
            Registration.status.in_(ACTIVE),
            Session.id != session.id,
            Session.start_time < session.end_time,
            Session.end_time > session.start_time,
        )
        .first()
    )
    if overlap:
        raise ServiceError(
            f"Ai deja o sesiune rezervata in acest interval orar („{overlap.session.title}”).", 400
        )

    if existing:
        existing.status = "REGISTERED"
        existing.registered_at = datetime.now()
        registration = existing
    else:
        registration = Registration(user_id=user.id, session_id=session.id)
        db.session.add(registration)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise ServiceError("Esti deja inscris la aceasta sesiune.", 409)
    return registration


def cancel_seat(user: User, session: Session) -> Registration:
    registration = Registration.query.filter_by(
        user_id=user.id, session_id=session.id, status="REGISTERED"
    ).first()
    if registration is None:
        raise ServiceError("Nu ai o rezervare activa la aceasta sesiune.", 404)
    if session.start_time <= datetime.now():
        raise ServiceError("Rezervarile nu mai pot fi anulate dupa inceperea sesiunii.", 400)
    registration.status = "CANCELLED"
    db.session.commit()
    return registration
