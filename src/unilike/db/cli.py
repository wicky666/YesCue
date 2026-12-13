"""Local database migration CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

from unilike.db.migrate import downgrade_base, upgrade_head
from unilike.db.seeds import seed_dimensions
from unilike.db.engine import create_session_factory, make_engine, session_scope
from unilike.identity import bootstrap_owner
from unilike.paths import resolve_database_path


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="unilike-db")
    parser.add_argument(
        "command",
        choices=("upgrade", "downgrade", "bootstrap"),
        help="upgrade schema, downgrade to empty, or bootstrap owner+seeds",
    )
    parser.add_argument(
        "--database",
        type=Path,
        default=None,
        help="Absolute SQLite path override (defaults to UNILIKE_DATABASE_PATH / data dir)",
    )
    args = parser.parse_args(argv)
    db_path = resolve_database_path(override=args.database)

    if args.command == "upgrade":
        upgrade_head(database_path=db_path)
        print(f"upgraded {db_path}")
        return
    if args.command == "downgrade":
        downgrade_base(database_path=db_path)
        print(f"downgraded {db_path}")
        return

    upgrade_head(database_path=db_path)
    engine = make_engine(db_path)
    factory = create_session_factory(engine)
    with session_scope(factory) as session:
        owner = bootstrap_owner(session)
        inserted = seed_dimensions(session)
    engine.dispose()
    print(f"bootstrapped owner={owner.id} dimensions_inserted={inserted} db={db_path}")


if __name__ == "__main__":
    main()
