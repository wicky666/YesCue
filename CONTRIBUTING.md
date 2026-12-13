# Contributing

UniLike is a small Open Core product. Please read [MAINTENANCE](docs/delivery/MAINTENANCE.md) first.

## Before a change

1. Check [PROJECT-STATUS](docs/delivery/reports/PROJECT-STATUS.md) and [TASKS](TASKS.md).
2. Contract first: REST/MCP/schema, then implementation.
3. No secrets, tokens, personal exports, or live SQLite in commits.
4. Do not invent crowd endorsement or scrape others’ private Stars.

## Checks

```powershell
uv run pytest -q
npm --prefix apps/web run typecheck
npm --prefix apps/web run test:e2e -- --project=chromium
```

## Pull requests

- Branch from `main`: `feat/…`, `fix/…`, or a WBS id (`p2-01-…`).
- Explain **why** (Early Discovery / permission / cost), not only what.
- Keep algorithm responses explainable: version, data scope, sample sufficiency.
