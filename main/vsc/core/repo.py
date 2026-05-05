from pathlib import Path
from .objects import ObjectStore
from .index import Index
from .commits import CommitManager
from .plugins import PluginManager

from vsc import plugins as plugins_pkg

class Repository:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.meta_dir = self.root / ".vcs"

        self.objects = ObjectStore(self.meta_dir / "objects")
        self.index = Index(self.meta_dir / "index")
        self.commits = CommitManager(self.meta_dir, self.objects, self.index)

        plugins_dir = Path(plugins_pkg.__file__).parent
        self.plugins = PluginManager(plugins_dir)

        self.plugins.load_plugins()


    def init(self) -> bool:
        created = False

        if not self.meta_dir.exists():
            self.meta_dir.mkdir()
            created = True

        (self.meta_dir / "objects").mkdir(exist_ok=True)

        self.index.init()
        self.commits.init()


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

        suggest = self.commits.suggest_branch(target)
        if suggest:
            print(f"error: branch '{target}' not found")
            print(f"Did you mean '{suggest}'?")
            return

        try:
            self.commits.checkout(target, self.root)
            self.commits.head_file.write_text(target)  # detached HEAD
        except FileNotFoundError:
            print(f"error: neither branch nor commit '{target}' exists")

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

    def merge(self, branch: str):
        st = self.status()
        if st["modified"] or st["staged"]:
            print("error: You have uncommitted changes.")
            print("Please commit or reset them before merging.")
            return

        branch_path = self.commits.refs_dir / branch
        if not branch_path.exists():
            print(f"error: Branch '{branch}' does not exist")
            return

        ours = self.commits._get_head_commit()
        theirs = branch_path.read_text().strip()

        merged_files = self.commits.merge_commits(ours, theirs)

        for p in self.root.rglob("*"):
            if p.is_dir():
                continue
            rel = str(p.relative_to(self.root))
            if rel.startswith(".vcs"):
                continue
            if rel not in merged_files:
                p.unlink()

        for path, blob_hash in merged_files.items():
            content = self.objects.load_blob(blob_hash)
            file_path = self.root / path
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_bytes(content)

        self.index.entries.clear()
        for path, blob_hash in merged_files.items():
            self.index.entries[path] = blob_hash
        self.index.save()

        merge_msg = f"Merge branch '{branch}'"
        commit_hash = self.commits.create_merge_commit(merge_msg, "unknown", theirs)

        print(f"Merged branch '{branch}' into current branch")
        print(f"Created merge commit {commit_hash[:8]}")
