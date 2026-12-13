"use client";

import { useCallback, useEffect, useState } from "react";
import { useLocale } from "@/components/locale-provider";
import { PageHeader } from "@/components/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { ApiError } from "@/lib/api";
import {
  createEndorsement,
  getDiscover,
  listDiscoveryPeers,
  revokeDiscoveryPeer,
  upsertDiscoveryPeer,
} from "@/lib/client";
import { resetIdempotency } from "@/lib/idempotency";
import type { DiscoverItem, DiscoverResponse, DiscoveryPeer } from "@/lib/types";

type Mode = "auto" | "personal" | "collaborative";

const SAMPLE_OBJECTS = `[
  {"github_repo_id":"1","full_name":"example/fastmcp"},
  {"github_repo_id":"2","full_name":"example/karakeep"},
  {"github_repo_id":"5","full_name":"example/project-e","html_url":"https://github.com/example/project-e"}
]`;

export default function DiscoverPage() {
  const { t } = useLocale();
  const [data, setData] = useState<DiscoverResponse | null>(null);
  const [peers, setPeers] = useState<DiscoveryPeer[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [mode, setMode] = useState<Mode>("auto");
  const [days, setDays] = useState(30);
  const [maxStars, setMaxStars] = useState(500);
  const [preferIndie, setPreferIndie] = useState(true);
  const [commercial, setCommercial] = useState(true);
  const [peerKey, setPeerKey] = useState("user-b");
  const [peerLabel, setPeerLabel] = useState("User B");
  const [peerConsent, setPeerConsent] = useState("Authorized pilot corpus");
  const [peerObjects, setPeerObjects] = useState(SAMPLE_OBJECTS);

  const refreshPeers = useCallback(async () => {
    const listed = await listDiscoveryPeers();
    setPeers(listed.items);
  }, []);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      await refreshPeers();
      setData(
        await getDiscover({
          mode,
          limit: 12,
          created_within_days: days,
          max_stars: maxStars,
          prefer_indie: preferIndie,
          commercial_research: commercial,
        }),
      );
    } catch (err) {
      setData(null);
      setError(err instanceof Error ? err.message : t.loadFailed);
    } finally {
      setLoading(false);
    }
  }, [mode, days, maxStars, preferIndie, commercial, refreshPeers, t.loadFailed]);

  useEffect(() => {
    void load();
  }, [load]);

  async function onEndorse(item: DiscoverItem) {
    if (!item.url) return;
    setBusyId(item.github_repo_id);
    setError(null);
    const actionKey = `discover-endorse:${item.github_repo_id}`;
    const dimensions =
      item.suggested_dimensions && item.suggested_dimensions.length > 0
        ? item.suggested_dimensions
        : ["worth_studying"];
    try {
      await createEndorsement({
        url: item.url,
        dimensions,
        reason: item.explanation,
        expected_version: 0,
        actionKey,
      });
      resetIdempotency(actionKey);
      await load();
    } catch (err) {
      if (err instanceof ApiError && err.code === "CONFLICT") {
        setError(t.conflict);
        resetIdempotency(actionKey);
      } else {
        setError(err instanceof Error ? err.message : t.createFailed);
      }
    } finally {
      setBusyId(null);
    }
  }

  async function onAddPeer(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const objects = JSON.parse(peerObjects) as {
        github_repo_id: string;
        full_name?: string;
        html_url?: string;
      }[];
      await upsertDiscoveryPeer({
        peer_key: peerKey.trim(),
        display_label: peerLabel.trim(),
        consent_note: peerConsent.trim(),
        consent_confirmed: true,
        objects,
      });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : t.loadFailed);
    }
  }

  return (
    <>
      <PageHeader title={t.discoverTitle} description={t.discoverDesc} />
      <p className="text-sm text-muted-foreground">{t.discoverGuide}</p>

      <form
        className="flex flex-wrap items-end gap-3"
        onSubmit={(e) => {
          e.preventDefault();
          void load();
        }}
      >
        <div className="space-y-1.5">
          <Label htmlFor="discover-mode">{t.discoverMode}</Label>
          <select
            id="discover-mode"
            data-testid="discover-mode"
            className="flex h-9 rounded-md border border-input bg-transparent px-3 text-sm"
            value={mode}
            onChange={(e) => setMode(e.target.value as Mode)}
          >
            <option value="auto">{t.discoverModeAuto}</option>
            <option value="collaborative">{t.discoverModeCollab}</option>
            <option value="personal">{t.discoverModePersonal}</option>
          </select>
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="discover-days">{t.discoverDays}</Label>
          <Input
            id="discover-days"
            type="number"
            min={1}
            max={365}
            value={days}
            onChange={(e) => setDays(Number(e.target.value) || 30)}
            className="w-24"
          />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="discover-stars">{t.discoverMaxStars}</Label>
          <Input
            id="discover-stars"
            type="number"
            min={1}
            max={100000}
            value={maxStars}
            onChange={(e) => setMaxStars(Number(e.target.value) || 500)}
            className="w-28"
          />
        </div>
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={preferIndie}
            onChange={(e) => setPreferIndie(e.target.checked)}
          />
          {t.discoverIndie}
        </label>
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={commercial}
            onChange={(e) => setCommercial(e.target.checked)}
          />
          {t.discoverCommercial}
        </label>
        <Button type="submit" variant="secondary" disabled={loading} data-testid="discover-refresh">
          {t.discoverRefresh}
        </Button>
      </form>

      <section className="space-y-3 border-t border-border pt-4" data-testid="discover-peers">
        <h2 className="text-sm font-medium">{t.discoverPeers}</h2>
        <ul className="space-y-1 text-sm text-muted-foreground" data-testid="discover-peer-list">
          {peers.map((peer) => (
            <li key={peer.peer_id} className="flex flex-wrap items-center justify-between gap-2">
              <span>
                {peer.display_label} ({peer.peer_key}) · {peer.object_count}
              </span>
              <Button
                type="button"
                size="sm"
                variant="destructive"
                onClick={() => void revokeDiscoveryPeer(peer.peer_id).then(() => load())}
              >
                {t.revoke}
              </Button>
            </li>
          ))}
          {peers.length === 0 ? <li>{t.discoverEmpty}</li> : null}
        </ul>
        <form className="space-y-3" onSubmit={(e) => void onAddPeer(e)} data-testid="discover-peer-form">
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="peer-key">{t.discoverPeerKey}</Label>
              <Input
                id="peer-key"
                data-testid="peer-key"
                value={peerKey}
                onChange={(e) => setPeerKey(e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="peer-label">{t.discoverPeerLabel}</Label>
              <Input
                id="peer-label"
                data-testid="peer-label"
                value={peerLabel}
                onChange={(e) => setPeerLabel(e.target.value)}
              />
            </div>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="peer-consent">{t.discoverPeerConsent}</Label>
            <Input
              id="peer-consent"
              data-testid="peer-consent"
              value={peerConsent}
              onChange={(e) => setPeerConsent(e.target.value)}
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="peer-objects">{t.discoverPeerObjects}</Label>
            <Textarea
              id="peer-objects"
              data-testid="peer-objects"
              rows={5}
              value={peerObjects}
              onChange={(e) => setPeerObjects(e.target.value)}
              className="font-mono text-xs"
            />
          </div>
          <Button type="submit" data-testid="peer-add">
            {t.discoverPeerAdd}
          </Button>
        </form>
      </section>

      {data ? (
        <p className="text-xs text-muted-foreground" data-testid="discover-meta">
          {data.mode || "?"} · {data.algorithm_version} · {data.data_scope} · known{" "}
          {data.known_count}
          {typeof data.peer_count === "number" ? ` · peers ${data.peer_count}` : ""}
        </p>
      ) : null}

      {data?.similar_peers && data.similar_peers.length > 0 ? (
        <section className="space-y-2">
          <h2 className="text-sm font-medium">{t.discoverSimilar}</h2>
          <ul className="divide-y divide-border text-sm">
            {data.similar_peers.map((peer) => (
              <li key={peer.peer_key} className="flex justify-between py-2 text-muted-foreground">
                <span className="text-foreground">
                  {peer.label} ({peer.peer_key})
                </span>
                <span>
                  Jaccard {peer.jaccard} · Cosine {peer.cosine} · overlap {peer.overlap}
                </span>
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      {error ? (
        <p className="text-sm text-destructive" role="alert">
          {error}
        </p>
      ) : null}
      {loading ? <p className="text-sm text-muted-foreground">{t.loadingShort}</p> : null}

      {!loading && data && data.status !== "ok" ? (
        <p className="text-sm text-muted-foreground" data-testid="discover-status">
          {data.message || data.status}
        </p>
      ) : null}

      <ul className="divide-y divide-border border-t border-border" data-testid="discover-list">
        {(data?.items ?? []).map((item) => (
          <li key={item.github_repo_id} className="space-y-2 py-4">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <a
                href={item.url ?? undefined}
                target="_blank"
                rel="noreferrer"
                className="font-medium hover:underline"
              >
                {item.full_name || item.github_repo_id}
              </a>
              <span className="text-sm tabular-nums text-muted-foreground">
                {t.discoverScore} {(item.score * 100).toFixed(0)}
                {typeof item.support_count === "number" ? ` · n=${item.support_count}` : ""}
              </span>
            </div>
            {item.description ? (
              <p className="text-sm text-muted-foreground">{item.description}</p>
            ) : null}
            <p className="text-xs text-muted-foreground">{item.explanation}</p>
            <div className="flex flex-wrap gap-1.5">
              {(item.supporter_peer_keys ?? []).map((key) => (
                <Badge key={key} variant="outline">
                  {key}
                </Badge>
              ))}
              {(item.matched_topics ?? []).map((topic) => (
                <Badge key={topic} variant="outline">
                  {topic}
                </Badge>
              ))}
            </div>
            <div className="flex flex-wrap gap-2">
              <Button
                type="button"
                size="sm"
                disabled={busyId === item.github_repo_id || !item.url}
                onClick={() => void onEndorse(item)}
              >
                {t.discoverEndorse}
              </Button>
              {item.url ? (
                <Button type="button" size="sm" variant="ghost" asChild>
                  <a href={item.url} target="_blank" rel="noreferrer">
                    {t.discoverOpen}
                  </a>
                </Button>
              ) : null}
            </div>
          </li>
        ))}
      </ul>
    </>
  );
}
