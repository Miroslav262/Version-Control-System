import json
import hashlib
from pathlib import Path
from datetime import datetime


class CommitManager:
    def __init__(self, meta_dir: Path, objects, index):
        self.meta_dir = meta_dir
        self.objects = objects
        self.index = index
        self.refs_dir = meta_dir / "refs"
        self.head_file = meta_dir / "HEAD"

    def init(self):
        self.refs_dir.mkdir(exist_ok=True)

        if not self.head_file.exists():
            self.head_file.write_text("ref: refs/main")

        main_ref = self.refs_dir / "main"
        if not main_ref.exists():
            main_ref.write_text("")


    def _get_head_ref(self) -> Path | None:
        content = self.head_file.read_text().strip()

        if content.startswith("ref: "):
            return self.meta_dir / content[5:]

        return None

    def _get_head_commit(self) -> str | None:
        ref = self._get_head_ref()

        if ref is None:
            text = self.head_file.read_text().strip()
            return text if text else None

        text = ref.read_text().strip()
        return text if text else None

    def _write_head_commit(self, commit_hash: str):
        ref = self._get_head_ref()

        if ref is None:
            self.head_file.write_text(commit_hash)
        else:
            ref.write_text(commit_hash)


    def create_commit(self, message: str, author: str) -> str:
        parent = self._get_head_commit()
        files = self.index.get_all()

        commit_obj = {
            "type": "commit",
            "message": message,
            "author": author,
            "timestamp": datetime.utcnow().isoformat(),
            "parent": parent,
            "files": files
        }

        data = json.dumps(commit_obj, indent=2).encode("utf-8")
        commit_hash = hashlib.sha256(data).hexdigest()

        obj_path = self.objects.objects_dir / commit_hash
        obj_path.write_bytes(data)

        self._write_head_commit(commit_hash)

        self.index.entries.clear()
        for path, blob_hash in files.items():
            self.index.entries[path] = blob_hash
        self.index.save()

        return commit_hash


    def _resolve_hash(self, prefix: str) -> str:
        prefix = prefix.lower()
        matches = []

        for obj in self.objects.objects_dir.iterdir():
            name = obj.name.lower()
            if name.startswith(prefix):
                matches.append(name)

        if not matches:
            raise FileNotFoundError(f"Object {prefix} not found")

        if len(matches) > 1:
            raise ValueError(f"Ambiguous hash prefix {prefix}")

        return matches[0]

    def load_commit(self, hash_: str) -> dict:
        full_hash = self._resolve_hash(hash_)
        data = self.objects.load_blob(full_hash)
        return json.loads(data.decode("utf-8"))

    def list_log(self):
        log = []
        cur = self._get_head_commit()

        while cur:
            commit = self.load_commit(cur)
            log.append({"hash": cur, **commit})
            cur = commit["parent"]

        return log


    def checkout(self, commit_hash: str, root: Path):
        full_hash = self._resolve_hash(commit_hash)
        commit = self.load_commit(full_hash)
        files = commit["files"]

        for p in root.rglob("*"):
            if p.is_dir():
                continue

            rel = str(p.relative_to(root))
            if rel.startswith(".vcs"):
                continue

            if rel not in files:
                p.unlink()

        for path, blob_hash in files.items():
            content = self.objects.load_blob(blob_hash)
            file_path = root / path
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_bytes(content)

        self.index.entries.clear()
        for path, blob_hash in files.items():
            self.index.entries[path] = blob_hash
        self.index.save()


    def list_branches(self):
        return [ref.name for ref in self.refs_dir.iterdir() if ref.is_file()]

    def create_branch(self, name: str):
        branch_path = self.refs_dir / name
        if branch_path.exists():
            raise ValueError(f"Branch '{name}' already exists")

        head = self._get_head_commit()
        if not head:
            raise ValueError("No commits yet")

        branch_path.write_text(head)

    def checkout_branch(self, name: str, root: Path):
        branch_path = self.refs_dir / name
        if not branch_path.exists():
            raise ValueError(f"Branch '{name}' does not exist")

        commit_hash = branch_path.read_text().strip()
        self.checkout(commit_hash, root)

    def suggest_branch(self, name: str) -> str | None:
        branches = self.list_branches()

        for b in branches:
            if b.startswith(name[:2]):
                return b

        def dist(a, b):
            if len(a) < len(b):
                a, b = b, a
            if len(b) == 0:
                return len(a)
            prev = list(range(len(b) + 1))
            for i, ca in enumerate(a, 1):
                curr = [i]
                for j, cb in enumerate(b, 1):
                    curr.append(min(
                        prev[j] + 1,
                        curr[j - 1] + 1,
                        prev[j - 1] + (ca != cb)
                    ))
                prev = curr
            return prev[-1]

        best = None
        best_d = 999

        for b in branches:
            d = dist(name, b)
            if d < best_d:
                best_d = d
                best = b

        return best if best_d <= 3 else None

    def merge_commits(self, ours: str, theirs: str) -> dict:
        ours_commit = self.load_commit(ours)
        theirs_commit = self.load_commit(theirs)

        ours_files = ours_commit["files"]
        theirs_files = theirs_commit["files"]

        merged = {}

        for path, blob in ours_files.items():
            merged[path] = blob

        for path, blob in theirs_files.items():
            if path not in merged:
                merged[path] = blob
                continue

            if merged[path] == blob:
                continue

            merged[path] = blob

        return merged

    def create_merge_commit(self, message: str, author: str, merge_parent: str) -> str:
        parent = self._get_head_commit()
        files = self.index.get_all()

        commit_obj = {
            "type": "commit",
            "message": message,
            "author": author,
            "timestamp": datetime.utcnow().isoformat(),
            "parent": parent,
            "merge_parent": merge_parent,
            "files": files
        }

        data = json.dumps(commit_obj, indent=2).encode("utf-8")
        commit_hash = hashlib.sha256(data).hexdigest()

        obj_path = self.objects.objects_dir / commit_hash
        obj_path.write_bytes(data)

        self._write_head_commit(commit_hash)

        self.index.entries.clear()
        for path, blob_hash in files.items():
            self.index.entries[path] = blob_hash
        self.index.save()

        return commit_hash
