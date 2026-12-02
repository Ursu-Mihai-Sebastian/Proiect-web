import threading

from app.extensions import db
from app.models import Registration, Session, User
from app.services import ServiceError
from app.services.booking import book_seat

from .conftest import session_id


def test_last_seat_race(app):
    sid = session_id(app, "Front-end accesibil cu HTML5")
    with app.app_context():
        for i in range(2):
            u = User(email=f"rapid{i}@test.ro", full_name=f"Rapid {i}", role="PARTICIPANT")
            u.set_password("Parola123!")
            db.session.add(u)
        db.session.commit()

    barrier = threading.Barrier(2, timeout=10)
    results = []

    def worker(i):
        with app.app_context():
            barrier.wait()
            user = User.query.filter_by(email=f"rapid{i}@test.ro").one()
            session = db.session.get(Session, sid)
            try:
                book_seat(user, session)
                results.append(201)
            except ServiceError as err:
                db.session.rollback()
                results.append(err.status)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)

    assert sorted(results) == [201, 409]
    with app.app_context():
        active = Registration.query.filter_by(session_id=sid, status="REGISTERED").count()
        assert active == 2
