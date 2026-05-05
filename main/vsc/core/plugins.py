import importlib
from pathlib import Path
from typing import List, Protocol, Dict, Any


class Plugin(Protocol):
    name: str
    def on_event(self, event: str, data: Dict[str, Any]) -> None: ...


class PluginManager:
    def __init__(self, plugins_dir: Path):
        self.plugins_dir = plugins_dir
        self._plugins: List[Plugin] = []

    def debug_log(self):
        print("=== PluginManager Debug Info ===")
        print(f"Plugins directory: {self.plugins_dir}")

        if not self.plugins_dir.exists():
            print("Directory does NOT exist")
            return

        print("\nFiles in directory:")
        for f in self.plugins_dir.glob("*.py"):
            print(" -", f.name)

        print("\nLoaded plugins:")
        if not self._plugins:
            print(" (none)")
        else:
            for p in self._plugins:
                print(f" - {p.name}")

        print("\nTotal loaded:", len(self._plugins))
        print("================================")

    def reload(self):
        print("[PluginManager] Reloading plugins...")

        import sys
        for file in self.plugins_dir.glob("*.py"):
            if file.name == "__init__.py":
                continue
            module_name = f"vsc.plugins.{file.stem}"
            if module_name in sys.modules:
                print(f"[PluginManager] Unloading {module_name}")
                del sys.modules[module_name]

        self.load_plugins()

    def load_plugins(self):
        self._plugins.clear()

        if not self.plugins_dir.exists():
            return

        for file in self.plugins_dir.glob("*.py"):
            if file.name == "__init__.py":
                continue

            module_name = f"vsc.plugins.{file.stem}"

            try:
                module = importlib.import_module(module_name)
            except Exception:
                continue

            if hasattr(module, "plugin"):
                self._plugins.append(module.plugin)

    def emit(self, event: str, data: Dict[str, Any]):
        for plugin in self._plugins:
            try:
                plugin.on_event(event, data)
            except Exception:
                pass

