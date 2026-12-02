from datetime import datetime, timedelta

from .conftest import login, room_id, session_id

PROPOSAL = {"title": "Docker pentru incepatori", "level": "BEGINNER", "duration_minutes": "60",
            "prerequisites": "Laptop", "preferred_schedule": "Dimineata",
            "description": "Containere, imagini si docker compose explicate pas cu pas."}


def _future(hours=0, days=7):
    day = (datetime.now() + timedelta(days=days)).replace(hour=0, minute=0, second=0, microsecond=0)
    return (day + timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M")


def test_speaker_submits_proposal(app, as_speaker):
    from app.models import Category
    with app.app_context():
        cat = Category.query.filter_by(name="DevOps").first().id
    r = as_speaker.post("/proposals/new", data={**PROPOSAL, "category_id": cat})
    assert r.status_code == 302
    assert "Docker pentru incepatori" in as_speaker.get("/proposals").get_data(as_text=True)


def test_invalid_proposal_returns_400(as_speaker):
    r = as_speaker.post("/proposals/new", data={"title": "", "category_id": "1", "level": "BEGINNER",
                                                 "duration_minutes": "5", "description": "scurt"})
    assert r.status_code == 400


def test_participant_cannot_propose(as_student):
    assert as_student.get("/proposals/new").status_code == 403


def test_end_to_end_approve_then_book(app, client):
    pid = session_id(app, "Securitate in API-uri")
    login(client, "admin@techpulse.example")
    r = client.post(f"/admin/proposals/{pid}/approve",
                    data={"ap-room_id": room_id(app, "Lab 3"), "ap-start_time": _future(15)})
    assert r.status_code == 302
    client.post("/logout")

    sessions = client.get("/api/sessions").get_json()["sessions"]
    assert any(s["id"] == pid for s in sessions)

    login(client, "student@techpulse.example")
    r = client.post(f"/api/sessions/{pid}/book")
    assert r.status_code == 201
    assert "Securitate in API-uri" in client.get("/my-schedule").get_data(as_text=True)


def test_approve_room_conflict_returns_409(app, as_admin):
    pid = session_id(app, "Securitate in API-uri")
    r = as_admin.post(f"/admin/proposals/{pid}/approve",
                      data={"ap-room_id": room_id(app, "Lab 3"), "ap-start_time": _future(10.5)})
    assert r.status_code == 409


def test_approve_speaker_conflict_returns_409(app, as_admin):
    pid = session_id(app, "Securitate in API-uri")
    r = as_admin.post(f"/admin/proposals/{pid}/approve",
                      data={"ap-room_id": room_id(app, "Aula A1"), "ap-start_time": _future(11)})
    assert r.status_code == 409


def test_approve_in_past_returns_400(app, as_admin):
    pid = session_id(app, "Securitate in API-uri")
    r = as_admin.post(f"/admin/proposals/{pid}/approve",
                      data={"ap-room_id": room_id(app, "Lab 3"), "ap-start_time": _future(10, days=-2)})
    assert r.status_code == 400


def test_reject_requires_reason(app, as_admin):
    pid = session_id(app, "Securitate in API-uri")
    assert as_admin.post(f"/admin/proposals/{pid}/reject", data={"rj-reason": ""}).status_code == 400
    r = as_admin.post(f"/admin/proposals/{pid}/reject", data={"rj-reason": "Subiect deja acoperit."})
    assert r.status_code == 302
