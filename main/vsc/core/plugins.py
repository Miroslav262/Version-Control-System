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

    def load_plugins(self):
        self._plugins.clear()
        if not self.plugins_dir.exists():
            return
        for file in self.plugins_dir.glob("*.py"):
            if file.name == "__init__.py":
                continue
            module_name = f"plugins.{file.stem}"
            module = importlib.import_module(module_name)
            if hasattr(module, "plugin"):
                self._plugins.append(module.plugin)

    def emit(self, event: str, data: Dict[str, Any]):
        for plugin in self._plugins:
            plugin.on_event(event, data)
