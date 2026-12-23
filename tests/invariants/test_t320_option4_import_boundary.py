"""Keep the T-320 option-4 fixture out of runtime composition by construction."""

from __future__ import annotations

import ast
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGET = "trader.execution.t320_option4_fixture"
ENTRY_POINTS = (
    "trader.api.app",
    "trader.runtime.composition",
    "trader.runtime.factory",
    "trader.runtime.services",
)


def _module_paths() -> dict[str, Path]:
    source = ROOT / "src"
    result: dict[str, Path] = {}
    for path in (source / "trader").rglob("*.py"):
        parts = path.relative_to(source).with_suffix("").parts
        name = ".".join(parts[:-1] if parts[-1] == "__init__" else parts)
        result[name] = path
    return result


def _imports(path: Path, module: str) -> set[str]:
    package = module if path.name == "__init__.py" else module.rpartition(".")[0]
    result: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"), filename=str(path))):
        if isinstance(node, ast.Import):
            result.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            target = node.module or ""
            if node.level:
                target = importlib.util.resolve_name("." * node.level + target, package)
            result.add(target)
            result.update(f"{target}.{alias.name}" for alias in node.names)
    return result


def test_option4_fixture_is_not_reachable_from_runtime_entry_points() -> None:
    modules = _module_paths()
    graph = {name: _imports(path, name) for name, path in modules.items()}
    visited: set[str] = set()
    pending = list(ENTRY_POINTS)
    while pending:
        current = pending.pop()
        if current in visited:
            continue
        visited.add(current)
        assert current != TARGET, f"fixture reached runtime through {current}"
        pending.extend(target for target in graph.get(current, ()) if target in modules)
