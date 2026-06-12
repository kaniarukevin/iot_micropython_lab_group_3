"""
ICS 4111 – Embedded Systems & IoT
ESP32 MicroPython Node
Reads DHT22 sensor and publishes JSON to MQTT broker over WiFi
"""

import dht
import time
import json
import network
from machine import Pin
from umqtt.simple import MQTTClient

WIFI_SSID     = b'Kevin\xe2\x80\x99s iPhone
WIFI_PASSWORD = "kkaniaru14"               

MQTT_BROKER    = "broker.hivemq.com"
MQTT_PORT      = 1883
MQTT_TOPIC     = b"iot/lab/sensor"
MQTT_CLIENT_ID = b"esp32_dht22_node_01"

DHT_PIN        = 26  
READ_INTERVAL  = 5

def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(False)
    time.sleep(1)
    wlan.active(True)
    time.sleep(1)

    print("[WiFi] Connecting to hotspot...")
    wlan.connect(WIFI_SSID, WIFI_PASSWORD)

    for i in range(25):
        if wlan.isconnected():
            print("[WiFi] Connected! IP:", wlan.ifconfig()[0])
            return
        print("[WiFi] Waiting...", i + 1)
        time.sleep(1)

    raise OSError("[WiFi] Connection timed out after 25s")


def connect_mqtt():
    client = MQTTClient(
        client_id=MQTT_CLIENT_ID,
        server=MQTT_BROKER,
        port=MQTT_PORT,
        keepalive=60,
    )
    client.connect()
    print("[MQTT] Connected to broker:", MQTT_BROKER)
    return client


def build_payload(temperature, humidity, reading_id):
    data = {
        "device_id":   MQTT_CLIENT_ID.decode(),
        "reading_id":  reading_id,
        "temperature": round(temperature, 2),
        "humidity":    round(humidity, 2),
        "unit_temp":   "C",
    }
    return json.dumps(data)


def run():
    # 1. WiFi
    connect_wifi()

    # 2. MQTT
    client = connect_mqtt()

    # 3. Sensor
    sensor = dht.DHT22(Pin(DHT_PIN))
    print("[Sensor] Warming up DHT22 on GPIO{}...".format(DHT_PIN))
    time.sleep(2)

    reading_id  = 0
    fail_streak = 0
    MAX_FAILS   = 5

    print("[Loop] Publishing to topic:", MQTT_TOPIC)
    print("-" * 50)

    while True:
        # Read sensor
        try:
            sensor.measure()
            temp = sensor.temperature()
            hum  = sensor.humidity()
            fail_streak = 0
        except OSError as e:
            fail_streak += 1
            print("[Sensor] Read failed ({}/{}): {}".format(fail_streak, MAX_FAILS, e))
            time.sleep(READ_INTERVAL)
            continue

        # Publish
        reading_id += 1
        payload = build_payload(temp, hum, reading_id)

        try:
            client.publish(MQTT_TOPIC, payload.encode())
            print("[#{}] Temp: {}C  Humidity: {}%".format(reading_id, temp, hum))
        except OSError as e:
            print("[MQTT] Publish failed:", e, "- reconnecting...")
            try:
                client = connect_mqtt()
                client.publish(MQTT_TOPIC, payload.encode())
                print("[#{}] Re-published after reconnect".format(reading_id))
            except OSError as e2:
                print("[MQTT] Reconnect failed:", e2)

        time.sleep(READ_INTERVAL)


try:
    run()
except Exception as e:
    import sys
    sys.print_exception(e)
