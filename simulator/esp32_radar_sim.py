import json
import os
import random
import time
import paho.mqtt.client as mqtt

BROKER = os.getenv("MQTT_BROKER", "test.mosquitto.org")
PORT = int(os.getenv("MQTT_PORT", "1883"))
TOPIC_STATUS = os.getenv("MQTT_TOPIC_STATUS", "hcmus/iot/radar/status")
TOPIC_CONTROL = os.getenv("MQTT_TOPIC_CONTROL", "hcmus/iot/radar/control")
MAX_MESSAGES = int(os.getenv("SIM_MAX_MESSAGES", "5"))


def build_status_payload(
    msg_id: int,
    presence: bool,
    relay_state: bool | None = None,
    event_type: str = "simulated_event",
) -> dict:
    """Build a standardized JSON telemetry dictionary for radar presence events."""
    if not isinstance(msg_id, int) or isinstance(msg_id, bool) or msg_id < 0:
        raise ValueError("msg_id must be a non-negative integer")
    if not isinstance(presence, bool):
        raise ValueError("presence must be a boolean")

    effective_relay = presence if relay_state is None else relay_state
    if not isinstance(effective_relay, bool):
        raise ValueError("relay_state must be a boolean or None")

    return {
        "id": msg_id,
        "presence": presence,
        "relay": effective_relay,
        "type": event_type,
    }


def serialize_status_payload(
    msg_id: int,
    presence: bool,
    relay_state: bool | None = None,
    event_type: str = "simulated_event",
) -> str:
    """Serialize the status dictionary into a JSON string for MQTT publishing."""
    return json.dumps(build_status_payload(msg_id, presence, relay_state, event_type))


def parse_control_command(raw_payload: bytes | str) -> str:
    """Decode and normalize incoming MQTT control payloads."""
    text = raw_payload.decode("utf-8") if isinstance(raw_payload, bytes) else str(raw_payload)
    return text.strip().lower()


def run_simulation() -> None:
    relay_state = False
    msg_count = 0

    def on_connect(client, userdata, flags, rc):
        print(f"[Simulator] Connected to MQTT Broker (code: {rc})")
        client.subscribe(TOPIC_CONTROL)

    def on_message(client, userdata, msg):
        cmd = parse_control_command(msg.payload)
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
            encoded = serialize_status_payload(msg_count, presence, relay_state)
            client.publish(TOPIC_STATUS, encoded, qos=1)
            print(f"[Published] {encoded}")
            msg_count += 1
            time.sleep(2)
    finally:
        print("\nSimulation finished cleanly.")
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    run_simulation()
