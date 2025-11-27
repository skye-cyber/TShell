import sys
import socket
import threading
import base64
import time
from ..shared.protocol import MessageProtocol
from ..shared.constants import (
    MSG_AUTH,
    MSG_ERROR,
    MSG_PRIVATE,
    MSG_TEXT,
    MSG_COMMAND,
    CMD_LIST_USERS,
    CMD_PRIVATE,
    MSG_HEARTBEAT,
    HEARTBEAT_INTERVAL,
)
from .user_manager import UserManager
from .session_manager import SessionManager
from ..client.crypto_utils import EnhancedCrypto


class SecureCommServer:
    def __init__(self, host="0.0.0.0", port=8080):
        self.host = host
        self.port = port
        self.user_manager = UserManager()
        self.user_manager.init_db()
        self.session_manager = SessionManager()
        self.server_crypto = EnhancedCrypto()
        self.running = False
        self.msprotocol = MessageProtocol()

        # Generate server keypair
        self.server_crypto.generate_keypair()

    def _init_db_(self):
        return self.user_manager.init_db()

    def start(self):
        """Start the server"""
        self.running = True
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.socket.bind((self.host, self.port))
        self.socket.listen()

        print(f"[*] Secure Communication Server listening on {self.host}:{self.port}")

        # Start heartbeat monitor
        heartbeat_thread = threading.Thread(target=self.heartbeat_monitor)
        heartbeat_thread.daemon = True
        heartbeat_thread.start()

        try:
            while self.running:
                conn, addr = self.socket.accept()
                client_thread = threading.Thread(
                    target=self.handle_client, args=(conn, addr)
                )
                client_thread.daemon = True
                client_thread.start()
        except KeyboardInterrupt:
            print("\n[*] Shutting down server...")
        finally:
            self.socket.close()

    def heartbeat_monitor(self):
        """Monitor client heartbeats"""
        while self.running:
            time.sleep(HEARTBEAT_INTERVAL)  # Check every 10 seconds
            timed_out = self.session_manager.check_timeouts()
            for username in timed_out:
                print(f"[!] {username} timed out")

    def handle_client(self, conn, addr):
        """Handle client connection"""
        client_crypto = EnhancedCrypto()
        username = None

        try:
            # Send server public key
            conn.send(self.server_crypto.get_public_key_bytes())

            # Receive client public key
            client_pubkey = conn.recv(1024)
            client_crypto.load_public_key(client_pubkey)

            # Perform key exchange
            encrypted_session_key = client_crypto.key_exchange(client_pubkey)
            conn.send(encrypted_session_key)

            # Authentication
            auth_msg = MessageProtocol.decode_message(conn)
            if not auth_msg or auth_msg["type"] != MSG_AUTH:
                raise Exception("Authentication required")

            username = client_crypto.decrypt_message(MessageProtocol.__b64_2_bytes__(auth_msg["data"]["username"]))
            password = client_crypto.decrypt_message(MessageProtocol.__b64_2_bytes__(auth_msg["data"]["password"]))

            new = auth_msg["data"]["is_new_user"]

            print(username, password)

            if new:
                print("Registering new user")
                self.register(username, password, client_pubkey)

            if not self.user_manager.user_exists(username):
                error_msg = MessageProtocol.encode_message(
                    MSG_ERROR, MessageProtocol.__byte_2_b64__(client_crypto.encrypt_message("Invalid username."))
                )
                conn.send(error_msg)
                return

            elif not self.user_manager.authenticate_user(username, password):
                error_msg = MessageProtocol.encode_message(
                    MSG_ERROR,
                    MessageProtocol.__byte_2_b64__(client_crypto.encrypt_message("Authentication failed"))
                )
                conn.send(error_msg)
                return

            # Add to session manager
            self.session_manager.add_session(username, conn, addr, client_crypto)

            # Send success message
            success_msg = MessageProtocol.encode_message(
                MSG_AUTH,
                MessageProtocol.__byte_2_b64__(client_crypto.encrypt_message("Authentication successful"))
            )
            conn.send(success_msg)

            print(f"[+] {username} connected from {addr}")

            # Main message loop
            while self.running:
                message = MessageProtocol.decode_message(conn)
                if not message:
                    break

                self.process_message(username, message, conn, client_crypto)

        except Exception as e:
            raise
            print(f"[-] Error with {addr}: {e}")
        finally:
            if username:
                self.session_manager.remove_session(username)
                print(f"[-] {username} disconnected")
            conn.close()

    def register(self, username, password, pk):
        try:
            if self.user_manager.user_exists(username):
                sys.exit("Username is already take")

            self.user_manager.register_user(username, password, pk)

        except Exception as e:
            print(f"[-] Error registering {username}: {e}")

    def process_message(self, username, message, conn, crypto):
        """Process incoming messages"""
        msg_type = message["type"]

        if msg_type == MSG_HEARTBEAT:
            self.session_manager.update_heartbeat(username)
            return

        elif msg_type == MSG_TEXT:
            decrypted_data = crypto.decrypt_message(message["data"])
            print(f"[{username}] {decrypted_data}")

            # Broadcast to all users
            self.broadcast_message(username, decrypted_data)

        elif msg_type == MSG_PRIVATE:
            target_user = message["target"]
            decrypted_data = crypto.decrypt_message(message["data"])

            print(f"[{username} -> {target_user}] {decrypted_data}")
            self.send_private_message(username, target_user, decrypted_data)

        elif msg_type == MSG_COMMAND:
            command = message["data"]
            self.handle_command(username, command, conn, crypto)

    def broadcast_message(self, sender, message):
        """Broadcast message to all users"""
        online_users = self.session_manager.get_online_users()
        for user in online_users:
            if user != sender:
                conn, addr, user_crypto = self.session_manager.get_connection(user)
                if conn:
                    try:
                        encrypted_msg = user_crypto.encrypt_message(
                            f"{sender}: {message}"
                        )
                        msg = MessageProtocol.encode_message(MSG_TEXT, encrypted_msg)
                        conn.send(msg)
                    except Exception:
                        pass

    def send_private_message(self, sender, target, message):
        """Send private message to specific user"""
        target_conn = self.session_manager.get_connection(target)
        if target_conn:
            conn, addr, crypto = target_conn
            try:
                encrypted_msg = crypto.encrypt_message(f"[PM from {sender}]: {message}")
                msg = MessageProtocol.encode_message(MSG_PRIVATE, encrypted_msg, sender)
                conn.send(msg)
            except Exception:
                pass

    def handle_command(self, username, command, conn, crypto):
        """Handle client commands"""
        command = crypto.decrypt_message(MessageProtocol.__b64_2_bytes__(command))

        if command == CMD_LIST_USERS:
            online_users = self.session_manager.get_online_users()
            user_list = ", ".join(online_users)
            response = f"Online users: {user_list}"

        elif command.startswith(CMD_PRIVATE):
            # Format: /msg username message
            parts = command.split(" ", 2)
            if len(parts) >= 3:
                target_user = parts[1]
                message = parts[2]

                if target_user in self.session_manager.get_online_users():
                    encrypted_msg = crypto.encrypt_message(message)
                    private_msg = MessageProtocol.encode_message(
                        MSG_PRIVATE, encrypted_msg, target_user
                    )
                    conn.send(private_msg)
                    response = f"Private message sent to {target_user}"
                else:
                    response = f"User {target_user} not found or offline"
            else:
                response = "Usage: /msg username message"

        else:
            response = f"Unknown command: {command}"

        # Send command response
        encrypted_response = crypto.encrypt_message(response)
        cmd_response = MessageProtocol.encode_message(MSG_TEXT, encrypted_response)
        conn.send(cmd_response)


if __name__ == "__main__":
    server = SecureCommServer()
    server.start()
