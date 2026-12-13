"use client";

import Link from "next/link";
import { useCallback, useRef, useEffect, useState } from "react";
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
  const { t, locale } = useLocale();
  const zh=locale==="zh";
  const [recent,setRecent]=useState("");
  const sequence=useRef(0);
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
      const seq=++sequence.current;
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
        if(seq!==sequence.current) return;
        setItems((prev) => (append ? [...prev, ...data.items] : data.items));
        setNextCursor(data.next_cursor);
      } catch (err) {
        if(seq===sequence.current) setError(err instanceof Error ? err.message : t.loadFailed);
      } finally {
        if(seq===sequence.current) setLoading(false);
      }
    },
    [sourceType, q, status, t.loadFailed],
  );

  useEffect(() => {
    const timer=setTimeout(()=>void load(null,false),150);
    return ()=>clearTimeout(timer);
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
      setRecent("");
      const result=await createEndorsement({
        url: url.trim(),
        dimensions: [dimension],
        reason: reason.trim() || null,
        expected_version: 0,
        actionKey,
      });
      resetIdempotency(actionKey);
      setRecent(result.endorsement_id);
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
      <div className="flex gap-5 text-sm">
        <Link href="/integrations" className="underline">{zh?"导入 GitHub Stars":"Import GitHub Stars"}</Link>
        <Link href="/discover" className="underline">{zh?"发现新项目 →":"Discover projects →"}</Link>
      </div>
      <form className="space-y-2 rounded-lg border bg-card p-4" onSubmit={onCreate}>
        <Label htmlFor="endorse-url">{zh?"哪条链接值得你研究？":"What’s worth studying?"}</Label>
        <div className="flex flex-wrap gap-2">
          <Input type="url" className="min-w-40 flex-1" required id="endorse-url" data-testid="endorse-url"
            placeholder="https://…" value={url} onChange={e=>setUrl(e.target.value)}/>
          <Button type="submit" disabled={submitting} data-testid="endorse-submit">{submitting?t.saving:t.endorse}</Button>
        </div>
        <details className="space-y-2 text-muted-foreground"><summary data-testid="more-options">
          {dimension.replaceAll("_"," ")} · {zh?"调整维度或写下理由":"Change dimension or add a note"}
        </summary>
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
        </details>
        {submitError && <p role="alert" className="text-destructive">{submitError}</p>}
        {recent && <p role="status"><Link className="underline" href={"/likes/"+recent}>{zh?"已认可，查看或撤回":"Endorsed. Review or revoke"}</Link></p>}
      </form>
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
          {q?t.noMatch:zh?"粘贴链接即可开始，也可以先导入 Stars。":"Paste a link above or import your first Stars."}
        </p>
      ) : null}

      <ul className="divide-y divide-border border-t border-border" data-testid="likes-list">
        {items.map((item) => (
          <li key={item.endorsement_id} className="flex flex-col gap-1.5 py-3">
            <div className="flex flex-wrap items-center gap-2">
              <Link
                className="min-w-0 font-medium text-foreground hover:underline"
                href={`/likes/${item.endorsement_id}`}
              >
                {item.object.title || item.object.url || item.endorsement_id}
              </Link>
              <Badge variant="outline">{item.source_type==="native_star"?"GitHub Star":item.source_type==="human_direct"?(zh?"本人认可":"You"):"Agent"}</Badge>
              {item.dimensions[0] ? <Badge variant="outline">{item.dimensions[0].replaceAll("_"," ")}</Badge> : null}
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
