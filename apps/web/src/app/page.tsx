"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { BarList } from "@/components/bar-list";
import { useLocale } from "@/components/locale-provider";
import { PageHeader } from "@/components/page-header";
import { StatCard } from "@/components/stat-card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { getDiscover, getGraph, getProfile } from "@/lib/client";
import type { DiscoverItem, GraphResponse, ProfileResponse } from "@/lib/types";

export default function HomePage() {
  const { t } = useLocale();
  const [profile, setProfile] = useState<ProfileResponse | null>(null);
  const [graph, setGraph] = useState<GraphResponse | null>(null);
  const [early, setEarly] = useState<DiscoverItem[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const [p, g, d] = await Promise.all([
          getProfile(),
          getGraph({ object_limit: 40 }),
          getDiscover({ mode: "auto", limit: 6, prefer_indie: true, commercial_research: true }),
        ]);
        if (cancelled) return;
        setProfile(p);
        setGraph(g);
        setEarly(d.items ?? []);
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : t.loadFailed);
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, [t.loadFailed]);

  const sample = profile?.sample_count ?? 0;
  const coverage =
    sample === 0
      ? "—"
      : `${Math.max(0, 100 - Math.round(((profile?.missing_topics ?? 0) / sample) * 100))}%`;

  return (
    <>
      <PageHeader title={t.homeTitle} description={t.homeDesc} />
      <div className="flex flex-wrap gap-2">
        <Button asChild>
          <Link href="/discover">{t.homeCtaDiscover}</Link>
        </Button>
        <Button asChild variant="secondary">
          <Link href="/graph">{t.homeCtaGraph}</Link>
        </Button>
        <Button asChild variant="outline">
          <Link href="/integrations">{t.homeCtaImport}</Link>
        </Button>
      </div>

      {error ? (
        <p className="text-sm text-destructive" role="alert">
          {error}
        </p>
      ) : null}

      <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label={t.dashRepos} value={sample} hint={profile?.algorithm_version} />
        <StatCard
          label={t.dashEndorsements}
          value={profile?.endorsement_count ?? 0}
        />
        <StatCard label={t.dashPeers} value={graph?.peer_count ?? 0} hint={graph?.data_scope} />
        <StatCard label={t.dashCoverage} value={coverage} />
      </section>

      <section className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-border bg-card p-4">
          <h2 className="mb-3 text-sm font-medium">{t.topics}</h2>
          <BarList rows={(profile?.topics ?? []).slice(0, 8)} empty={t.noTopics} />
        </div>
        <div className="space-y-3 rounded-xl border border-border bg-card p-4">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-sm font-medium">{t.homeEarly}</h2>
            <Badge variant="outline">{graph?.algorithm_version ?? "graph-v1"}</Badge>
          </div>
          {early.length ? (
            <ul className="divide-y divide-border" data-testid="home-early">
              {early.map((item) => (
                <li key={item.github_repo_id} className="py-2">
                  <p className="text-sm font-medium">{item.full_name || item.github_repo_id}</p>
                  <p className="text-xs text-muted-foreground">{item.explanation}</p>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-muted-foreground">{t.homeEmptyEarly}</p>
          )}
        </div>
      </section>
    </>
  );
}
