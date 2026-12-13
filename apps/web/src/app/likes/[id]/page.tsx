"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { useLocale } from "@/components/locale-provider";
import { PageHeader } from "@/components/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { ApiError } from "@/lib/api";
import {
  createEndorsement,
  deleteEndorsement,
  getEndorsement,
  revokeEndorsement,
} from "@/lib/client";
import { ENDORSEMENT_DIMENSIONS } from "@/lib/dimensions";
import { resetIdempotency } from "@/lib/idempotency";
import type { Endorsement } from "@/lib/types";

export default function LikeDetailPage() {
  const { t } = useLocale();
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const id = params.id;
  const [item, setItem] = useState<Endorsement | null>(null);
  const [reason, setReason] = useState("");
  const [dimension, setDimension] = useState("worth_studying");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setError(null);
    try {
      const row = await getEndorsement(id);
      setItem(row);
      setReason(row.reason ?? "");
      setDimension(row.dimensions[0] ?? "general");
    } catch (err) {
      setError(err instanceof Error ? err.message : t.loadFailed);
      setItem(null);
    }
  }, [id, t.loadFailed]);

  useEffect(() => {
    const timer = setTimeout(load, 0);
    return () => clearTimeout(timer);
  }, [load]);

  async function onSave(e: React.FormEvent) {
    e.preventDefault();
    if (!item) return;
    setBusy(true);
    setError(null);
    const actionKey = `update:${item.endorsement_id}:${item.version}`;
    try {
      await createEndorsement({
        object_id: item.object.object_id,
        url: item.object.url ?? undefined,
        dimensions: [dimension],
        reason: reason.trim() || null,
        expected_version: item.version,
        actionKey,
      });
      resetIdempotency(actionKey);
      await load();
    } catch (err) {
      if (err instanceof ApiError && err.code === "CONFLICT") {
        setError(t.conflict);
        resetIdempotency(actionKey);
        await load();
      } else {
        setError(err instanceof Error ? err.message : t.loadFailed);
      }
    } finally {
      setBusy(false);
    }
  }

  async function onRevoke() {
    if (!item) return;
    if (!window.confirm(t.revokeEndorseConfirm)) return;
    setBusy(true);
    const actionKey = `revoke:${item.endorsement_id}:${item.version}`;
    try {
      await revokeEndorsement(item.endorsement_id, item.version, actionKey);
      resetIdempotency(actionKey);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : t.loadFailed);
    } finally {
      setBusy(false);
    }
  }

  async function onDelete() {
    if (!item) return;
    if (!window.confirm(t.deleteConfirm)) return;
    setBusy(true);
    try {
      await deleteEndorsement(item.endorsement_id, item.version);
      router.push("/likes");
    } catch (err) {
      setError(err instanceof Error ? err.message : t.loadFailed);
      setBusy(false);
    }
  }

  if (error && !item) {
    return (
      <>
        <p className="text-sm text-destructive" role="alert">
          {error}
        </p>
        <Link href="/likes" className="text-sm underline">
          {t.backToLikes}
        </Link>
      </>
    );
  }

  if (!item) return <p className="text-sm text-muted-foreground">{t.loadingShort}</p>;

  return (
    <>
      <Link href="/likes" className="text-sm text-muted-foreground hover:text-foreground">
        {t.backLikes}
      </Link>
      <PageHeader
        title={item.object.title || item.object.url || "Endorsement"}
        description={`${item.source_type} · v${item.version} · ${item.status}`}
      />
      <div className="flex flex-wrap gap-2">
        <Badge variant="outline">{item.source_type}</Badge>
        <Badge variant="outline">{item.status}</Badge>
        {item.object.url ? (
          <a
            href={item.object.url}
            target="_blank"
            rel="noreferrer"
            className="text-sm underline underline-offset-2"
          >
            {t.openOriginal}
          </a>
        ) : null}
      </div>

      {error ? (
        <p className="text-sm text-destructive" role="alert">
          {error}
        </p>
      ) : null}

      {item.source_type === "human_direct" && item.status === "active" ? (
        <form className="space-y-3 border-t border-border pt-4" onSubmit={onSave}>
          <div className="space-y-1.5">
            <Label htmlFor="detail-dimension">{t.dimension}</Label>
            <select
              id="detail-dimension"
              className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 text-sm"
              value={dimension}
              onChange={(e) => setDimension(e.target.value)}
            >
              {ENDORSEMENT_DIMENSIONS.map((d) => (
                <option key={d} value={d}>
                  {d}
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="detail-reason">{t.reason}</Label>
            <Textarea
              id="detail-reason"
              rows={3}
              value={reason}
              onChange={(e) => setReason(e.target.value)}
            />
          </div>
          <div className="flex flex-wrap gap-2">
            <Button type="submit" disabled={busy}>
              {t.save}
            </Button>
            <Button type="button" variant="ghost" disabled={busy} onClick={() => void onRevoke()}>
              {t.revokeEndorse}
            </Button>
            <Button
              type="button"
              variant="destructive"
              disabled={busy}
              onClick={() => void onDelete()}
            >
              {t.delete}
            </Button>
          </div>
        </form>
      ) : (
        <div className="space-y-3 border-t border-border pt-4">
          <p className="text-sm text-muted-foreground">
            {t.dimensionsLabel}: {item.dimensions.join(", ") || t.none}
          </p>
          <p className="text-sm">{item.reason || t.noReason}</p>
          <div className="flex flex-wrap gap-2">
            {item.status === "active" && item.source_type !== "native_star" ? (
              <Button type="button" variant="ghost" disabled={busy} onClick={() => void onRevoke()}>
                {t.revokeEndorse}
              </Button>
            ) : null}
            <Button
              type="button"
              variant="destructive"
              disabled={busy}
              onClick={() => void onDelete()}
            >
              {t.delete}
            </Button>
          </div>
        </div>
      )}
    </>
  );
}
