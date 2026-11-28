from flask_bcrypt import Bcrypt
from flask_login import LoginManager

from storage import JsonStore

db = JsonStore()
bcrypt = Bcrypt()
login_manager = LoginManager()

login_manager.login_view = "auth.login"
login_manager.login_message = "Please log in to access this page."
