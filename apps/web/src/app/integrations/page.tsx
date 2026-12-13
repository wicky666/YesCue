"use client";

import { useState } from "react";
import { useLocale } from "@/components/locale-provider";
import { PageHeader } from "@/components/page-header";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { ApiError } from "@/lib/api";
import {
  cancelGithubImport,
  clearMe,
  exportMe,
  getGithubImport,
  githubAccount,
  startGithubImport,
} from "@/lib/client";
import { resetIdempotency } from "@/lib/idempotency";
import type { GitHubAccount, ImportRun } from "@/lib/types";

export default function IntegrationsPage() {
  const { t } = useLocale();
  const [account, setAccount] = useState<GitHubAccount | null>(null);
  const [run, setRun] = useState<(ImportRun & Record<string, unknown>) | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [exportJson, setExportJson] = useState<string | null>(null);
  const [confirmCode, setConfirmCode] = useState("");
  const [busy, setBusy] = useState(false);

  async function onPreview() {
    setBusy(true);
    setError(null);
    try {
      setAccount(await githubAccount());
    } catch (err) {
      setAccount(null);
      setError(
        err instanceof ApiError
          ? `${err.code}: ${err.message}`
          : err instanceof Error
            ? err.message
            : t.loadFailed,
      );
    } finally {
      setBusy(false);
    }
  }

  async function onImport() {
    if (!account) return;
    setBusy(true);
    setError(null);
    const actionKey = `import:${account.provider_subject}`;
    try {
      const started = await startGithubImport(account.provider_subject, actionKey);
      setRun(started);
      const latest = await getGithubImport(started.run_id);
      setRun(latest);
    } catch (err) {
      if (err instanceof ApiError && err.code === "CONFLICT") {
        resetIdempotency(actionKey);
      }
      setError(err instanceof Error ? err.message : t.loadFailed);
    } finally {
      setBusy(false);
    }
  }

  async function onCancel() {
    if (!run?.run_id) return;
    setBusy(true);
    try {
      const cancelled = await cancelGithubImport(run.run_id);
      setRun(cancelled);
    } catch (err) {
      setError(err instanceof Error ? err.message : t.loadFailed);
    } finally {
      setBusy(false);
    }
  }

  async function onExport() {
    setBusy(true);
    setError(null);
    try {
      const payload = await exportMe();
      setExportJson(JSON.stringify(payload, null, 2));
    } catch (err) {
      setError(err instanceof Error ? err.message : t.loadFailed);
    } finally {
      setBusy(false);
    }
  }

  async function onClear(e: React.FormEvent) {
    e.preventDefault();
    if (!window.confirm(t.clearConfirm)) return;
    setBusy(true);
    try {
      await clearMe(confirmCode.trim());
      window.location.href = "/";
    } catch (err) {
      setError(err instanceof Error ? err.message : t.loadFailed);
      setBusy(false);
    }
  }

  return (
    <>
      <PageHeader title={t.integrationsTitle} description={t.integrationsDesc} />
      <p className="text-sm text-muted-foreground">{t.integrationsGuide}</p>

      {error ? (
        <p className="text-sm text-destructive" role="alert">
          {error}
        </p>
      ) : null}

      <section className="space-y-3 border-t border-border pt-4">
        <h2 className="text-sm font-medium">{t.github}</h2>
        <div className="flex flex-wrap gap-2">
          <Button
            type="button"
            disabled={busy}
            onClick={() => void onPreview()}
            data-testid="gh-preview"
          >
            {t.previewAccount}
          </Button>
          <Button
            type="button"
            variant="secondary"
            disabled={busy || !account}
            onClick={() => void onImport()}
            data-testid="gh-import"
          >
            {t.importStars}
          </Button>
          <Button
            type="button"
            variant="ghost"
            disabled={busy || !run}
            onClick={() => void onCancel()}
          >
            {t.cancelRun}
          </Button>
        </div>
        {account ? (
          <p className="text-sm text-muted-foreground" data-testid="gh-account">
            {account.login} · subject {account.provider_subject} · scopes {account.scope.join(", ")}
          </p>
        ) : (
          <p className="text-sm text-muted-foreground">{t.noAccount}</p>
        )}
        {run ? (
          <pre
            className="overflow-x-auto rounded-md border border-border bg-muted/40 p-3 font-mono text-xs"
            data-testid="gh-run"
          >
            {JSON.stringify(run, null, 2)}
          </pre>
        ) : null}
      </section>

      <section className="space-y-3 border-t border-border pt-4">
        <h2 className="text-sm font-medium">{t.export}</h2>
        <Button
          type="button"
          variant="secondary"
          disabled={busy}
          onClick={() => void onExport()}
          data-testid="export-me"
        >
          {t.downloadExport}
        </Button>
        {exportJson ? (
          <Textarea readOnly rows={12} value={exportJson} data-testid="export-json" />
        ) : null}
      </section>

      <section className="space-y-3 border-t border-border pt-4">
        <h2 className="text-sm font-medium">{t.clearData}</h2>
        <p className="text-sm text-muted-foreground">{t.clearHint}</p>
        <form className="space-y-3" onSubmit={onClear}>
          <div className="space-y-1.5">
            <Label htmlFor="confirm-code">{t.confirmCode}</Label>
            <Input
              id="confirm-code"
              value={confirmCode}
              onChange={(e) => setConfirmCode(e.target.value)}
              autoComplete="off"
            />
          </div>
          <Button type="submit" variant="destructive" disabled={busy || !confirmCode.trim()}>
            {t.clearVault}
          </Button>
        </form>
      </section>
    </>
  );
}
