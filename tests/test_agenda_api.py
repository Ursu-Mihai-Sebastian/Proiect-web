def test_agenda_page_lists_scheduled_only(client):
    html = client.get("/agenda").get_data(as_text=True)
    assert "REST API cu Flask" in html
    assert "Securitate in API-uri" not in html


def test_api_filter_by_level(client):
    data = client.get("/api/sessions?level=ADVANCED").get_json()
    assert data["ok"] is True
    assert [s["title"] for s in data["sessions"]] == ["Introducere in MLOps"]


def test_api_invalid_filter_returns_400(client):
    assert client.get("/api/sessions?level=EXPERT").status_code == 400
    assert client.get("/api/sessions?category=abc").status_code == 400


def test_session_detail_and_404(client):
    data = client.get("/api/sessions").get_json()["sessions"]
    assert client.get(f"/agenda/{data[0]['id']}").status_code == 200
    assert client.get("/agenda/9999").status_code == 404


def test_unknown_api_route_returns_json(client):
    r = client.get("/api/nu-exista")
    assert r.status_code == 404 and r.get_json()["ok"] is False


def test_root_redirects_to_agenda(client):
    r = client.get("/")
    assert r.status_code == 302 and r.headers["Location"].endswith("/agenda")
