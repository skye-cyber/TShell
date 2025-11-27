import json
import struct
import base64
from .constants import MAX_PACKET_SIZE


class MessageProtocol:

    @staticmethod
    def encode_message(msg_type, data, target_user=None):
        """Encode message with header and payload"""
        # Convert binary data to base64 string for JSON serialization
        if isinstance(data, bytes):
            data = base64.b64encode(data).decode('utf-8')

        message = {"type": msg_type, "data": data, "target": target_user}
        payload = json.dumps(message).encode("utf-8")
        header = struct.pack("!I", len(payload))  # 4-byte length header
        return header + payload

    @staticmethod
    def decode_message(conn):
        """Decode message from socket"""
        try:
            header = conn.recv(4)
            if not header:
                return None

            msg_len = struct.unpack("!I", header)[0]
            chunks = []
            bytes_received = 0

            while bytes_received < msg_len:
                chunk = conn.recv(min(msg_len - bytes_received, MAX_PACKET_SIZE))
                if not chunk:
                    return None
                chunks.append(chunk)
                bytes_received += len(chunk)

            payload = b"".join(chunks)
            message = json.loads(payload.decode("utf-8"))

            # Convert base64 data back to bytes if needed
            if "data" in message and isinstance(message["data"], str):
                try:
                    message["data"] = base64.b64decode(message["data"])
                except Exception:
                    pass

            return message
        except Exception:
            return None

    @staticmethod
    def __byte_2_b64__(data):
        if isinstance(data, bytes):
            data = base64.b64encode(data).decode('utf-8')

        return data

    @staticmethod
    def __b64_2_bytes__(data):
        if isinstance(data, str):
            data = base64.b64decode(data)
        return data
