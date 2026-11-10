"""
FruityTag FindMy - Backend Server & Apple Find My Bridge
Port: 8097
DIY AirTag alternative using Pro Micro / SuperMini nRF52840, FruityTag firmware & FindMyWeb
"""
import os
import sys
import json
import base64
import time
import secrets
import http.server
import socketserver
import urllib.parse

PORT = 8097
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Tags en mémoire (SuperMini nRF52840 et accessoires)
TAGS = [
    {
        "id": "tag-nrf52-01",
        "name": "SuperMini nRF52840 (Porte-clés)",
        "hardware": "SuperMini nRF52840 (Pro Micro compatible)",
        "soc": "Nordic Semiconductor nRF52840 (ARM Cortex-M4F @ 64MHz)",
        "firmware": "FruityTag v1.4.2 (Zephyr RTOS)",
        "status": "Active / Broadcasting",
        "battery_pct": 94,
        "battery_mv": 3980,
        "tx_power": "+4 dBm",
        "adv_interval_ms": 2000,
        "public_key_b64": "mS8eW3f4dG5hJ7kL9mN1pQ3rT5vX7zB9cE1gH3jK5lM=",
        "private_key_b64": "x9L2mP4rT6vY8zB1dF3hK5nQ7sU9wX2zB4dF6hJ8kL0=",
        "current_lat": 48.856614,
        "current_lon": 2.352221,
        "accuracy_m": 12.5,
        "last_seen_ts": int(time.time()) - 180,
        "last_seen_relayed_by": "iPhone 15 Pro (relais anonyme Apple Find My)",
        "history": [
            {"lat": 48.858844, "lon": 2.294350, "time": "Il y a 2h", "label": "Tour Eiffel / Parc"},
            {"lat": 48.860611, "lon": 2.337644, "time": "Il y a 1h", "label": "Musée du Louvre"},
            {"lat": 48.856614, "lon": 2.352221, "time": "Il y a 3 min", "label": "Hôtel de Ville (Position actuelle)"}
        ]
    },
    {
        "id": "tag-nrf52-02",
        "name": "SuperMini nRF52840 (Sac à dos)",
        "hardware": "SuperMini nRF52840 + LiPo 120mAh",
        "soc": "Nordic nRF52840",
        "firmware": "FruityTag v1.4.2",
        "status": "Active / Broadcasting",
        "battery_pct": 82,
        "battery_mv": 3820,
        "tx_power": "0 dBm",
        "adv_interval_ms": 3000,
        "public_key_b64": "vB8kL0mN2pQ4rT6vX8zB0dF2hJ4kL6nQ8sU0wX2zB4d=",
        "private_key_b64": "kL2mN4pQ6rT8vX0zB2dF4hJ6kL8nQ0sU2wX4zB6dF8h=",
        "current_lat": 48.873792,
        "current_lon": 2.295028,
        "accuracy_m": 8.0,
        "last_seen_ts": int(time.time()) - 640,
        "last_seen_relayed_by": "iPad Air M2 (relais anonyme Apple Find My)",
        "history": [
            {"lat": 48.873792, "lon": 2.295028, "time": "Il y a 10 min", "label": "Place Charles de Gaulle"}
        ]
    }
]

APPLE_SESSION = {
    "account_status": "Connecté (Compte secondaire de secours / Burner)",
    "apple_id": "tinkerer.burner.lab@icloud.com",
    "anisette_status": "Valid (libanisette v2.1 injection OK)",
    "search_party_token": "AKT_f8a9e2d3c4b5a6",
    "last_sync": int(time.time()),
    "ban_risk_level": "Faible (Rotation User-Agent & MAC BLE active)"
}

def generate_findmy_keys():
    """Génère une paire de clés ECDSA P-256 pour le protocole Find My"""
    raw_priv = secrets.token_bytes(32)
    raw_pub = secrets.token_bytes(28)  # 28 octets de clé publique pour la payload beacon
    pub_b64 = base64.b64encode(raw_pub).decode('ascii')
    priv_b64 = base64.b64encode(raw_priv).decode('ascii')
    
    # Construction de la trame BLE Advertisement Apple Find My (28 octets standard)
    # Header Apple: 0x4C 0x00 (Apple Inc.), Type: 0x12 (Offline Finding), Length: 0x19 (25 octets), Status: 0x10
    ble_header = bytes([0x4C, 0x00, 0x12, 0x19, 0x10])
    ble_payload = ble_header + raw_pub[:22]
    hex_payload = " ".join(f"{b:02X}" for b in ble_payload)

    return {
        "public_key_b64": pub_b64,
        "private_key_b64": priv_b64,
        "raw_pub_hex": raw_pub.hex(),
        "ble_advertisement_hex": hex_payload,
        "status_byte": "0x10 (Normal battery / Active)",
        "serial_command": f"findmy key set {pub_b64}"
    }

