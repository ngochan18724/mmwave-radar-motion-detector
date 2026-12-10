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
SIM_SCENARIO = os.getenv("SIM_SCENARIO", "mixed").strip().lower()
HOLD_TIME_SEC = float(os.getenv("RELAY_HOLD_TIME_SEC", "4.0"))


class RelayHoldController:
    """Anti-flicker relay controller with configurable hold-time debouncing."""

    def __init__(self, hold_time_sec: float = 4.0) -> None:
        if hold_time_sec < 0:
            raise ValueError("hold_time_sec must be non-negative")
        self.hold_time_sec = hold_time_sec
        self.relay_on = False
        self.last_presence_ts: float | None = None
        self.manual_override: bool | None = None

    def set_override(self, state: bool | None) -> None:
        self.manual_override = state
        if state is not None:
            self.relay_on = state

    def update(self, presence: bool, now: float) -> bool:
        if self.manual_override is not None:
            self.relay_on = self.manual_override
            return self.relay_on

        if presence:
            self.relay_on = True
            self.last_presence_ts = now
        elif self.relay_on and self.last_presence_ts is not None:
            if (now - self.last_presence_ts) >= self.hold_time_sec:
                self.relay_on = False
        return self.relay_on


def simulate_radar_reading(
    step: int,
    scenario: str = "mixed",
    rng: random.Random | None = None,
) -> tuple[bool, str]:
    """Generate raw radar presence state and noise tag for a given scenario."""
    r = rng or random
    mode = scenario.strip().lower()

    if mode == "normal":
        presence = (step % 4) in (0, 1)
        return presence, "clean_signal"

    if mode == "fan_interference":
        # Occasional false positive spikes caused by ceiling fan or curtain motion
        is_false_spike = (step % 3 == 1)
        return is_false_spike, ("false_positive_fan" if is_false_spike else "clean_signal")

    if mode == "dropout_jitter":
        # Person sits still: brief micro-motion dropout in the middle of presence
        if step in (0, 2, 3):
            return True, "clean_signal"
        if step == 1:
            return False, "micro_motion_dropout"
        return False, "clean_signal"

    # Default "mixed" scenario combining normal presence, fan spike, and dropout
    cycle = step % 5
    if cycle == 0:
        return True, "clean_signal"
    if cycle == 1:
        return False, "micro_motion_dropout"
    if cycle == 2:
        return True, "clean_signal"
    if cycle == 3:
        return r.choice([True, False]), "fan_interference_jitter"
    return False, "clean_signal"


def build_status_payload(
    msg_id: int,
    presence: bool,
    relay_state: bool | None = None,
    event_type: str = "simulated_event",
    signal_quality: str = "clean_signal",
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
        "signal_quality": signal_quality,
    }


def serialize_status_payload(
    msg_id: int,
    presence: bool,
    relay_state: bool | None = None,
    event_type: str = "simulated_event",
    signal_quality: str = "clean_signal",
) -> str:
    """Serialize the status dictionary into a JSON string for MQTT publishing."""
    return json.dumps(
        build_status_payload(
            msg_id=msg_id,
            presence=presence,
            relay_state=relay_state,
            event_type=event_type,
            signal_quality=signal_quality,
        )
    )


def parse_control_command(raw_payload: bytes | str) -> str:
    """Decode and normalize incoming MQTT control payloads."""
    text = raw_payload.decode("utf-8") if isinstance(raw_payload, bytes) else str(raw_payload)
    return text.strip().lower()


def run_simulation() -> None:
    controller = RelayHoldController(hold_time_sec=HOLD_TIME_SEC)
    led_state = False
    msg_count = 0

    def on_connect(client, userdata, flags, reason_code, properties=None):
        print(f"[Simulator] Connected to MQTT Broker (code: {reason_code})")
        client.subscribe(TOPIC_CONTROL)

    def on_message(client, userdata, msg):
        nonlocal led_state
        cmd = parse_control_command(msg.payload)
        print(f"[Control Command Received] -> {cmd}")
        if cmd == "toggleled":
            led_state = not led_state
        elif cmd == "relay_on":
            controller.set_override(True)
        elif cmd == "relay_off":
            controller.set_override(False)
        elif cmd == "auto":
            controller.set_override(None)

    client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(BROKER, PORT, 60)
    client.loop_start()

    print(
        f"Starting 24GHz mmWave Radar (SEN0395) + ESP32S Simulation "
        f"[scenario={SIM_SCENARIO}, hold_time={HOLD_TIME_SEC}s]...\n"
    )

    try:
        while MAX_MESSAGES == 0 or msg_count < MAX_MESSAGES:
            now = time.monotonic()
            presence, signal_quality = simulate_radar_reading(msg_count, scenario=SIM_SCENARIO)
            relay_state = controller.update(presence, now=now)
            encoded = serialize_status_payload(
                msg_id=msg_count,
                presence=presence,
                relay_state=relay_state,
                signal_quality=signal_quality,
            )
            client.publish(TOPIC_STATUS, encoded, qos=1)
            print(f"[Published] {encoded}")
            msg_count += 1
            time.sleep(1.5)
    finally:
        print("\nSimulation finished cleanly.")
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    run_simulation()
