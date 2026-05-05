from pathlib import Path
from .objects import ObjectStore
from .index import Index
from .commits import CommitManager
from .plugins import PluginManager


class Repository:

    def __init__(self, root: Path):
        self.root = Path(root)
        self.meta_dir = self.root / ".vcs"

        self.objects = ObjectStore(self.meta_dir / "objects")
        self.index = Index(self.meta_dir / "index")
        self.commits = CommitManager(self.meta_dir, self.objects, self.index)
        self.plugins = PluginManager(self.root / "plugins")

    def init(self) -> bool:
        created = False

        if not self.meta_dir.exists():
            self.meta_dir.mkdir()
            created = True

        (self.meta_dir / "objects").mkdir(exist_ok=True)

        self.index.init()
        self.commits.init()
        self.plugins.load_plugins()

        return created


    def add(self, path: str) -> list[str]:
        file_path = self.root / path

        if not file_path.exists():
            raise FileNotFoundError(f"Path '{path}' does not exist")

        added = []

        if file_path.is_dir():
            for p in file_path.rglob("*"):
                if p.is_dir():
                    continue

                rel = str(p.relative_to(self.root))
                if rel.startswith(".vcs"):
                    continue

                content = p.read_bytes()
                blob_hash = self.objects.store_blob(content)

                if rel in self.index.entries and self.index.entries[rel] == blob_hash:
                    continue

                self.index.add(rel, blob_hash)
                added.append(rel)

            return added

        content = file_path.read_bytes()
        blob_hash = self.objects.store_blob(content)
        rel = str(file_path.relative_to(self.root))

        if rel in self.index.entries and self.index.entries[rel] == blob_hash:
            raise ValueError(f"File '{rel}' is already staged and unchanged")

        self.index.add(rel, blob_hash)
        return [rel]

    def commit(self, message: str, author: str = "unknown") -> str:
        st = self.status()

        for path in st["modified"]:
            self.add(path)

        if not self.index.entries:
            print("Nothing to commit")
            return None

        self.plugins.emit("pre_commit", {"message": message, "author": author})
        commit_hash = self.commits.create_commit(message, author)
        self.plugins.emit("post_commit", {"hash": commit_hash})
        return commit_hash


    def checkout(self, target: str):
        st = self.status()
        if st["modified"] or st["staged"]:
            print("error: You have uncommitted changes.")
            print("Please commit or reset them before switching branches.")
            return

        branch_path = self.commits.refs_dir / target
        if branch_path.exists():
            self.commits.checkout_branch(target, self.root)
            self.commits.head_file.write_text(f"ref: refs/{target}")
            return

        self.commits.checkout(target, self.root)
        self.commits.head_file.write_text(target)


    def log(self):
        return self.commits.list_log()

    def status(self):
        head = self.commits._get_head_commit()
        head_files = {}

        if head:
            head_commit = self.commits.load_commit(head)
            head_files = head_commit["files"]

        return self.index.get_status(self.root, self.objects, head_files)


    def reset(self, path: str):
        if path not in self.index.entries:
            raise ValueError(f"File '{path}' is not staged")

        del self.index.entries[path]
        self.index.save()
