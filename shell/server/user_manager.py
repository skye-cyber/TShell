import sqlite3
import hashlib
import secrets
from threading import Lock


class UserManager:
    def __init__(self, db_path="users.db"):
        self.db_path = db_path
        self.lock = Lock()
        # self.init_db()

    def init_db(self):
        """Initialize database"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    username TEXT PRIMARY KEY,
                    password_hash TEXT NOT NULL,
                    salt TEXT NOT NULL,
                    public_key TEXT
                )
            """)
            conn.commit()
            conn.close()
        return True

    def register_user(self, username, password, public_key=None) -> bool:
        """Register new user"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            print("Checking ...")
            # Check if user exists
            cursor.execute("SELECT username FROM users WHERE username = ?", (username,))
            if cursor.fetchone():
                conn.close()
                return False

            # Hash password with salt
            salt = secrets.token_hex(16)
            password_hash = hashlib.pbkdf2_hmac(
                "sha256", password.encode(), salt.encode(), 100000
            ).hex()

            cursor.execute(
                "INSERT INTO users (username, password_hash, salt, public_key) VALUES (?, ?, ?, ?)",
                (username, password_hash, salt, public_key),
            )
            conn.commit()
            conn.close()
            return True

    def authenticate_user(self, username, password):
        """Authenticate user"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                "SELECT password_hash, salt FROM users WHERE username = ?", (username,)
            )
            result = cursor.fetchone()
            conn.close()

            if not result:
                return False

            stored_hash, salt = result
            computed_hash = hashlib.pbkdf2_hmac(
                "sha256", password.encode(), salt.encode(), 100_000
            ).hex()

            return secrets.compare_digest(stored_hash, computed_hash)

    def user_exists(self, username) -> bool:
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                "SELECT username FROM users WHERE username = ?", (username,)
            )
            result = cursor.fetchone()
            conn.close()

            return bool(result)
