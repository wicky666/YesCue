# UniLike Web

Local Next.js dashboard for the personal endorsement vault.

## Pages (Phase 1)

| Route | Purpose |
| --- | --- |
| `/likes` | My Likes — search, endorse by URL |
| `/profile` | Interest aggregates (`profile-v1`) |
| `/integrations` | GitHub Star import, export, clear |
| `/mcp` | MCP client credentials and write approvals |

Discover and Value Graph appear in the sidebar as **Soon** until P2 discovery APIs exist. No mock discovery data.

## Stack

Next.js 15 · TypeScript · Tailwind CSS · shadcn/ui primitives · next-themes (light/dark)

## Commands

```powershell
npm install
npm run dev
npm run typecheck
npm run build
npm run test:e2e
```

Requires the local API on `http://127.0.0.1:8765` (pairing code in the API terminal). Browser traffic uses `/v1` Route Handler proxy so session cookies stay on loopback.
