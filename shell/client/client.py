import sys
import socket
import threading
import time
from getpass import getpass
from ..shared.protocol import MessageProtocol
from ..shared.constants import (
    HEARTBEAT_INTERVAL,
    MSG_COMMAND,
    MSG_TEXT,
    MSG_PRIVATE,
    MSG_HEARTBEAT,
    MSG_AUTH,
    MSG_ERROR,
    CMD_EXIT,
    CMD_PRIVATE,
)
from .crypto_utils import EnhancedCrypto
# from file_handler import FileHandler


class SecureCommClient:
    def __init__(self):
        self.socket = None
        self.crypto = EnhancedCrypto()
        self.username = None
        self.connected = False
        self.heartbeat_thread = None

    def connect(self, host="127.0.0.1", port=8080, username=None, password=None, new=False):
        """Connect to server"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((host, port))

            # Generate client keypair
            self.crypto.generate_keypair()

            # Receive server public key
            server_pubkey = self.socket.recv(1024)

            # Send client public key
            self.socket.send(self.crypto.get_public_key_bytes())

            # Receive and decrypt session key
            encrypted_session_key = self.socket.recv(1024)
            self.crypto.decrypt_session_key(encrypted_session_key)

            # Authenticate
            auth_data = {
                "username": MessageProtocol.__byte_2_b64__(self.crypto.encrypt_message(username)),
                "password": MessageProtocol.__byte_2_b64__(self.crypto.encrypt_message(password)),
                "is_new_user": new
            }

            auth_msg = MessageProtocol.encode_message(
                MSG_AUTH,
                auth_data
            )

            self.socket.send(auth_msg)

            # Wait for authentication response
            response = MessageProtocol.decode_message(self.socket)
            if not response or response["type"] == MSG_ERROR:
                print(f"E: {self.crypto.decrypt_message(response['data'])}")
                return False

            self.username = username
            self.connected = True

            # Start heartbeat
            self.start_heartbeat()

            # Start message receiver
            receiver_thread = threading.Thread(target=self.receive_messages)
            receiver_thread.daemon = True
            receiver_thread.start()

            print("Connected successfully!")
            return True

        except Exception as e:
            print(f"Connection failed: {e}")
            return False

    def start_heartbeat(self):
        """Start heartbeat thread"""

        def heartbeat_loop():
            while self.connected:
                try:
                    heartbeat_msg = MessageProtocol.encode_message(
                        MSG_HEARTBEAT, "ping"
                    )
                    self.socket.send(heartbeat_msg)
                    time.sleep(HEARTBEAT_INTERVAL)
                except Exception:
                    break

        self.heartbeat_thread = threading.Thread(target=heartbeat_loop)
        self.heartbeat_thread.daemon = True
        self.heartbeat_thread.start()

    def receive_messages(self):
        """Receive messages from server"""
        while self.connected:
            try:
                message = MessageProtocol.decode_message(self.socket)
                if not message:
                    print("\n[*] Disconnected from server")
                    self.connected = False
                    break

                self.handle_message(message)
            except Exception as e:
                print(f"\n[*] Error receiving message: {e}")
                self.connected = False
                break

    def handle_message(self, message):
        """Handle incoming messages"""
        if message["type"] == MSG_TEXT:
            try:
                decrypted = self.crypto.decrypt_message(message["data"])
                print(f"\n{decrypted}\nYou: ", end="", flush=True)
            except Exception as e:
                print(f"\n[Error decrypting message: {e}]")

        elif message["type"] == MSG_PRIVATE:
            try:
                decrypted = self.crypto.decrypt_message(message["data"])
                sender = message.get("target", "Unknown")
                print(
                    f"\n[Private from {sender}]: {decrypted}\nYou: ", end="", flush=True
                )
            except Exception as e:
                print(f"\n[Error decrypting private message: {e}]")

    def send_message(self, message):
        """Send encrypted message"""
        if not self.connected:
            print("Not connected to server")
            return

        try:
            encrypted = self.crypto.encrypt_message(message)
            msg = MessageProtocol.encode_message(MSG_TEXT, encrypted)
            self.socket.send(msg)
        except Exception as e:
            print(f"Error sending message: {e}")

    def send_private_message(self, target_user, message):
        """Send private message"""
        if not self.connected:
            print("Not connected to server")
            return

        try:
            encrypted = self.crypto.encrypt_message(message)
            msg = MessageProtocol.encode_message(MSG_PRIVATE, encrypted, target_user)
            self.socket.send(msg)
            print(f"[To {target_user}]: {message}")
        except Exception as e:
            print(f"Error sending private message: {e}")

    def send_command(self, command):
        """Send command to server"""
        if not self.connected:
            print("Not connected to server")
            return

        try:
            encrypted = MessageProtocol.__byte_2_b64__(self.crypto.encrypt_message(command))
            msg = MessageProtocol.encode_message(MSG_COMMAND, encrypted)
            self.socket.send(msg)
        except Exception as e:
            print(f"Error sending command: {e}")

    def disconnect(self):
        """Disconnect from server"""
        self.connected = False
        if self.socket:
            self.socket.close()


def main(new: bool = False):
    client = SecureCommClient()

    print("=== Secure Communication Client ===")
    host = input("Server host [127.0.0.1]: ") or "127.0.0.1"
    try:
        port = int(input("Server port [8080]: ") or 8080)
    except ValueError:
        print("Port must be integer")
        sys.exit()

    username = input("Username: ")
    password = getpass("Password: ")
    if new:
        password2 = getpass("ConfirmPassword: ")

        if password2 != password:
            sys.exit("Password mismatch.")

    if not client.connect(host, port, username, password, new=new):
        return

    print("\nCommands:")
    print("/list - Show online users")
    print("/msg username message - Send private message")
    print("/exit - Disconnect")
    print("Type normally to broadcast\n")

    try:
        while client.connected:
            user_input = input("You: ")

            if user_input.startswith("/"):
                if user_input == CMD_EXIT:
                    break
                elif user_input.startswith(CMD_PRIVATE):
                    client.send_command(user_input)
                else:
                    client.send_command(user_input)
            else:
                client.send_message(user_input)

    except KeyboardInterrupt:
        print("\nDisconnecting...")
    finally:
        client.disconnect()


if __name__ == "__main__":
    main()
