import os
import secrets


SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
SQLALCHEMY_DATABASE_URI = "sqlite:///trek.db"
SQLALCHEMY_TRACK_MODIFICATIONS = False