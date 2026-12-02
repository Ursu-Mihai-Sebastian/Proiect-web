from datetime import datetime, timedelta

import click

from .extensions import db
from .models import Category, Registration, Room, Session, User

DEMO_PASSWORD = "Demo1234!"


def register(app):
    @app.cli.command("seed")
    @click.option("--reset", is_flag=True, help="Sterge toate datele inainte de populare.")
    def seed(reset):
        if reset:
            db.drop_all()
            db.create_all()
        if User.query.first():
            click.echo("Baza de date contine deja date. Foloseste --reset pentru a o reface.")
            return

        users = {}
        for email, name, role in [
            ("admin@techpulse.example", "Admin Demo", "ADMIN"),
            ("speaker@techpulse.example", "Radu Ionescu", "SPEAKER"),
            ("speaker2@techpulse.example", "Elena Dobre", "SPEAKER"),
            ("student@techpulse.example", "Ana Popescu", "PARTICIPANT"),
            ("student2@techpulse.example", "Mihai Stan", "PARTICIPANT"),
        ]:
            user = User(email=email, full_name=name, role=role)
            user.set_password(DEMO_PASSWORD)
            db.session.add(user)
            users[email] = user

        rooms = [
            Room(name="Lab 3", location="Corp C, etaj 1", capacity=25),
            Room(name="Lab 2", location="Corp C, parter", capacity=2),
            Room(name="Aula A1", location="Corp A, etaj 2", capacity=80),
        ]
        categories = {n: Category(name=n) for n in ["Web", "AI", "Securitate", "DevOps"]}
        db.session.add_all(rooms + list(categories.values()))
        db.session.flush()

        day = (datetime.now() + timedelta(days=7)).replace(hour=0, minute=0, second=0, microsecond=0)

        def scheduled(title, speaker, cat, level, room, hour, minutes, prereq):
            start = day.replace(hour=hour)
            return Session(
                title=title, description=f"Atelier practic: {title}.", level=level,
                duration_minutes=minutes, prerequisites=prereq, speaker=speaker,
                category=categories[cat], room=room, status="SCHEDULED",
                start_time=start, end_time=start + timedelta(minutes=minutes),
                max_capacity=room.capacity,
            )

        sessions = [
            scheduled("REST API cu Flask", users["speaker@techpulse.example"], "Web", "INTERMEDIATE",
                      rooms[0], 10, 90, "Laptop cu Python 3.11"),
            scheduled("Front-end accesibil cu HTML5", users["speaker2@techpulse.example"], "Web", "BEGINNER",
                      rooms[1], 13, 90, "Browser modern"),
            scheduled("Introducere in MLOps", users["speaker2@techpulse.example"], "AI", "ADVANCED",
                      rooms[2], 10, 60, "Notiuni de Python"),
            Session(title="Securitate in API-uri", description="Atacuri frecvente si aparare.",
                    level="INTERMEDIATE", duration_minutes=60, prerequisites="Notiuni HTTP",
                    preferred_schedule="Joi dupa ora 14:00", speaker=users["speaker@techpulse.example"],
                    category=categories["Securitate"], status="PENDING"),
        ]
        db.session.add_all(sessions)
        db.session.flush()
        db.session.add(Registration(user=users["student2@techpulse.example"], session=sessions[1]))
        db.session.commit()

        click.echo("Date de proba create. Conturi demo (doar pentru rulare locala):")
        for email in users:
            click.echo(f"  {email}  /  {DEMO_PASSWORD}")
