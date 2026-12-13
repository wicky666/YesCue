"""Run ``uv run unilike-api``."""

from __future__ import annotations

import os

import uvicorn

from unilike.api.app import create_app


def main() -> None:
    host = os.environ.get("UNILIKE_API_HOST", "127.0.0.1")
    port = int(os.environ.get("UNILIKE_API_PORT", "8765"))
    app = create_app()
    print(f"UniLike pairing code: {app.state.pairing_code}", flush=True)  # noqa: T201
    print(f"UniLike confirm code: {app.state.confirm_code}", flush=True)  # noqa: T201
    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    main()
