import os
import threading
import webbrowser

from flask import Flask, g, redirect, render_template, url_for
from flask_login import current_user

from config import Config
from extensions import db, bcrypt, login_manager
from security import init_csrf
from utils import money


app = Flask(__name__)
app.config.from_object(Config)

bcrypt.init_app(app)
login_manager.init_app(app)
init_csrf(app)
app.add_template_filter(money, "money")


@app.before_request
def lock_data():
    db.lock.acquire()
    g.data_locked = True


@app.teardown_request
def unlock_data(error=None):
    if g.pop("data_locked", False):
        db.lock.release()


from models import (
    User,
    Category,
    Transaction,
    Budget,
    RecurringTransaction,
    FinancialGoal
)

# Load saved data (the models must be imported first).
db.init_app(app)

from routes.auth import auth
from routes.dashboard import dashboard
from routes.transactions import transactions
from routes.budgets import budgets
from routes.goals import goals
from routes.recurring import recurring


app.register_blueprint(auth)
app.register_blueprint(dashboard)
app.register_blueprint(transactions)
app.register_blueprint(budgets)
app.register_blueprint(goals)
app.register_blueprint(recurring)


@login_manager.user_loader
def load_user(user_id):
    return db.get(User, int(user_id))


@app.route("/")
def home():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    return redirect(url_for("auth.login"))


@app.route("/test-db")
def test_db():
    try:
        db.commit()
        return f"Data storage is working. Using: {db.path.name}"

    except OSError as e:
        app.logger.exception("Data storage failed")
        return f"Data storage failed: {e}", 500


@app.errorhandler(400)
@app.errorhandler(404)
def handle_error(error):
    return render_template("error.html", error=error), error.code


if __name__ == "__main__":
    # run.bat sets this so the browser opens once the server starts.
    if os.getenv("OPEN_BROWSER") and not os.getenv("WERKZEUG_RUN_MAIN"):
        threading.Timer(2, webbrowser.open, ["http://127.0.0.1:5000/"]).start()
    app.run(debug=True)