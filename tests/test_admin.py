from .conftest import room_id, user_id


def test_add_room_and_duplicate(as_admin):
    assert as_admin.post("/admin/rooms", data={"name": "Lab 9", "location": "Corp B", "capacity": "30"}).status_code == 302
    assert as_admin.post("/admin/rooms", data={"name": "Lab 9", "location": "Corp B", "capacity": "30"}).status_code == 409


def test_invalid_room_capacity_returns_400(as_admin):
    assert as_admin.post("/admin/rooms", data={"name": "Lab X", "location": "Corp B", "capacity": "0"}).status_code == 400


def test_room_in_use_is_not_deleted(app, as_admin):
    rid = room_id(app, "Lab 3")
    as_admin.post(f"/admin/rooms/{rid}/delete")
    assert "Lab 3" in as_admin.get("/admin/rooms").get_data(as_text=True)


def test_change_role(app, as_admin):
    uid = user_id(app, "student2@techpulse.example")
    assert as_admin.post(f"/admin/users/{uid}/role", data={"role": "SPEAKER"}).status_code == 302
    from app.models import User
    with app.app_context():
        from app.extensions import db
        assert db.session.get(User, uid).role == "SPEAKER"


def test_admin_cannot_remove_own_admin_role(app, as_admin):
    uid = user_id(app, "admin@techpulse.example")
    as_admin.post(f"/admin/users/{uid}/role", data={"role": "PARTICIPANT"})
    from app.models import User
    with app.app_context():
        from app.extensions import db
        assert db.session.get(User, uid).role == "ADMIN"
