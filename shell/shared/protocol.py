import json
import struct
from .constants import MAX_PACKET_SIZE


class MessageProtocol:
    @staticmethod
    def encode_message(msg_type, data, target_user=None):
        """Encode message with header and payload"""
        message = {"type": msg_type, "data": data, "target": target_user}
        print(message)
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
            return json.loads(payload.decode("utf-8"))
        except Exception:
            return None
