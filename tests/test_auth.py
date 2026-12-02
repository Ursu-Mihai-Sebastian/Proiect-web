from .conftest import login


def test_register_and_login(client):
    r = client.post("/register", data={"full_name": "Ion Test", "email": "ion@test.ro",
                                       "password": "Parola123!", "confirm": "Parola123!"})
    assert r.status_code == 302
    assert login(client, "ion@test.ro", "Parola123!").status_code == 302


def test_register_duplicate_email_returns_409(client):
    r = client.post("/register", data={"full_name": "Alt cont", "email": "STUDENT@techpulse.example",
                                       "password": "Parola123!", "confirm": "Parola123!"})
    assert r.status_code == 409
    assert "Exista deja un cont" in r.get_data(as_text=True)


def test_register_invalid_data_returns_400(client):
    r = client.post("/register", data={"full_name": "A", "email": "nu-e-email",
                                       "password": "123", "confirm": "456"})
    assert r.status_code == 400


def test_wrong_password_returns_401(client):
    assert login(client, "student@techpulse.example", "gresita").status_code == 401


def test_open_redirect_is_blocked(client):
    r = client.post("/login?next=https://evil.example", data={"email": "student@techpulse.example",
                                                               "password": "Demo1234!"})
    assert r.status_code == 302
    assert "evil.example" not in r.headers["Location"]


def test_participant_cannot_open_admin(as_student):
    assert as_student.get("/admin/").status_code == 403
    assert as_student.get("/admin/proposals").status_code == 403


def test_anonymous_redirected_to_login(client):
    r = client.get("/my-schedule")
    assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_anonymous_api_gets_json_401(client):
    r = client.post("/api/sessions/1/book")
    assert r.status_code == 401
    assert r.get_json()["ok"] is False


def test_password_is_hashed(app):
    from app.models import User
    with app.app_context():
        user = User.query.filter_by(email="student@techpulse.example").first()
        assert user.password_hash != "Demo1234!"
        assert user.password_hash.startswith(("scrypt:", "pbkdf2:"))
