"use client";

import { useCallback, useEffect, useState } from "react";
import { BipartiteGraph } from "@/components/bipartite-graph";
import { useLocale } from "@/components/locale-provider";
import { PageHeader } from "@/components/page-header";
import { StatCard } from "@/components/stat-card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { getGraph } from "@/lib/client";
import type { GraphResponse } from "@/lib/types";

export default function GraphPage() {
  const { t } = useLocale();
  const [data, setData] = useState<GraphResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setData(await getGraph({ object_limit: 50 }));
    } catch (err) {
      setError(err instanceof Error ? err.message : t.loadFailed);
    } finally {
      setLoading(false);
    }
  }, [t.loadFailed]);

  useEffect(() => {
    const timer = setTimeout(load, 0);
    return () => clearTimeout(timer);
  }, [load]);

  return (
    <>
      <PageHeader title={t.graphTitle} description={t.graphDesc} />
      <div className="flex flex-wrap items-center gap-3 text-xs text-muted-foreground">
        <span className="flex items-center gap-1.5">
          <span className="inline-block h-2.5 w-2.5 rounded-full bg-primary" /> {t.graphLegendYou}
        </span>
        <span className="flex items-center gap-1.5">
          <span className="inline-block h-2.5 w-2.5 rounded-full bg-muted-foreground/40" />{" "}
          {t.graphLegendPeer}
        </span>
        <span className="flex items-center gap-1.5">
          <span className="inline-block h-2.5 w-4 rounded-sm border border-border bg-muted" />{" "}
          {t.graphLegendSeen}
        </span>
        <span className="flex items-center gap-1.5">
          <span className="inline-block h-2.5 w-4 rounded-sm border border-emerald-700 bg-emerald-600/20" />{" "}
          {t.graphLegendEarly}
        </span>
        <Button type="button" size="sm" variant="secondary" onClick={() => void load()}>
          {t.refresh}
        </Button>
      </div>

      {loading ? <p className="text-sm text-muted-foreground">{t.loadingShort}</p> : null}
      {error ? (
        <p className="text-sm text-destructive" role="alert">
          {error}
        </p>
      ) : null}

      {data ? (
        <div className="space-y-6">
          <p className="text-xs text-muted-foreground">
            {data.algorithm_version} · {data.data_scope} · {data.status}
          </p>
          <section className="grid gap-3 sm:grid-cols-3">
            <StatCard label={t.dashRepos} value={data.known_count} />
            <StatCard label={t.dashPeers} value={data.peer_count} />
            <StatCard label={t.homeEarly} value={data.early_items.length} />
          </section>
          {data.message ? <p className="text-sm text-muted-foreground">{data.message}</p> : null}
          {data.nodes.length > 1 ? (
            <BipartiteGraph nodes={data.nodes} edges={data.edges} youLabel={t.you} />
          ) : (
            <p className="text-sm text-muted-foreground">{t.graphEmpty}</p>
          )}

          {data.similar_peers.length ? (
            <section>
              <h2 className="mb-2 text-sm font-medium">{t.graphSimilar}</h2>
              <ul className="divide-y divide-border rounded-xl border border-border">
                {data.similar_peers.map((peer) => (
                  <li key={peer.peer_key} className="flex justify-between gap-3 px-3 py-2 text-sm">
                    <span>
                      {peer.label} ({peer.peer_key})
                    </span>
                    <span className="text-muted-foreground">
                      Jaccard {peer.jaccard} · Cosine {peer.cosine} · overlap {peer.overlap}
                    </span>
                  </li>
                ))}
              </ul>
            </section>
          ) : null}

          {data.early_items.length ? (
            <section>
              <h2 className="mb-2 text-sm font-medium">{t.homeEarly}</h2>
              <ul className="divide-y divide-border rounded-xl border border-border" data-testid="graph-early">
                {data.early_items.map((item) => (
                  <li key={item.github_repo_id} className="space-y-1 px-3 py-3">
                    <div className="flex flex-wrap items-baseline justify-between gap-2">
                      <a
                        className="font-medium hover:underline"
                        href={item.url ?? undefined}
                        target="_blank"
                        rel="noreferrer"
                      >
                        {item.full_name || item.github_repo_id}
                      </a>
                      <span className="text-xs tabular-nums text-muted-foreground">
                        {t.discoverScore} {(item.score * 100).toFixed(0)}
                      </span>
                    </div>
                    <p className="text-xs text-muted-foreground">{item.explanation}</p>
                    <div className="flex flex-wrap gap-1">
                      {item.supporter_peer_keys.map((key) => (
                        <Badge key={key} variant="outline">
                          {key}
                        </Badge>
                      ))}
                    </div>
                  </li>
                ))}
              </ul>
            </section>
          ) : null}
        </div>
      ) : null}
    </>
  );
}
