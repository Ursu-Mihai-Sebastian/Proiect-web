from datetime import datetime, timedelta

from ..extensions import db
from ..models import Room, Session
from . import ServiceError


def overlaps(start_a: datetime, end_a: datetime, start_b: datetime, end_b: datetime) -> bool:
    return start_a < end_b and start_b < end_a


def _conflicting_session(query, start: datetime, end: datetime):
    return query.filter(
        Session.status == "SCHEDULED",
        Session.start_time < end,
        Session.end_time > start,
    ).first()


def approve_proposal(session: Session, room: Room, start: datetime) -> Session:
    if session.status != "PENDING":
        raise ServiceError("Doar propunerile aflate in asteptare pot fi aprobate.", 409)
    if start < datetime.now():
        raise ServiceError("Nu se poate programa o sesiune in trecut.", 400)

    end = start + timedelta(minutes=session.duration_minutes)

    room_conflict = _conflicting_session(Session.query.filter(Session.room_id == room.id), start, end)
    if room_conflict:
        raise ServiceError(
            f"Coliziune de sala: {room.name} este ocupata intre "
            f"{room_conflict.start_time:%H:%M} si {room_conflict.end_time:%H:%M} "
            f"(„{room_conflict.title}”).",
            409,
        )

    speaker_conflict = _conflicting_session(
        Session.query.filter(Session.speaker_id == session.speaker_id, Session.id != session.id), start, end
    )
    if speaker_conflict:
        raise ServiceError(
            "Coliziune de speaker: speakerul sustine deja o alta sesiune in acest interval "
            f"(„{speaker_conflict.title}”).",
            409,
        )

    session.room = room
    session.start_time = start
    session.end_time = end
    session.max_capacity = room.capacity
    session.status = "SCHEDULED"
    session.rejection_reason = None
    db.session.commit()
    return session


def reject_proposal(session: Session, reason: str) -> Session:
    reason = (reason or "").strip()
    if session.status != "PENDING":
        raise ServiceError("Doar propunerile aflate in asteptare pot fi respinse.", 409)
    if len(reason) < 5:
        raise ServiceError("Motivul respingerii este obligatoriu (minimum 5 caractere).", 400)
    session.status = "REJECTED"
    session.rejection_reason = reason
    db.session.commit()
    return session