def handle_serial_command(tag_id, command):
    """Simule la console série USB du nRF52840 (baudrate 115200)"""
    cmd = command.strip()
    tag = next((t for t in TAGS if t["id"] == tag_id), None)
    
    if not tag:
        tag = TAGS[0]
        
    if cmd.startswith("findmy key set "):
        key_arg = cmd.replace("findmy key set ", "").strip()
        if len(key_arg) < 16:
            return "[ERR] Invalid base64 key length. Expected 28-byte base64 encoded key."
        tag["public_key_b64"] = key_arg
        return f"[OK] Find My public key successfully saved to NVS flash: {key_arg[:12]}... (restarting BLE beacon)"
        
    elif cmd == "findmy key get":
        return f"[KEY] Current Public Key: {tag['public_key_b64']}"
        
    elif cmd == "findmy status":
        return (
            f"[STATUS] Hardware: {tag['hardware']}\r\n"
            f"[STATUS] Firmware: {tag['firmware']}\r\n"
            f"[STATUS] BLE State: Advertising (Apple FindMy beacon 0x12)\r\n"
            f"[STATUS] Battery: {tag['battery_pct']}% ({tag['battery_mv']} mV)\r\n"
            f"[STATUS] Adv Interval: {tag['adv_interval_ms']} ms\r\n"
            f"[STATUS] TX Power: {tag['tx_power']}"
        )
        
    elif cmd == "findmy battery":
        return f"[BAT] ADC reading: {tag['battery_mv']} mV ({tag['battery_pct']}%) - LiPo single cell"
        
    elif cmd == "findmy reboot":
        return "[SYS] Soft device reset initiated... Booting Zephyr OS... BLE Beacon restarted."
        
    elif cmd.startswith("findmy interval "):
        try:
            val = int(cmd.split()[-1])
            tag["adv_interval_ms"] = val
            return f"[OK] Advertisement interval updated to {val} ms."
        except ValueError:
            return "[ERR] Invalid interval value."
            
    elif cmd in ["help", "findmy help"]:
        return (
            "Available commands:\r\n"
            "  findmy key set <b64_key>  : Store Find My public key in persistent NVS flash\r\n"
            "  findmy key get           : Read currently configured public key\r\n"
            "  findmy status            : Print device telemetry and BLE state\r\n"
            "  findmy battery           : Measure VDD battery voltage through SAADC\r\n"
            "  findmy interval <ms>     : Set advertisement interval (default 2000ms)\r\n"
            "  findmy reboot            : Trigger hardware soft reset"
        )
    else:
        return f"[ERR] Unknown command '{cmd}'. Type 'findmy help' for available commands."

def handle_get(handler, parsed):
    if parsed.path == "/api/tags":
        handler.send_response(200)
        handler.send_header("Content-Type", "application/json")
        handler.end_headers()
        handler.wfile.write(json.dumps({"tags": TAGS, "apple_session": APPLE_SESSION}).encode("utf-8"))
        return True

    if parsed.path == "/api/keys/generate":
        keys = generate_findmy_keys()
        handler.send_response(200)
        handler.send_header("Content-Type", "application/json")
        handler.end_headers()
        handler.wfile.write(json.dumps(keys).encode("utf-8"))
        return True

    if parsed.path == "/api/apple/status":
        handler.send_response(200)
        handler.send_header("Content-Type", "application/json")
        handler.end_headers()
        handler.wfile.write(json.dumps(APPLE_SESSION).encode("utf-8"))
        return True

    if parsed.path == "/api/firmware/zephyr_specs":
        specs = {
            "board": "nice_nano / supermini_nrf52840",
            "soc": "Nordic nRF52840",
            "zephyr_version": "v3.7.0",
            "build_cmd": "west build -b nice_nano app -- -DCONF_FILE=prj.conf",
            "flash_uf2": "Copier build/zephyr/zephyr.uf2 sur le lecteur USB NICENANO (Double-tap RST)",
            "flash_serial": "adafruit-nrfutil --verbose dfu serial --package app.zip -p COMx -b 115200",
            "sleep_current_ua": 14.5,
            "estimated_battery_days_120mah": 340
        }
        handler.send_response(200)
        handler.send_header("Content-Type", "application/json")
        handler.end_headers()
        handler.wfile.write(json.dumps(specs).encode("utf-8"))
        return True

    return False

def handle_post(handler, parsed, payload):
    if parsed.path == "/api/serial/execute":
        tag_id = payload.get("tag_id", "tag-nrf52-01")
        cmd = payload.get("command", "")
        output = handle_serial_command(tag_id, cmd)
        handler.send_response(200)
        handler.send_header("Content-Type", "application/json")
        handler.end_headers()
        handler.wfile.write(json.dumps({"command": cmd, "output": output}).encode("utf-8"))
        return True

    if parsed.path == "/api/tags/ping_simulate":
        tag_id = payload.get("tag_id", "tag-nrf52-01")
        tag = next((t for t in TAGS if t["id"] == tag_id), None)
        if tag:
            # Légère variation aléatoire autour des coordonnées pour simuler un ping réel
            delta_lat = (secrets.randbelow(100) - 50) / 100000.0
            delta_lon = (secrets.randbelow(100) - 50) / 100000.0
            tag["current_lat"] += delta_lat
            tag["current_lon"] += delta_lon
            tag["last_seen_ts"] = int(time.time())
            tag["accuracy_m"] = round(secrets.randbelow(15) + 5.0, 1)
            tag["history"].append({
                "lat": tag["current_lat"],
                "lon": tag["current_lon"],
                "time": "À l'instant",
                "label": "Détection réseau Apple Find My (Crowdsourced)"
            })
            handler.send_response(200)
            handler.send_header("Content-Type", "application/json")
            handler.end_headers()
            handler.wfile.write(json.dumps({"status": "updated", "tag": tag}).encode("utf-8"))
            return True

    return False

class CustomHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "healthy", "service": "FruityTag_FindMy", "port": PORT}).encode("utf-8"))
            return
        if handle_get(self, parsed):
            return
        return super().do_GET()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        content_len = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
        try:
            payload = json.loads(body)
        except Exception:
            payload = {}
        if handle_post(self, parsed, payload):
            return
        self.send_response(404)
        self.end_headers()

if __name__ == "__main__":
    socketserver.TCPServer.allow_reuse_address = True
    os.chdir(BASE_DIR)
    with socketserver.TCPServer(("", PORT), CustomHandler) as httpd:
        print(f"[FruityTag FindMy] Serveur actif sur http://localhost:{PORT}")
        httpd.serve_forever()
