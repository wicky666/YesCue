"""Resolve Windows-safe absolute data and database paths from the project root."""

from __future__ import annotations

import os
from pathlib import Path

_MARKERS = ("pyproject.toml", "AGENTS.md", "START-HERE.md")
_DEFAULT_RELATIVE_DATA_DIR = ".local"
_DEFAULT_DB_NAME = "unilike.sqlite3"


def find_project_root(start: Path | None = None) -> Path:
    """
    Locate the UniLike project root.

    Order: explicit start, UNILIKE_PROJECT_ROOT, process cwd, then this
    package file location. Relative data paths stay anchored to the repo even
    when an MCP client launches the server from another working directory.
    """
    env_root = os.environ.get("UNILIKE_PROJECT_ROOT", "").strip()
    search_bases: list[Path] = []
    if start is not None:
        search_bases.append(start.resolve())
    if env_root:
        return Path(env_root).resolve()
    search_bases.append(Path.cwd().resolve())
    search_bases.append(Path(__file__).resolve())

    seen: set[Path] = set()
    for base in search_bases:
        for candidate in (base, *base.parents):
            if candidate in seen:
                continue
            seen.add(candidate)
            if any((candidate / marker).exists() for marker in _MARKERS):
                return candidate
    raise FileNotFoundError(
        "Unable to locate UniLike project root. Set UNILIKE_PROJECT_ROOT "
        "or use absolute UNILIKE_DATA_DIR / UNILIKE_DATABASE_PATH."
    )


def resolve_data_dir(
    *,
    env: dict[str, str] | None = None,
    project_root: Path | None = None,
) -> Path:
    """
    Return the absolute data directory.

    Relative UNILIKE_DATA_DIR values are resolved from the project root, so the
    same store is used regardless of the process working directory.
    """
    values = env if env is not None else os.environ
    configured = values.get("UNILIKE_DATA_DIR", _DEFAULT_RELATIVE_DATA_DIR).strip()
    if not configured:
        configured = _DEFAULT_RELATIVE_DATA_DIR
    path = Path(configured)
    if path.is_absolute():
        return path.resolve()
    root = (project_root or find_project_root()).resolve()
    return (root / path).resolve()


def resolve_database_path(
    *,
    env: dict[str, str] | None = None,
    project_root: Path | None = None,
    override: Path | None = None,
) -> Path:
    """
    Return the absolute SQLite path.

    Tests pass ``override`` (typically a temporary file) so they never touch
    the developer's personal database.
    """
    if override is not None:
        return override.resolve()
    values = env if env is not None else os.environ
    configured = values.get("UNILIKE_DATABASE_PATH", "").strip()
    if configured:
        path = Path(configured)
        if path.is_absolute():
            return path.resolve()
        root = (project_root or find_project_root()).resolve()
        return (root / path).resolve()
    return resolve_data_dir(env=values, project_root=project_root) / _DEFAULT_DB_NAME


def ensure_data_dir(data_dir: Path) -> Path:
    """Create the data directory if missing and return it."""
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir
