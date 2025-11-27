from threading import Lock
import time
from ..shared.constants import HEARTBEAT_TIMEOUT


class SessionManager:
    def __init__(self):
        self.sessions = {}  # username -> session_data
        self.connections = {}  # username -> (conn, addr, crypto)
        self.lock = Lock()

    def add_session(self, username, conn, addr, crypto):
        """Add user session"""
        with self.lock:
            self.connections[username] = (conn, addr, crypto)
            self.sessions[username] = {
                "login_time": time.time(),
                "last_heartbeat": time.time(),
                "status": "online",
            }

    def remove_session(self, username):
        """Remove user session"""
        with self.lock:
            if username in self.connections:
                del self.connections[username]
            if username in self.sessions:
                del self.sessions[username]

    def get_connection(self, username):
        """Get connection for user"""
        with self.lock:
            return self.connections.get(username)

    def get_online_users(self):
        """Get list of online users"""
        with self.lock:
            return list(self.connections.keys())

    def update_heartbeat(self, username):
        """Update heartbeat timestamp"""
        with self.lock:
            if username in self.sessions:
                self.sessions[username]["last_heartbeat"] = time.time()

    def check_timeouts(self):
        """Check for timed out connections"""
        current_time = time.time()
        timed_out = []

        with self.lock:
            for username, session in self.sessions.items():
                if (
                    current_time - session["last_heartbeat"] > HEARTBEAT_TIMEOUT
                ):  # 30 second timeout
                    timed_out.append(username)

            for username in timed_out:
                if username in self.connections:
                    conn, addr, crypto = self.connections[username]
                    try:
                        conn.close()
                    except Exception:
                        pass
                    del self.connections[username]
                del self.sessions[username]

        return timed_out
