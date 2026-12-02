from datetime import datetime

from flask_login import UserMixin
from sqlalchemy import CheckConstraint, UniqueConstraint
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db, login_manager

ROLES = ("PARTICIPANT", "SPEAKER", "ADMIN")
LEVELS = {"BEGINNER": "Incepator", "INTERMEDIATE": "Intermediar", "ADVANCED": "Avansat"}
SESSION_STATUSES = ("PENDING", "SCHEDULED", "REJECTED")
REGISTRATION_STATUSES = ("REGISTERED", "CANCELLED", "ATTENDED")


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.Text, nullable=False)
    role = db.Column(db.String(20), nullable=False, default="PARTICIPANT")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    __table_args__ = (CheckConstraint(f"role IN {ROLES}", name="ck_users_role"),)

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def has_role(self, *roles: str) -> bool:
        return self.role in roles


@login_manager.user_loader
def load_user(user_id: str):
    return db.session.get(User, int(user_id))


class Room(db.Model):
    __tablename__ = "rooms"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    location = db.Column(db.String(150), nullable=False)
    capacity = db.Column(db.Integer, nullable=False)

    __table_args__ = (CheckConstraint("capacity > 0", name="ck_rooms_capacity"),)


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)


class Session(db.Model):

    __tablename__ = "sessions"

    id = db.Column(db.Integer, primary_key=True)
    speaker_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False)
    room_id = db.Column(db.Integer, db.ForeignKey("rooms.id"), nullable=True)

    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    level = db.Column(db.String(20), nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False)
    prerequisites = db.Column(db.Text, nullable=True)
    preferred_schedule = db.Column(db.String(150), nullable=True)

    status = db.Column(db.String(20), nullable=False, default="PENDING")
    rejection_reason = db.Column(db.Text, nullable=True)
    start_time = db.Column(db.DateTime, nullable=True)
    end_time = db.Column(db.DateTime, nullable=True)
    max_capacity = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    speaker = db.relationship("User")
    category = db.relationship("Category")
    room = db.relationship("Room")
    registrations = db.relationship("Registration", back_populates="session", passive_deletes=True)

    __table_args__ = (
        CheckConstraint("duration_minutes > 0", name="ck_sessions_duration"),
        CheckConstraint("max_capacity IS NULL OR max_capacity > 0", name="ck_sessions_capacity"),
        CheckConstraint("end_time IS NULL OR end_time > start_time", name="ck_sessions_interval"),
        CheckConstraint(f"status IN {SESSION_STATUSES}", name="ck_sessions_status"),
        CheckConstraint(f"level IN {tuple(LEVELS)}", name="ck_sessions_level"),
    )

    @property
    def level_label(self) -> str:
        return LEVELS.get(self.level, self.level)

    def active_registrations(self) -> int:
        return Registration.query.filter(
            Registration.session_id == self.id,
            Registration.status.in_(("REGISTERED", "ATTENDED")),
        ).count()

    def seats_left(self) -> int:
        if self.max_capacity is None:
            return 0
        return max(self.max_capacity - self.active_registrations(), 0)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "speaker": self.speaker.full_name,
            "category": self.category.name,
            "level": self.level,
            "level_label": self.level_label,
            "room": self.room.name if self.room else None,
            "start_time": self.start_time.isoformat(timespec="minutes") if self.start_time else None,
            "end_time": self.end_time.isoformat(timespec="minutes") if self.end_time else None,
            "max_capacity": self.max_capacity,
            "seats_left": self.seats_left(),
        }


class Registration(db.Model):
    __tablename__ = "registrations"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    session_id = db.Column(db.Integer, db.ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="REGISTERED")
    feedback_submitted = db.Column(db.Boolean, nullable=False, default=False)
    registered_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    user = db.relationship("User")
    session = db.relationship("Session", back_populates="registrations")

    __table_args__ = (
        UniqueConstraint("user_id", "session_id", name="uq_registration_user_session"),
        CheckConstraint(f"status IN {REGISTRATION_STATUSES}", name="ck_registrations_status"),
    )


class Feedback(db.Model):

    __tablename__ = "feedback"

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False)
    content_rating = db.Column(db.Integer, nullable=False)
    clarity_rating = db.Column(db.Integer, nullable=False)
    practicality_rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text, nullable=True)
    submitted_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    __table_args__ = (
        CheckConstraint("content_rating BETWEEN 1 AND 5", name="ck_fb_content"),
        CheckConstraint("clarity_rating BETWEEN 1 AND 5", name="ck_fb_clarity"),
        CheckConstraint("practicality_rating BETWEEN 1 AND 5", name="ck_fb_practicality"),
    )


class Certificate(db.Model):

    __tablename__ = "certificates"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    session_id = db.Column(db.Integer, db.ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False)
    certificate_code = db.Column(db.String(36), unique=True, nullable=False)
    issued_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    __table_args__ = (UniqueConstraint("user_id", "session_id", name="uq_certificate_user_session"),)
