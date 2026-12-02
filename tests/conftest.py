import pytest

from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.models import Room, Session, User


@pytest.fixture
def app(tmp_path):
    class Cfg(TestConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{tmp_path / 'test.db'}"

    app = create_app(Cfg)
    result = app.test_cli_runner().invoke(args=["seed"])
    assert "Date de proba create" in result.output
    yield app
    with app.app_context():
        db.session.remove()
        db.engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, email, password="Demo1234!"):
    return client.post("/login", data={"email": email, "password": password})


@pytest.fixture
def as_student(client):
    login(client, "student@techpulse.example")
    return client


@pytest.fixture
def as_admin(client):
    login(client, "admin@techpulse.example")
    return client


@pytest.fixture
def as_speaker(client):
    login(client, "speaker@techpulse.example")
    return client


def session_id(app, title):
    with app.app_context():
        return db.session.execute(db.select(Session.id).filter_by(title=title)).scalar_one()


def room_id(app, name):
    with app.app_context():
        return db.session.execute(db.select(Room.id).filter_by(name=name)).scalar_one()


def user_id(app, email):
    with app.app_context():
        return db.session.execute(db.select(User.id).filter_by(email=email)).scalar_one()
