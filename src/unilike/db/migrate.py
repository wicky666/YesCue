"""Programmatic Alembic upgrade/downgrade for tests and CLI."""

from __future__ import annotations

import os
from pathlib import Path

from alembic import command
from alembic.config import Config

from unilike.paths import find_project_root


def alembic_config(*, database_path: Path | None = None) -> Config:
    root = find_project_root()
    ini = root / "database" / "alembic.ini"
    cfg = Config(str(ini))
    cfg.set_main_option("script_location", str(root / "database" / "migrations"))
    if database_path is not None:
        os.environ["UNILIKE_DATABASE_PATH"] = str(database_path.resolve())
    return cfg


def upgrade_head(*, database_path: Path | None = None) -> None:
    command.upgrade(alembic_config(database_path=database_path), "head")


def downgrade_base(*, database_path: Path | None = None) -> None:
    command.downgrade(alembic_config(database_path=database_path), "base")


def downgrade_head(*, database_path: Path | None = None) -> None:
    """Compatibility alias used by early stubs; prefer downgrade_base."""
    downgrade_base(database_path=database_path)
