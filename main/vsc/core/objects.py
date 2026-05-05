import hashlib
from pathlib import Path

class ObjectStore:
    def __init__(self, objects_dir: Path):
        self.objects_dir = objects_dir
        self.objects_dir.mkdir(parents=True, exist_ok=True)

    def compute_hash(self, data: bytes) -> str:
        """Публичный метод для вычисления SHA-256."""
        return hashlib.sha256(data).hexdigest()

    def store_blob(self, data: bytes) -> str:
        """Сохраняет blob и возвращает его SHA-256."""
        h = self.compute_hash(data)
        obj_path = self.objects_dir / h

        if not obj_path.exists():
            obj_path.write_bytes(data)

        return h

    def load_blob(self, hash_: str) -> bytes:
        """Загружает blob по хэшу."""
        obj_path = self.objects_dir / hash_
        if not obj_path.exists():
            raise FileNotFoundError(f"Object {hash_} not found")
        return obj_path.read_bytes()
