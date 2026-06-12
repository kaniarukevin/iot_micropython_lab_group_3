import json
import sqlite3
import sys
import threading
from datetime import datetime

import paho.mqtt.client as mqtt


# ─── CONFIG ────────────────────────────────────────────────────────────────
MQTT_BROKER = "broker.hivemq.com"
MQTT_PORT   = 1883
MQTT_TOPIC  = "iot/lab/sensor"
DB_PATH     = "sensor_data.db"
# ───────────────────────────────────────────────────────────────────────────


# ─── DATABASE ──────────────────────────────────────────────────────────────

def init_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sensor_readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            received_at TEXT NOT NULL,
            device_id TEXT,
            reading_id INTEGER,
            temperature REAL,
            humidity REAL,
            raw_payload TEXT
        )
    """)
    conn.commit()
    print("[DB] Ready:", DB_PATH)
    return conn


def insert_reading(conn, data, raw):
    received_at = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

    conn.execute("""
        INSERT INTO sensor_readings
        (received_at, device_id, reading_id, temperature, humidity, raw_payload)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        received_at,
        data.get("device_id"),
        data.get("reading_id"),
        data.get("temperature"),
        data.get("humidity"),
        raw
    ))

    conn.commit()


# ─── MQTT CALLBACKS ───────────────────────────────────────────────────────

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("[MQTT] Connected")
        client.subscribe(MQTT_TOPIC)
        print("[MQTT] Subscribed:", MQTT_TOPIC)
    else:
        print("[MQTT] Connection failed:", rc)
        sys.exit(1)


def on_disconnect(client, userdata, rc):
    print("[MQTT] Disconnected, rc =", rc)


def on_message(client, userdata, msg):
    conn = userdata

    raw = msg.payload.decode("utf-8", errors="ignore")

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        print("[MSG] Invalid JSON:", raw)
        return

    try:
        insert_reading(conn, data, raw)
    except Exception as e:
        print("[DB] Insert error:", e)
        return

    print(
        f"[DATA] {data.get('reading_id','?')} | "
        f"T={data.get('temperature')}°C | "
        f"H={data.get('humidity')}%"
    )


# ─── MAIN ──────────────────────────────────────────────────────────────────

def main():
    conn = init_db()

    client = mqtt.Client(userdata=conn)

    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_message = on_message

    print("[MQTT] Connecting to broker...")
    client.connect(MQTT_BROKER, MQTT_PORT, 60)

    try:
        client.loop_forever()
    except KeyboardInterrupt:
        print("\n[EXIT] Stopping...")
    finally:
        conn.close()
        print("[DB] Closed")


if __name__ == "__main__":
    main()