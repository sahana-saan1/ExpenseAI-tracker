"""CSRF protection for every form, without an extra package."""
import secrets

from flask import abort, request, session


def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_hex(32)
    return session["_csrf"]


def init_csrf(app):
    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def check_csrf():
        if request.method == "POST":
            sent = request.form.get("csrf_token", "")
            expected = session.get("_csrf", "")
            if not expected or not secrets.compare_digest(sent.encode(), expected.encode()):
                abort(400, "This form has expired. Go back, refresh the page and try again.")
