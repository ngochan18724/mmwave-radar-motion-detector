import json
import pytest

from simulator.esp32_radar_sim import (
    RelayHoldController,
    build_status_payload,
    parse_control_command,
    serialize_status_payload,
    simulate_radar_reading,
)


@pytest.mark.parametrize(
    ("msg_id", "presence", "relay_state", "expected_relay"),
    [
        (0, True, None, True),
        (1, False, None, False),
        (5, False, True, True),
        (9, True, False, False),
    ],
)
def test_build_status_payload_schema_and_types(msg_id, presence, relay_state, expected_relay):
    data = build_status_payload(msg_id=msg_id, presence=presence, relay_state=relay_state)

    assert set(data.keys()) == {"id", "presence", "relay", "type", "signal_quality"}
    assert type(data["id"]) is int
    assert data["id"] == msg_id
    assert type(data["presence"]) is bool
    assert data["presence"] is presence
    assert type(data["relay"]) is bool
    assert data["relay"] is expected_relay
    assert isinstance(data["type"], str) and len(data["type"]) > 0
    assert isinstance(data["signal_quality"], str) and len(data["signal_quality"]) > 0


def test_serialize_status_payload_valid_json():
    raw_json = serialize_status_payload(
        msg_id=3,
        presence=True,
        relay_state=True,
        event_type="event",
        signal_quality="clean_signal",
    )
    parsed = json.loads(raw_json)

    assert parsed == {
        "id": 3,
        "presence": True,
        "relay": True,
        "type": "event",
        "signal_quality": "clean_signal",
    }


def test_relay_hold_prevents_flicker_during_dropout():
    ctrl = RelayHoldController(hold_time_sec=4.0)

    # Person detected at t=10.0s -> relay turns ON
    assert ctrl.update(presence=True, now=10.0) is True

    # Brief micro-motion dropout at t=11.5s (< 4.0s hold) -> relay stays ON
    assert ctrl.update(presence=False, now=11.5) is True

    # Presence returns at t=12.5s -> timer refreshes, relay stays ON
    assert ctrl.update(presence=True, now=12.5) is True

    # Person leaves; at t=15.0s (2.5s elapsed < 4.0s) -> relay still ON
    assert ctrl.update(presence=False, now=15.0) is True

    # At t=16.5s (4.0s elapsed >= 4.0s) -> relay turns OFF
    assert ctrl.update(presence=False, now=16.5) is False


def test_relay_manual_override_and_auto_return():
    ctrl = RelayHoldController(hold_time_sec=4.0)
    ctrl.set_override(True)
    assert ctrl.update(presence=False, now=1.0) is True

    ctrl.set_override(False)
    assert ctrl.update(presence=True, now=2.0) is False

    # Return to automatic radar control
    ctrl.set_override(None)
    assert ctrl.update(presence=True, now=3.0) is True


def test_simulate_radar_reading_noise_scenarios():
    presence_drop, tag_drop = simulate_radar_reading(step=1, scenario="dropout_jitter")
    assert presence_drop is False
    assert tag_drop == "micro_motion_dropout"

    presence_fan, tag_fan = simulate_radar_reading(step=1, scenario="fan_interference")
    assert presence_fan is True
    assert tag_fan == "false_positive_fan"


@pytest.mark.parametrize("bad_id", [-1, True, "0", 1.5])
def test_build_status_payload_rejects_invalid_id(bad_id):
    with pytest.raises(ValueError, match="msg_id"):
        build_status_payload(msg_id=bad_id, presence=True)


@pytest.mark.parametrize(
    ("incoming", "expected"),
    [
        (b"toggleled\n", "toggleled"),
        ("  RELAY_ON  ", "relay_on"),
        (b"relay_off", "relay_off"),
        (" AUTO ", "auto"),
    ],
)
def test_parse_control_command(incoming, expected):
    assert parse_control_command(incoming) == expected
