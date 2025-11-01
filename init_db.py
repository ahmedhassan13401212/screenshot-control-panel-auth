from app import app, db
from models import Client, User
import os

with app.app_context():
    db.create_all()
    print("Database initialized!")
    print("Created at:", os.path.abspath("control_panel.db"))
