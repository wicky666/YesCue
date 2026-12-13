"""Start YesCue API for Playwright with a temp DB and publish pairing code."""

from __future__ import annotations

import os
from pathlib import Path

import uvicorn

from yescue.api.app import create_app

ROOT = Path(__file__).resolve().parents[1]
STATE_DIR = ROOT / "apps" / "web" / ".e2e"
PAIRING_FILE = STATE_DIR / "pairing.txt"
CONFIRM_FILE = STATE_DIR / "confirm.txt"
DB_FILE = STATE_DIR / "e2e.sqlite3"


def main() -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    if DB_FILE.exists():
        DB_FILE.unlink()
    for suffix in ("-wal", "-shm"):
        side = Path(str(DB_FILE) + suffix)
        if side.exists():
            side.unlink()

    os.environ["YESCUE_DATABASE_PATH"] = str(DB_FILE)
    app = create_app(database_path=DB_FILE)
    from phase_e_fixture import Fixture
    from yescue.github.client import GitHubClient
    fixture=Fixture()
    app.state.github_client_factory=lambda: GitHubClient(token="fixture", transport=fixture)
    PAIRING_FILE.write_text(app.state.pairing_code, encoding="utf-8")
    @app.middleware("http")
    async def next_test_pairing(request, call_next):
        response = await call_next(request)
        if request.url.path == "/v1/session" and request.method == "POST" and response.status_code < 300:
            pairing = app.state.yescue.security.rotate_pairing()
            PAIRING_FILE.write_text(pairing.code, encoding="utf-8")
        return response

    CONFIRM_FILE.write_text(app.state.confirm_code, encoding="utf-8")
    host = os.environ.get("YESCUE_API_HOST", "127.0.0.1")
    port = int(os.environ.get("YESCUE_API_PORT", "8765"))
    print(f"E2E API pairing code written to {PAIRING_FILE}", flush=True)
    uvicorn.run(app, host=host, port=port, log_level="warning")


if __name__ == "__main__":
    main()
