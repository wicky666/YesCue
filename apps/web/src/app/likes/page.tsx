"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { useLocale } from "@/components/locale-provider";
import { PageHeader } from "@/components/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { ApiError } from "@/lib/api";
import { createEndorsement, searchEndorsements } from "@/lib/client";
import { ENDORSEMENT_DIMENSIONS } from "@/lib/dimensions";
import { resetIdempotency } from "@/lib/idempotency";
import type { Endorsement } from "@/lib/types";

export default function LikesPage() {
  const { t } = useLocale();
  const [items, setItems] = useState<Endorsement[]>([]);
  const [nextCursor, setNextCursor] = useState<string | null>(null);
  const [sourceType, setSourceType] = useState("");
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("active");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const [url, setUrl] = useState("");
  const [reason, setReason] = useState("");
  const [dimension, setDimension] = useState("worth_studying");
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const load = useCallback(
    async (pageCursor: string | null = null, append = false) => {
      setLoading(true);
      setError(null);
      try {
        const data = await searchEndorsements({
          source_type: sourceType || undefined,
          q: q || undefined,
          status: status || undefined,
          cursor: pageCursor,
          limit: 20,
        });
        setItems((prev) => (append ? [...prev, ...data.items] : data.items));
        setNextCursor(data.next_cursor);
      } catch (err) {
        setError(err instanceof Error ? err.message : t.loadFailed);
      } finally {
        setLoading(false);
      }
    },
    [sourceType, q, status, t.loadFailed],
  );

  useEffect(() => {
    void load(null, false);
  }, [load]);

  async function onFilterSubmit(e: React.FormEvent) {
    e.preventDefault();
    await load(null, false);
  }

  async function onCreate(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setSubmitError(null);
    const actionKey = `endorse:${url.trim()}`;
    try {
      await createEndorsement({
        url: url.trim(),
        dimensions: [dimension],
        reason: reason.trim() || null,
        expected_version: 0,
        actionKey,
      });
      resetIdempotency(actionKey);
      setUrl("");
      setReason("");
      await load(null, false);
    } catch (err) {
      if (err instanceof ApiError && err.code === "CONFLICT") {
        setSubmitError(t.conflict);
        resetIdempotency(actionKey);
      } else {
        setSubmitError(err instanceof Error ? err.message : t.createFailed);
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <>
      <PageHeader title={t.likesTitle} description={t.likesDesc} />
      <p className="text-sm text-muted-foreground" data-testid="likes-guide">
        {t.likesGuide}
      </p>

      <form className="flex flex-wrap items-end gap-3" onSubmit={onFilterSubmit}>
        <div className="space-y-1.5">
          <Label htmlFor="filter-source">{t.source}</Label>
          <select
            id="filter-source"
            className="flex h-9 rounded-md border border-input bg-transparent px-3 text-sm"
            value={sourceType}
            onChange={(e) => setSourceType(e.target.value)}
            data-testid="filter-source"
          >
            <option value="">{t.all}</option>
            <option value="native_star">native_star</option>
            <option value="human_direct">human_direct</option>
            <option value="user_directed_agent">user_directed_agent</option>
          </select>
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="filter-status">{t.status}</Label>
          <select
            id="filter-status"
            className="flex h-9 rounded-md border border-input bg-transparent px-3 text-sm"
            value={status}
            onChange={(e) => setStatus(e.target.value)}
          >
            <option value="active">active</option>
            <option value="revoked">revoked</option>
            <option value="">{t.any}</option>
          </select>
        </div>
        <div className="min-w-[12rem] flex-1 space-y-1.5">
          <Label htmlFor="filter-q">{t.search}</Label>
          <Input
            id="filter-q"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder={t.searchPlaceholder}
            data-testid="filter-q"
          />
        </div>
        <Button type="submit" variant="secondary">
          {t.apply}
        </Button>
      </form>

      <section className="space-y-3 border-t border-border pt-4" aria-labelledby="add-like">
        <h2 id="add-like" className="text-sm font-medium">
          {t.addByUrl}
        </h2>
        <form className="space-y-3" onSubmit={onCreate}>
          <div className="space-y-1.5">
            <Label htmlFor="endorse-url">{t.url}</Label>
            <Input
              id="endorse-url"
              type="url"
              required
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              placeholder="https://example.org/item"
              data-testid="endorse-url"
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="endorse-dimension">{t.dimension}</Label>
            <select
              id="endorse-dimension"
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
            <Label htmlFor="endorse-reason">{t.reason}</Label>
            <Textarea
              id="endorse-reason"
              rows={2}
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              maxLength={1000}
              data-testid="endorse-reason"
            />
          </div>
          {submitError ? (
            <p className="text-sm text-destructive" role="alert">
              {submitError}
            </p>
          ) : null}
          <Button type="submit" disabled={submitting} data-testid="endorse-submit">
            {submitting ? t.saving : t.endorse}
          </Button>
        </form>
      </section>

      {error ? (
        <p className="text-sm text-destructive" role="alert">
          {error}
        </p>
      ) : null}
      {loading && items.length === 0 ? (
        <p className="text-sm text-muted-foreground">{t.loadingShort}</p>
      ) : null}
      {!loading && items.length === 0 ? (
        <p className="text-sm text-muted-foreground" data-testid="likes-empty">
          {t.noMatch}
        </p>
      ) : null}

      <ul className="divide-y divide-border border-t border-border" data-testid="likes-list">
        {items.map((item) => (
          <li key={item.endorsement_id} className="flex flex-col gap-1.5 py-3">
            <div className="flex flex-wrap items-center gap-2">
              <Link
                className="font-medium text-foreground hover:underline"
                href={`/likes/${item.endorsement_id}`}
              >
                {item.object.title || item.object.url || item.endorsement_id}
              </Link>
              <Badge variant="outline">{item.source_type}</Badge>
              {item.dimensions[0] ? <Badge variant="outline">{item.dimensions[0]}</Badge> : null}
            </div>
            <p className="text-xs text-muted-foreground">
              {item.status}
              {item.reason ? ` · ${item.reason}` : ""}
            </p>
          </li>
        ))}
      </ul>

      {nextCursor ? (
        <Button
          type="button"
          variant="ghost"
          onClick={() => void load(nextCursor, true)}
          disabled={loading}
        >
          {t.loadMore}
        </Button>
      ) : null}
    </>
  );
}
