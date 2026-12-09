import time
import json
import random
import os
import paho.mqtt.client as mqtt

BROKER = "test.mosquitto.org"
PORT = 1883
TOPIC_STATUS = "hcmus/iot/radar/status"
TOPIC_CONTROL = "hcmus/iot/radar/control"

# Số lần gửi mẫu (mặc định 5 lần nếu chạy trên GitHub Actions, hoặc chạy liên tục nếu đặt 0)
MAX_MESSAGES = int(os.getenv("SIM_MAX_MESSAGES", "5"))

relay_state = False
msg_count = 0

def on_connect(client, userdata, flags, rc):
    print(f"[Simulator] Connected to MQTT Broker (code: {rc})")
    client.subscribe(TOPIC_CONTROL)

def on_message(client, userdata, msg):
    cmd = msg.payload.decode("utf-8").strip()
    print(f"[Control Command Received] -> {cmd}")

client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message
client.connect(BROKER, PORT, 60)
client.loop_start()

print("Starting 24GHz mmWave Radar (SEN0395) + ESP32S Simulation...\n")

try:
    while MAX_MESSAGES == 0 or msg_count < MAX_MESSAGES:
        presence = random.choice([True, False])
        relay_state = presence
        payload = {
            "id": msg_count,
            "presence": presence,
            "relay": relay_state,
            "type": "simulated_event"
        }
        client.publish(TOPIC_STATUS, json.dumps(payload), qos=1)
        print(f"[Published] {json.dumps(payload)}")
        msg_count += 1
        time.sleep(2)
finally:
    print("\nSimulation finished cleanly.")
    client.loop_stop()
    client.disconnect()
