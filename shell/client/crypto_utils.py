from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

# from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hmac
import os
import secrets


class EnhancedCrypto:
    def __init__(self):
        self.private_key = None
        self.public_key = None
        self.session_key = None
        self.hmac_key = None

    def generate_keypair(self):
        """Generate RSA key pair"""
        self.private_key = rsa.generate_private_key(
            public_exponent=65537, key_size=2048
        )
        self.public_key = self.private_key.public_key()

    def get_public_key_bytes(self):
        """Export public key as bytes"""
        return self.public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )

    def load_public_key(self, key_bytes):
        """Load public key from bytes"""
        return serialization.load_pem_public_key(key_bytes)

    def key_exchange(self, peer_public_key_bytes):
        """Perform Diffie-Hellman like key exchange using RSA"""
        peer_public_key = self.load_public_key(peer_public_key_bytes)

        # Generate ephemeral session key
        self.session_key = secrets.token_bytes(32)
        self.hmac_key = secrets.token_bytes(32)

        # Encrypt session key with peer's public key
        encrypted_key = peer_public_key.encrypt(
            self.session_key + self.hmac_key,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None,
            ),
        )
        return encrypted_key

    def decrypt_session_key(self, encrypted_key):
        """Decrypt received session key"""
        decrypted = self.private_key.decrypt(
            encrypted_key,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None,
            ),
        )
        self.session_key = decrypted[:32]
        self.hmac_key = decrypted[32:]

    def encrypt_message(self, message):
        """Encrypt message with AES-GCM and add HMAC"""
        if isinstance(message, str):
            message = message.encode("utf-8")

        # Generate random IV
        iv = os.urandom(12)

        # Encrypt with AES-GCM
        cipher = Cipher(algorithms.AES(self.session_key), modes.GCM(iv))
        encryptor = cipher.encryptor()
        ciphertext = encryptor.update(message) + encryptor.finalize()

        # Create HMAC
        h = hmac.HMAC(self.hmac_key, hashes.SHA256())
        h.update(iv + ciphertext + encryptor.tag)
        mac = h.finalize()

        return iv + ciphertext + encryptor.tag + mac

    def decrypt_message(self, encrypted_data):
        """Decrypt message and verify HMAC"""
        iv = encrypted_data[:12]
        ciphertext = encrypted_data[12:-48]
        tag = encrypted_data[-48:-32]
        received_mac = encrypted_data[-32:]

        if not self.hmac_key:
            raise ValueError("Missing key")

        # Verify HMAC
        h = hmac.HMAC(self.hmac_key, hashes.SHA256())
        h.update(iv + ciphertext + tag)
        try:
            h.verify(received_mac)
        except Exception:
            raise ValueError("HMAC verification failed")

        # Decrypt
        cipher = Cipher(algorithms.AES(self.session_key), modes.GCM(iv, tag))
        decryptor = cipher.decryptor()
        plaintext = decryptor.update(ciphertext) + decryptor.finalize()

        return plaintext.decode("utf-8")
