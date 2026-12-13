"""Start a locked, loopback-only YesCue workspace."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "apps" / "web"
HOST = "127.0.0.1"


def require_ports():
    for port in (3000, 8765):
        with socket.socket() as probe:
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            try:
                probe.bind((HOST, port))
            except OSError:
                raise SystemExit(f"Port {port} unavailable. Close the conflicting service and retry.") from None


def prepare_web(env):
    node = shutil.which("node")
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if not npm or not node:
        raise SystemExit("Install Node.js 22.13+ and npm, then restart your terminal.")
    version = subprocess.check_output([node, "-p","process.versions.node"],env=env,text=True)
    if tuple(map(int,version.strip().split(".")[:2])) < (22,12):
        raise SystemExit("Update Node.js to 22.13+ or 24 LTS.")
    lock = hashlib.sha256((WEB/"package-lock.json").read_bytes()).hexdigest()
    stamp = WEB / "node_modules" / ".yescue-lock"
    cli = WEB / "node_modules" / "next" / "dist" / "bin" / "next"
    if not cli.exists() or not stamp.is_file() or stamp.read_text() != lock:
        subprocess.run([npm,"ci","--no-fund","--no-audit"],cwd=WEB,env=env,check=True)
        stamp.write_text(lock)
    signature = hashlib.sha256(lock.encode())
    for p in sorted([*WEB.glob("*.*"), *WEB.joinpath("src").rglob("*")]):
        if p.is_file() and p.suffix in {".ts",".tsx",".css",".js",".mjs",".json",".svg"}:
            signature.update(str(p.relative_to(WEB)).encode())
            signature.update(p.read_bytes())
    build = WEB / ".next" / "yescue-build"
    if not (WEB/".next"/"BUILD_ID").exists() or not build.is_file() or build.read_text()!=signature.hexdigest():
        subprocess.run([node,str(cli),"build"],cwd=WEB,env=env,check=True)
        build.write_text(signature.hexdigest())
    return [node,str(cli),"start","-H",HOST,"-p","3000"]


def main(*, smoke=False):
    require_ports()
    web = {k:v for k,v in os.environ.items()
           if not k.upper().startswith(("YESCUE_", "GH_", "GITHUB_", "NEXT_PUBLIC_"))}
    web.update(NEXT_TELEMETRY_DISABLED="1", YESCUE_API_ORIGIN="http://127.0.0.1:8765")
    command = prepare_web(web)
    require_ports()
    api = dict(os.environ, YESCUE_API_HOST=HOST, YESCUE_API_PORT="8765")
    api.pop("YESCUE_MCP_TOKEN",None)
    if smoke and (not api.get("YESCUE_DATABASE_PATH") or api.get("YESCUE_GITHUB_TOKEN")):
        raise SystemExit("Smoke requires a temporary database and no GitHub credential.")
    children=[]
    try:
        children.append(subprocess.Popen([sys.executable,"-m","yescue.api"],cwd=ROOT,env=api,
                                          stdout=subprocess.DEVNULL if smoke else None))
        children.append(subprocess.Popen(command,cwd=WEB,env=web))
        for _ in range(200):
            if any(p.poll() is not None for p in children):
                raise SystemExit("Service stopped during startup. Check ports and dependencies.")
            try:
                for port in (8765,3000):
                    with socket.create_connection((HOST,port),timeout=0.3):
                        pass
                break
            except OSError:
                time.sleep(0.2)
        else:
            raise SystemExit("Startup timeout. Check local ports.")
        print("Open http://127.0.0.1:3000  |  Ctrl+C to stop",flush=True)
        if smoke:
            from urllib.request import urlopen
            with urlopen("http://127.0.0.1:3000/healthz",timeout=10) as r:
                assert r.status==200
            return
        while all(p.poll() is None for p in children):
            time.sleep(0.4)
        raise SystemExit("Service stopped. Restart YesCue to reconnect.")
    except KeyboardInterrupt:
        pass
    finally:
        for proc in reversed(children):
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=10)


if __name__=="__main__":
    main()
