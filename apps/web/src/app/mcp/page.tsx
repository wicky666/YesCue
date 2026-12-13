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
  const { t } = useLocale();
  const [clients, setClients] = useState<ClientItem[]>([]);
  const [approvals, setApprovals] = useState<ApprovalItem[]>([]);
  const [created, setCreated] = useState<CreatedClient | null>(null);
  const [name, setName] = useState("codex");
  const [requestWrite, setRequestWrite] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const refresh = useCallback(async () => {
    setError(null);
    try {
      const [c, a] = await Promise.all([listClients(), listApprovals()]);
      setClients(c.items);
      setApprovals(a.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : t.loadFailed);
    }
  }, [t.loadFailed]);

  useEffect(() => {
    void refresh();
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
                  {c.id.slice(0, 8)}… · {c.scopes.join(", ")}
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
              <p className="text-sm">
                <span className="font-medium">{a.operation}</span> · {a.request_id}
              </p>
              <pre className="overflow-x-auto rounded-md border border-border bg-muted/40 p-2 font-mono text-xs">
                {JSON.stringify(a.after, null, 2)}
              </pre>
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
    </>
  );
}
