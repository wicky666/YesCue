# UniLike

**Endorse Everything.**  
**Discover What Matters.**  
**Give AI Access to Human Judgment.**

Local-first **Early Discovery** for people and agents: find projects a specific circle already cares about while overall heat is still low.

```text
Open-source tool  →  Value relationship network  →  Value discovery engine
     (users)              (authorized data)              (own algorithms)
```

This repository is **v0.1 Scout** — a usable personal vault plus explainable discovery on your machine. It is Open Core: the engines stay open; cloud network, billing, and remote MCP are not in this tag.

## What works in v0.1

| Surface | Capability |
| --- | --- |
| GitHub Importer | Your public Stars, stable IDs, pagination |
| Endorsements | Dimensions, reasons, source types, history (state + events) |
| Interest dashboard | Topics, languages, months, sources, coverage |
| Discover | Personal match + collaborative Jaccard/Cosine over **consented** peers |
| Value Graph | Bipartite people–objects; early = they have it, you do not |
| REST + Web | Loopback app: Home, Likes, Discover, Graph, Profile, GitHub, MCP |
| MCP (STDIO) | Local tools for Codex and other clients; writes need Web approval |

**Not in v0.1:** remote MCP/OAuth, fake crowd proof, paid ranking, X/Nostr adapters, Kafka, microservices.

Core ranking uses Jaccard / Cosine — **no LLM on the discovery path**. Scores ship with `algorithm_version`, `data_scope`, explanation, and sample sufficiency.

## Run locally (Windows)

```powershell
uv sync --extra dev
uv run python -m unilike.api

# another terminal
cd apps\web
npm install
npm run dev
```

Pair the browser with the one-time code printed by the API, then open [http://127.0.0.1:3000](http://127.0.0.1:3000).

Install: [docs/delivery/INSTALL_WINDOWS.md](docs/delivery/INSTALL_WINDOWS.md) · MCP: [docs/delivery/MCP_LOCAL_CLIENT.md](docs/delivery/MCP_LOCAL_CLIENT.md)

## Product principles

- **Early Discovery** — quiet, high-signal objects over popularity
- **MCP First** — agents read under permission; write is never implicit
- **Own Your Data** — private by default; export, revoke, delete
- **Zero LLM in the core path** — algorithms you can recompute
- **Open Core** — useful OSS; charge later for network and hosted discovery

## Docs

| Topic | Link |
| --- | --- |
| Commercial / Open Core | [COMMERCIAL](docs/intent/COMMERCIAL.md) |
| Architecture | [ARCHITECTURE](docs/design/ARCHITECTURE.md) |
| REST / MCP | [API_SPEC](docs/design/API_SPEC.md) · [MCP_SPEC](docs/design/MCP_SPEC.md) |
| How we maintain this repo | [MAINTENANCE](docs/delivery/MAINTENANCE.md) |
| Status | [PROJECT-STATUS](docs/delivery/reports/PROJECT-STATUS.md) |

## License

MIT — see [LICENSE](LICENSE). Tokens, personal exports, and live databases stay out of git.
