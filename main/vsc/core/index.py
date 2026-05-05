import json
from pathlib import Path

class Index:
    def __init__(self, index_file: Path):
        self.index_file = index_file
        self.entries = {}
        self.load()

    def load(self):
        self.entries = {}

        if not self.index_file.exists():
            return

        for line in self.index_file.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            path, blob_hash = line.split(" ", 1)
            self.entries[path] = blob_hash

    def save(self):
        lines = [f"{path} {h}" for path, h in self.entries.items()]
        self.index_file.write_text("\n".join(lines), encoding="utf-8")

    def init(self):
        self.entries = {}
        self.save()

    def add(self, path: str, blob_hash: str):
        self.entries[path] = blob_hash
        self.save()

    def get_status(self, root: Path, store, head_files: dict):
        staged = []
        modified = []
        untracked = []

        for path, blob_hash in self.entries.items():
            if path not in head_files:
                staged.append(path)
            elif head_files[path] != blob_hash:
                staged.append(path)

        for p in root.rglob("*"):
            if p.is_dir():
                continue

            rel = str(p.relative_to(root))
            if rel.startswith(".vcs"):
                continue

            content = p.read_bytes()
            blob_hash = store.compute_hash(content)

            if rel in self.entries:
                if self.entries[rel] != blob_hash:
                    modified.append(rel)
                continue

            if rel not in head_files:
                untracked.append(rel)

        return {
            "staged": staged,
            "modified": modified,
            "untracked": untracked
        }

    def get_all(self) -> dict[str, str]:
        return dict(self.entries)

