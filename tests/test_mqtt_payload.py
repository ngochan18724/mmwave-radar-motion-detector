import json
import pytest

from simulator.esp32_radar_sim import (
    build_status_payload,
    parse_control_command,
    serialize_status_payload,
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

    assert set(data.keys()) == {"id", "presence", "relay", "type"}
    assert type(data["id"]) is int
    assert data["id"] == msg_id
    assert type(data["presence"]) is bool
    assert data["presence"] is presence
    assert type(data["relay"]) is bool
    assert data["relay"] is expected_relay
    assert isinstance(data["type"], str) and len(data["type"]) > 0


def test_serialize_status_payload_valid_json():
    raw_json = serialize_status_payload(msg_id=3, presence=True, relay_state=True, event_type="event")
    parsed = json.loads(raw_json)

    assert parsed == {
        "id": 3,
        "presence": True,
        "relay": True,
        "type": "event",
    }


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
    ],
)
def test_parse_control_command(incoming, expected):
    assert parse_control_command(incoming) == expected
