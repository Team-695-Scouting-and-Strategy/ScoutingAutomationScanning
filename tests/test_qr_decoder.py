import struct

import pytest

from qr_decoder import QRDecoder


def encode_pit_only(decoder, values):
    payload = 0

    for key, data_type, num_bits in decoder.pit_scouting_schema:
        value = values[key]
        if data_type == "bool":
            encoded = int(bool(value))
        elif data_type == "uint":
            encoded = int(value)
        elif data_type == "float":
            encoded = int.from_bytes(struct.pack(">e", value), "big")
        else:
            raise ValueError(f"Unknown dtype: {data_type}")

        payload = (payload << num_bits) | encoded

    num_matches = 0
    total_bits = sum(bits for _, _, bits in decoder.pit_scouting_schema)
    padding = (8 - ((total_bits + 8) % 8)) % 8
    encoded_payload = ((payload << 8) | num_matches) << padding
    byte_length = (encoded_payload.bit_length() + 7) // 8
    return encoded_payload.to_bytes(byte_length, "big")


def test_decoder_decodes_pit_scouting_fields():
    decoder = QRDecoder()
    values = {
        "team_number": 695,
        "can_climb": True,
        "drive_train": 2,
        "shooter": 1,
        "has_auto": True,
        "score_while_moving": False,
        "navigates_bump": True,
        "navigates_trench": False,
        "max_fuel_capacity": 24,
        "robot_width": 30.0,
        "robot_length": 28.5,
        "robot_height": 20.0,
    }

    decoded = decoder.decode(encode_pit_only(decoder, values))

    assert decoded["team_number"] == values["team_number"]
    assert decoded["can_climb"] is True
    assert decoded["drive_train"] == 2
    assert decoded["shooter"] == 1
    assert decoded["has_auto"] is True
    assert decoded["score_while_moving"] is False
    assert decoded["navigates_bump"] is True
    assert decoded["navigates_trench"] is False
    assert decoded["max_fuel_capacity"] == 24
    assert decoded["robot_width"] == 30.0
    assert decoded["robot_length"] == 28.5
    assert decoded["robot_height"] == 20.0
    assert decoded["matches"] == []


def test_decoder_rejects_empty_payload():
    with pytest.raises(ValueError):
        QRDecoder().decode(b"")


def test_decoder_rejects_truncated_payload():
    decoder = QRDecoder()
    values = {
        "team_number": 695,
        "can_climb": True,
        "drive_train": 2,
        "shooter": 1,
        "has_auto": True,
        "score_while_moving": False,
        "navigates_bump": True,
        "navigates_trench": False,
        "max_fuel_capacity": 24,
        "robot_width": 30.0,
        "robot_length": 28.5,
        "robot_height": 20.0,
    }

    valid = encode_pit_only(decoder, values)
    with pytest.raises(ValueError):
        decoder.decode(valid[:-1])
