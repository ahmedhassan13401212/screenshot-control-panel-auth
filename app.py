from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, Client, User

# --- Toggle pairing on/off here ---
ENABLE_PAIRING = True
if ENABLE_PAIRING:
    from pairing import socketio, init_pairing, push_config
else:
    socketio = None
    def push_config(client): pass  # dummy if pairing disabled
# ----------------------------------

import os
app = Flask(__name__, template_folder=os.path.join(os.path.dirname(__file__), 'templates'))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///control_panel.db'
app.config['SECRET_KEY'] = 'supersecretkey'
db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = "login"
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('index'))
        flash('Invalid credentials', 'danger')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/')
@login_required
def index():
    clients = Client.query.all()
    return render_template('index.html', clients=clients)

@app.route('/client/<int:client_id>', methods=['GET', 'POST'])
@login_required
def edit_client(client_id):
    client = Client.query.get_or_404(client_id)
    if request.method == 'POST':
        client.status = request.form['status']
        client.folder_id = request.form['folder_id']
        client.interval = int(request.form['interval'])
        db.session.commit()
        flash("Client updated successfully!", "success")
        return redirect(url_for('index'))
    return render_template('edit_client.html', client=client)

@app.route('/users')
@login_required
def users():
    if current_user.role != 'admin':
        flash("Access denied", "danger")
        return redirect(url_for('index'))
    users = User.query.all()
    return render_template('users.html', users=users)

@app.route('/add_client', methods=['GET', 'POST'])
@login_required
def add_client():
    if request.method == 'POST':
        unique_id = request.form['unique_id']
        existing = Client.query.filter_by(unique_id=unique_id).first()
        if not existing:
            flash("Invalid ID. The client must register first.", "danger")
            return redirect(url_for('add_client'))
        flash(f"Client {unique_id} is already registered and visible in the dashboard.", "success")
        return redirect(url_for('index'))
    return render_template('add_client.html')

@app.route('/delete_client/<int:client_id>', methods=['POST'])
@login_required
def delete_client(client_id):
    client = Client.query.get_or_404(client_id)
    db.session.delete(client)
    db.session.commit()
    flash("Client deleted successfully!", "success")
    return redirect(url_for('index'))

@app.route('/api/register', methods=['POST'])
def api_register_client():
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400
    existing = Client.query.filter_by(unique_id=data["unique_id"]).first()
    if existing:
        return jsonify({"message": "Client already registered"}), 200
    client = Client(
        unique_id=data.get("unique_id"),
        status=data.get("status", "stopped"),
        folder_id=data.get("folder_id", "default"),
        interval=data.get("interval", 60)
    )
    db.session.add(client)
    db.session.commit()
    return jsonify({"message": "Client registered successfully"}), 201

@app.route('/api/update/<string:unique_id>', methods=['POST'])
def api_update_client(unique_id):
    # Accept both form and JSON input
    data = request.form or request.get_json(silent=True) or {}

    client = Client.query.filter_by(unique_id=unique_id).first()
    if not client:
        # If called from browser form, redirect back instead of JSON
        if request.form:
            flash("Client not found", "danger")
            return redirect(url_for("index"))
        return jsonify({"error": "Client not found"}), 404

    # Update fields
    client.status = data.get("status", client.status)
    client.folder_id = data.get("folder_id", client.folder_id)
    client.interval = data.get("interval", client.interval)
    db.session.commit()

    # Notify via socket if needed
    from pairing import push_config
    push_config(client)

    # If HTML form -> redirect
    if request.form:
        flash("Client updated successfully!", "success")
        return redirect(url_for("index"))

    # Otherwise, API (JSON) response
    return jsonify({"message": "Client updated successfully"}), 200


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    init_pairing(app)
    socketio.run(app, host="0.0.0.0", port=5000, debug=True, use_reloader=False)
