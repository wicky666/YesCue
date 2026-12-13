"""P1-01.01: data path resolution and temp DB isolation."""

from __future__ import annotations

import os
from pathlib import Path

from unilike.paths import (
    find_project_root,
    resolve_data_dir,
    resolve_database_path,
)


def test_find_project_root_from_repo_subdir(project_root: Path) -> None:
    assert find_project_root(project_root / "tests") == project_root.resolve()


def test_relative_data_dir_stable_across_cwd(
    project_root: Path, tmp_path: Path
) -> None:
    env = {"UNILIKE_DATA_DIR": ".local"}
    expected = (project_root / ".local").resolve()
    previous = Path.cwd()
    other = tmp_path / "other-cwd"
    other.mkdir()
    try:
        os.chdir(project_root)
        from_root = resolve_data_dir(env=env, project_root=project_root)
        os.chdir(other)
        from_other = resolve_data_dir(env=env, project_root=project_root)
    finally:
        os.chdir(previous)
    assert from_root == expected
    assert from_other == expected
    assert from_root == from_other


def test_temp_database_override_never_uses_personal_store(
    project_root: Path, temp_database_path: Path
) -> None:
    personal = resolve_database_path(
        env={"UNILIKE_DATA_DIR": ".local"},
        project_root=project_root,
    )
    isolated = resolve_database_path(
        env={"UNILIKE_DATA_DIR": ".local"},
        project_root=project_root,
        override=temp_database_path,
    )
    assert isolated == temp_database_path.resolve()
    assert isolated != personal
    assert personal.name == "unilike.sqlite3"
    assert ".local" in personal.parts
