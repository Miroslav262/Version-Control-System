import importlib
import traceback
from pathlib import Path
from typing import List, Protocol, Dict, Any


class Plugin(Protocol):
    name: str
    def on_event(self, event: str, data: Dict[str, Any]) -> None: ...


class PluginManager:
    def __init__(self, plugins_dir: Path):
        self.plugins_dir = plugins_dir
        self._plugins: List[Plugin] = []
        self.command_plugins = []

    def emit(self, event: str, data: Dict[str, Any]):
        for plugin in self._plugins:
            try:
                plugin.on_event(event, data)
            except Exception:
                pass

    def load_plugins(self):
        self._plugins.clear()
        self.command_plugins.clear()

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

            if hasattr(module, "register") and hasattr(module, "run"):
                self.command_plugins.append(module)

    def debug_log(self):
        print("=== PluginManager Debug Info ===")
        print(f"Plugins directory: {self.plugins_dir}")

        if not self.plugins_dir.exists():
            print("Directory does NOT exist")
            return

        print("\nFiles in directory:")
        for f in self.plugins_dir.glob("*.py"):
            print(" -", f.name)

        print("\nEvent plugins:")
        if not self._plugins:
            print(" (none)")
        else:
            for p in self._plugins:
                print(f" - {p.name}")

        print("\nCommand plugins:")
        if not self.command_plugins:
            print(" (none)")
        else:
            for p in self.command_plugins:
                print(f" - {p.name}")

        print("\nTotal event plugins:", len(self._plugins))
        print("Total command plugins:", len(self.command_plugins))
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

    def get_command_names(self):
        return [p.name for p in self.command_plugins]

    def get_command(self, name):
        for p in self.command_plugins:
            if p.name == name:
                return p
        return None
