"use client";

import { useCallback, useEffect, useState } from "react";
import { useLocale } from "@/components/locale-provider";
import { PageHeader } from "@/components/page-header";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  createClient,
  decideApproval,
  listApprovals,
  listClients,
  revokeClient,
} from "@/lib/client";
import type { ApprovalItem, ClientItem, CreatedClient } from "@/lib/types";

export default function McpPage() {
  const { t,locale } = useLocale();
  const zh=locale==="zh";
  const [recent,setRecent]=useState<Awaited<ReturnType<typeof listApprovals>>["recent"]>([]);
  const [notice,setNotice]=useState("");
  const [clients, setClients] = useState<ClientItem[]>([]);
  const [approvals, setApprovals] = useState<ApprovalItem[]>([]);
  const [created, setCreated] = useState<CreatedClient | null>(null);
  const [name, setName] = useState("codex");
  const [requestWrite, setRequestWrite] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const refresh = useCallback(async () => {
    setError(null);
    try {
      const [c, a] = await Promise.all([listClients(), listApprovals()]);
      setClients(c.items);
      setApprovals(a.items);
      setRecent(a.recent);
    } catch (err) {
      setError(err instanceof Error ? err.message : t.loadFailed);
    }
  }, [t.loadFailed]);

  useEffect(() => {
    const timer = setTimeout(refresh, 0);
    return () => clearTimeout(timer);
  }, [refresh]);

  async function onCreate(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const row = await createClient({
        name: name.trim(),
        request_write: requestWrite,
        confirmed: true,
      });
      setCreated(row);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : t.loadFailed);
    } finally {
      setBusy(false);
    }
  }

  async function onRevoke(id: string) {
    if (!window.confirm(t.revokeConfirm)) return;
    setBusy(true);
    try {
      await revokeClient(id);
      if (created?.id === id) setCreated(null);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : t.loadFailed);
    } finally {
      setBusy(false);
    }
  }

  async function onDecide(requestId: string, decision: "approve" | "deny") {
    setBusy(true);
    try {
      await decideApproval(requestId, decision);
      setNotice(decision==="approve"?(zh?"已批准。请让同一客户端在到期前用原参数和原键重试，再刷新查看结果。":"Approved. Retry in the same client with identical inputs and key before expiry, then refresh."):(zh?"已拒绝。":"Denied."));
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : t.loadFailed);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <PageHeader title={t.mcpTitle} description={t.mcpDesc} />
      <p className="text-sm text-muted-foreground">{t.mcpGuide}</p>

      <details><summary>{zh?"连接模板与只读自检":"Connection template & read check"}</summary>
        <p className="my-3 text-sm">{zh?"将目录改为实际路径，使用客户端的密钥管理器传入环境变量。读取内容可能发送到你的模型服务。":"Set the local directory and supply the token using your client’s secret store. Retrieved data may reach its model provider."}</p>
        <pre className="overflow-auto bg-muted p-3 text-xs">{JSON.stringify({mcpServers:{yescue:{command:"uv",args:["--directory","<local-YesCue-path>","run","--locked","python","-m","yescue.mcp"]}}},null,2)}</pre>
        <p className="mt-3 text-sm">{zh?"在同一凭据环境下从项目根目录运行":"Run from the repository with the same environment"} <code>uv run --locked python scripts/check_mcp.py</code></p>
      </details>
      <p role="status">{notice}</p>
      {error ? (
        <p className="text-sm text-destructive" role="alert">
          {error}
        </p>
      ) : null}

      <section className="space-y-3 border-t border-border pt-4">
        <h2 className="text-sm font-medium">{t.newClient}</h2>
        <form className="space-y-3" onSubmit={onCreate}>
          <div className="space-y-1.5">
            <Label htmlFor="client-name">{t.name}</Label>
            <Input
              id="client-name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
              data-testid="client-name"
            />
          </div>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={requestWrite}
              onChange={(e) => setRequestWrite(e.target.checked)}
            />
            {t.requestWrite}
          </label>
          <Button type="submit" disabled={busy} data-testid="client-create">
            {t.createClient}
          </Button>
        </form>
        {created?.secret ? (
          <div className="space-y-1">
            <p className="text-sm text-muted-foreground">{t.secretOnce}</p>
            <p
              className="break-all rounded-md border border-dashed border-border bg-muted/40 p-3 font-mono text-xs"
              data-testid="client-secret"
            >
              {created.secret}
            </p>
          </div>
        ) : null}
      </section>

      <section className="space-y-3 border-t border-border pt-4">
        <h2 className="text-sm font-medium">{t.activeClients}</h2>
        <ul className="divide-y divide-border" data-testid="client-list">
          {clients.map((c) => (
            <li key={c.id} className="flex flex-wrap items-center justify-between gap-2 py-3">
              <div>
                <p className="text-sm">
                  {c.name} · {c.id.slice(0, 8)}… · {c.scopes.join(", ")}
                </p>
                <p className="text-xs text-muted-foreground">
                  {t.expires} {c.expires_at}
                </p>
              </div>
              <Button
                type="button"
                variant="destructive"
                size="sm"
                disabled={busy}
                onClick={() => void onRevoke(c.id)}
              >
                {t.revoke}
              </Button>
            </li>
          ))}
        </ul>
        {clients.length === 0 ? (
          <p className="text-sm text-muted-foreground">{t.noClients}</p>
        ) : null}
      </section>

      <section className="space-y-3 border-t border-border pt-4">
        <div className="flex items-center justify-between gap-2">
          <h2 className="text-sm font-medium">{t.pendingApprovals}</h2>
          <Button type="button" variant="ghost" size="sm" onClick={() => void refresh()} disabled={busy}>
            {t.refresh}
          </Button>
        </div>
        <ul className="divide-y divide-border" data-testid="approval-list">
          {approvals.map((a) => (
            <li key={a.request_id} className="space-y-2 py-3">
              <h3 className="font-semibold">{a.client_name} · {a.client_id.slice(0,8)} · {a.operation}</h3>
              <p>{a.target_url || a.target} · {zh?"受指令 Agent":"User-directed agent"}</p>
              <p>{zh?"当前":"Before"} v{a.before?.version??0} · {a.before?.dimensions?.join(", ")} {a.before?.reason||"—"}</p>
              <p>{zh?"请求":"Request"} v{a.after.expected_version} → {a.operation==="revoke"?t.revoke:a.after.dimensions?.join(", ")} {a.after.reason}</p>
              <p className="text-sm">{t.expires} {new Date(a.expires_at).toLocaleString()} · #{a.request_id.slice(-8)}</p>
              <div className="flex flex-wrap gap-2">
                <Button
                  type="button"
                  disabled={busy}
                  onClick={() => void onDecide(a.request_id, "approve")}
                  data-testid="approval-approve"
                >
                  {t.approve}
                </Button>
                <Button
                  type="button"
                  variant="destructive"
                  disabled={busy}
                  onClick={() => void onDecide(a.request_id, "deny")}
                >
                  {t.reject}
                </Button>
              </div>
            </li>
          ))}
        </ul>
        {approvals.length === 0 ? (
          <p className="text-sm text-muted-foreground">{t.noApprovals}</p>
        ) : null}
      </section>
    <details><summary>{zh?"最近的请求":"Recent requests"}</summary>{recent.map(r=><p key={r.request_id} className="py-2 text-sm">{r.client_id.slice(0,8)} · {r.operation} #{r.request_id.slice(-8)} · {r.state}</p>)}</details>
    </>
  );
}
