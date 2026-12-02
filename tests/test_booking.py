from datetime import timedelta

from app.extensions import db
from app.models import Registration, Session

from .conftest import login, session_id


def test_book_success_decrements_seats(app, as_student):
    sid = session_id(app, "REST API cu Flask")
    r = as_student.post(f"/api/sessions/{sid}/book")
    assert r.status_code == 201
    assert r.get_json()["seats_left"] == 24


def test_duplicate_booking_returns_409(app, as_student):
    sid = session_id(app, "REST API cu Flask")
    as_student.post(f"/api/sessions/{sid}/book")
    r = as_student.post(f"/api/sessions/{sid}/book")
    assert r.status_code == 409


def test_last_seat_then_full(app, client):
    sid = session_id(app, "Front-end accesibil cu HTML5")
    login(client, "student@techpulse.example")
    assert client.post(f"/api/sessions/{sid}/book").status_code == 201
    client.post("/logout")
    client.post("/register", data={"full_name": "Al Treilea", "email": "trei@test.ro",
                                   "password": "Parola123!", "confirm": "Parola123!"})
    login(client, "trei@test.ro", "Parola123!")
    r = client.post(f"/api/sessions/{sid}/book")
    assert r.status_code == 409
    assert "locuri" in r.get_json()["error"].lower()


def test_overlapping_session_returns_400(app, as_student):
    assert as_student.post(f"/api/sessions/{session_id(app, 'REST API cu Flask')}/book").status_code == 201
    r = as_student.post(f"/api/sessions/{session_id(app, 'Introducere in MLOps')}/book")
    assert r.status_code == 400


def test_pending_session_cannot_be_booked(app, as_student):
    r = as_student.post(f"/api/sessions/{session_id(app, 'Securitate in API-uri')}/book")
    assert r.status_code == 404


def test_unknown_session_returns_404(as_student):
    assert as_student.post("/api/sessions/9999/book").status_code == 404


def test_cancel_frees_seat_and_rebook_reuses_row(app, as_student):
    sid = session_id(app, "REST API cu Flask")
    as_student.post(f"/api/sessions/{sid}/book")
    r = as_student.post(f"/api/sessions/{sid}/cancel")
    assert r.status_code == 200
    assert as_student.post(f"/api/sessions/{sid}/book").status_code == 201
    with app.app_context():
        assert Registration.query.filter_by(session_id=sid).count() == 1


def test_cancel_without_booking_returns_404(app, as_student):
    assert as_student.post(f"/api/sessions/{session_id(app, 'REST API cu Flask')}/cancel").status_code == 404


def test_cancel_after_start_returns_400(app, as_student):
    sid = session_id(app, "REST API cu Flask")
    as_student.post(f"/api/sessions/{sid}/book")
    with app.app_context():
        s = db.session.get(Session, sid)
        s.start_time -= timedelta(days=8)
        s.end_time -= timedelta(days=8)
        db.session.commit()
    assert as_student.post(f"/api/sessions/{sid}/cancel").status_code == 400


def test_speaker_cannot_book(app, as_speaker):
    assert as_speaker.post(f"/api/sessions/{session_id(app, 'REST API cu Flask')}/book").status_code == 403
