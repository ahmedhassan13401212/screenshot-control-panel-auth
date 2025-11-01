# pairing.py (SERVER)
from flask_socketio import SocketIO, emit
from flask import request
from models import db, Client

socketio = SocketIO(cors_allowed_origins="*")

connected_clients = {}

def init_pairing(app):
    socketio.init_app(app)

    @socketio.on("connect")
    def handle_connect():
        print(f"[PAIRING] Client connected: {request.sid}")

    @socketio.on("disconnect")
    def handle_disconnect():
        print(f"[PAIRING] Client disconnected: {request.sid}")
        for unique_id, sid in list(connected_clients.items()):
            if sid == request.sid:
                del connected_clients[unique_id]
                print(f"[PAIRING] {unique_id} removed from active list")

    @socketio.on("register_client")
    def handle_register(data):
        unique_id = data.get("unique_id")
        print(f"[PAIRING] Register request from {unique_id}")
        if not unique_id:
            emit("error", {"error": "Missing unique_id"})
            return

        connected_clients[unique_id] = request.sid

        # Ensure client exists in database
        client = Client.query.filter_by(unique_id=unique_id).first()
        if not client:
            client = Client(
                unique_id=unique_id,
                status=data.get("status", "connected"),
                folder_id=data.get("folder_id", "default"),
                interval=data.get("interval", 60),
                approved=True
            )

            db.session.add(client)
            db.session.commit()
            print(f"[PAIRING] Added new client {unique_id} to DB")

        emit("registered", {"message": "Client registered successfully"})
        print(f"[PAIRING] {unique_id} registration complete")

    @socketio.on("update_status")
    def handle_update(data):
        unique_id = data.get("unique_id")
        client = Client.query.filter_by(unique_id=unique_id).first()
        if client:
            client.status = data.get("status", client.status)
            db.session.commit()
            print(f"[PAIRING] {unique_id} status updated to {client.status}")

def push_config(client):
    unique_id = client.unique_id
    sid = connected_clients.get(unique_id)
    if not sid:
        print(f"[PAIRING] No active socket for {unique_id}")
        return
    socketio.emit("config_update", {
        "interval": client.interval,
        "folder_id": client.folder_id,
        "status": client.status
    }, to=sid)
