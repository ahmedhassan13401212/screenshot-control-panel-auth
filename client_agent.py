import requests, uuid, time, os, json
ENABLE_PAIRING = True


SERVER_URL = "http://127.0.0.1:5000"
CONFIG_FILE = "client_config.json"

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    return {}

def save_config(data):
    with open(CONFIG_FILE, "w") as f:
        json.dump(data, f)

def pair_client(pairing_token):
    unique_id = str(uuid.uuid4())
    data = {"unique_id": unique_id, "token": pairing_token}
    r = requests.post(SERVER_URL + "/api/pair", json=data)
    try:
        res = r.json()
    except Exception:
        raise Exception("Pairing failed. Raw response: " + r.text)

    if "secret_token" in res:
        cfg = {"unique_id": unique_id, "secret_token": res["secret_token"]}
        save_config(cfg)
        return cfg
    raise Exception("Pairing failed: " + str(res))

def update_client(cfg):
    data = {
        "secret_token": cfg["secret_token"],
        "status": "started",
        "interval": 120
    }
    r = requests.post(SERVER_URL + f"/api/update/{cfg['unique_id']}", json=data)
    print("Update response:", r.json())

if __name__ == "__main__":
    cfg = load_config()
    if not cfg:
        token = input("Enter pairing token: ").strip()
        cfg = pair_client(token)
        print("Client paired successfully")
    time.sleep(2)
    update_client(cfg)
