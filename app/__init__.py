import os

from flask import Flask, jsonify, render_template, request

from .config import Config
from .extensions import csrf, db, login_manager


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)
    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from .routes.admin import bp as admin_bp
    from .routes.agenda import bp as agenda_bp
    from .routes.auth import bp as auth_bp
    from .routes.proposals import bp as proposals_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(agenda_bp)
    app.register_blueprint(proposals_bp)
    app.register_blueprint(admin_bp)

    from . import cli

    cli.register(app)
    _register_error_handlers(app)

    @login_manager.unauthorized_handler
    def unauthorized():
        from flask import flash, redirect, url_for

        if _wants_json():
            return jsonify({"ok": False, "error": "Autentifica-te pentru a continua."}), 401
        flash("Autentifica-te pentru a continua.", "warning")
        return redirect(url_for("auth.login", next=request.full_path.rstrip("?")))

    @app.context_processor
    def inject_levels():
        from .models import LEVELS

        return {"LEVELS": LEVELS}

    with app.app_context():
        from . import models

        db.create_all()

    return app


def _wants_json() -> bool:
    return request.path.startswith("/api/")


def _register_error_handlers(app: Flask) -> None:
    messages = {
        400: "Cererea nu este valida.",
        403: "Nu ai drepturi pentru aceasta pagina.",
        404: "Pagina cautata nu exista.",
        405: "Metoda nu este permisa pentru aceasta adresa.",
        413: "Fisierul este prea mare.",
        500: "A aparut o eroare interna. Incearca din nou.",
    }

    def handler(error):
        code = getattr(error, "code", 500) or 500
        message = messages.get(code, "A aparut o eroare.")
        if _wants_json():
            return jsonify({"ok": False, "error": message}), code
        return render_template("errors/error.html", code=code, message=message), code

    for code in messages:
        app.register_error_handler(code, handler)

    from flask_wtf.csrf import CSRFError

    @app.errorhandler(CSRFError)
    def csrf_error(error):
        message = "Sesiunea formularului a expirat. Reincarca pagina si incearca din nou."
        if _wants_json():
            return jsonify({"ok": False, "error": message}), 400
        return render_template("errors/error.html", code=400, message=message), 400
