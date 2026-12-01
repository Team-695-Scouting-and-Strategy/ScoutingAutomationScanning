import math
import struct

class QRDecoder:
    def __init__(self):
        self.pit_scouting_schema = [
            ("team_number", "uint", 15),
            ("can_climb", "bool", 1), # first 2 bytes
            ("drive_train", "uint", 2), #(swerve=0, tank=1, other_problem=2, none=3)
            ("shooter", "uint", 2), #(turret=0, fixed=1, other_problem=2, none=3)
            ("has_auto", "bool", 1),
            ("score_while_moving", "bool", 1),
            ("navigates_bump", "bool", 1),
            ("navigates_trench", "bool", 1),
            ("max_fuel_capacity", "uint", 8),
            ("robot_width", "float", 16), # 2 bytes
            ("robot_length", "float", 16), # 2 bytes
            ("robot_height", "float", 16) # 2 bytes
        ]
        self.match_schema = [
            ("match_number", "uint", 8),
            ("auton_fuel_scored", "uint", 7),
            ("teleop_fuel_scored", "uint", 9), # 3 bytes to here
            ("no_show", "bool", 1),
            ("robot_disabled", "bool", 1),
            ("beached", "bool", 1),
            ("stuck_on_bump", "bool", 1),
            ("other_problem", "bool", 1),
            ("climbed", "bool", 1)    # 3 bytes + 6 bits per match
        ]

    def decode(self, blob):
        if not isinstance(blob, (bytes, bytearray, memoryview)):
            raise ValueError("QR payload must be bytes")
        blob = bytes(blob)
        if not blob:
            raise ValueError("QR payload is empty")

        result = {}
        data = int.from_bytes(blob, byteorder="big")
        
        # extract num_matches byte
        num_matches = data & ((1 << 8)-1)
        data = data >> 8

        pit_bits = sum(bits for _, _, bits in self.pit_scouting_schema)
        match_bits = sum(bits for _, _, bits in self.match_schema)
        total_bits = pit_bits + num_matches * match_bits
        total_bytes = (total_bits + 7) // 8

        expected_bytes = total_bytes + 1
        if len(blob) < expected_bytes:
            raise ValueError(
                f"QR payload length mismatch: got {len(blob)} bytes, expected at least {expected_bytes}"
            )
        
        # get rid of trailing bits
        bits_remaining = (8*total_bytes)-total_bits
        data = data >> bits_remaining
        
        result["matches"] = []
        
        for m in range(num_matches):
            match = {}
            
            for dict_key, data_type, num_bits in reversed(self.match_schema):
                if data_type == "bool":
                    match[dict_key] = bool(data & 1)
                    data = data >> num_bits
                elif data_type == "uint":
                    match[dict_key] = data & ((1 << num_bits)-1)
                    data = data >> num_bits
                elif data_type == "float":
                    raw = (data & 0xFFFF).to_bytes(2, "big")
                    match[dict_key] = struct.unpack(">e", raw)[0]
                    data = data >> num_bits
                else:
                    raise ValueError(f"Unknown dtype: {data_type}")
                
            result["matches"].append(match)
        result["matches"].reverse() # to match orig for debugging/testing
        
        for dict_key, data_type, num_bits in reversed(self.pit_scouting_schema):
            if data_type == "bool":
                result[dict_key] = bool(data & 1)
                data = data >> num_bits
            elif data_type == "uint":
                result[dict_key] = data & ((1 << num_bits)-1)
                data = data >> num_bits
            elif data_type == "float":
                raw = (data & 0xFFFF).to_bytes(2, "big")
                result[dict_key] = struct.unpack(">e", raw)[0]
                data = data >> num_bits
            else:
                raise ValueError(f"Unknown dtype: {data_type}")

        if result["team_number"] <= 0:
            raise ValueError("Invalid team number")
        if result["drive_train"] not in (0, 1, 2, 3):
            raise ValueError("Invalid drive train value")
        if result["shooter"] not in (0, 1, 2, 3):
            raise ValueError("Invalid shooter value")

        for field in ("robot_width", "robot_length", "robot_height"):
            if not math.isfinite(result[field]) or result[field] < 0:
                raise ValueError(f"Invalid {field}")

        return result


