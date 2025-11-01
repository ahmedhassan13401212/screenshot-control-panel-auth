from models import db, User
from app import app

with app.app_context():
    db.drop_all()
    db.create_all()

    admin = User(username="admin", role="admin")
    admin.set_password("admin123")
    db.session.add(admin)
    db.session.commit()

    print("Database initialized with admin user (admin/admin123).")
