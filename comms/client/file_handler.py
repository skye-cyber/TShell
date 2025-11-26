import os
import hashlib


class FileHandler:
    @staticmethod
    def read_file_chunks(file_path, chunk_size=1024):
        """Read file in chunks for efficient transfer"""
        with open(file_path, "rb") as f:
            while True:
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                yield chunk

    @staticmethod
    def write_file_chunks(file_path, chunks):
        """Write file from chunks"""
        with open(file_path, "wb") as f:
            for chunk in chunks:
                f.write(chunk)

    @staticmethod
    def get_file_info(file_path):
        """Get file information"""
        if not os.path.exists(file_path):
            return None

        file_size = os.path.getsize(file_path)
        file_name = os.path.basename(file_path)

        # Calculate file hash
        file_hash = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                file_hash.update(chunk)

        return {"name": file_name, "size": file_size, "hash": file_hash.hexdigest()}
