"use client";

import { useCallback, useEffect, useState } from "react";
import { BarList } from "@/components/bar-list";
import { useLocale } from "@/components/locale-provider";
import { PageHeader } from "@/components/page-header";
import { StatCard } from "@/components/stat-card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { getProfile } from "@/lib/client";
import type { ProfileResponse } from "@/lib/types";

export default function ProfilePage() {
  const { t } = useLocale();
  const [profile, setProfile] = useState<ProfileResponse | null>(null);
  const [sourceType, setSourceType] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getProfile({
        source_type: sourceType || undefined,
      });
      setProfile(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : t.loadFailed);
    } finally {
      setLoading(false);
    }
  }, [sourceType, t.loadFailed]);

  useEffect(() => {
    const timer = setTimeout(load, 0);
    return () => clearTimeout(timer);
  }, [load]);

  const sample = profile?.sample_count ?? 0;
  const topicCoverage =
    sample === 0 ? 0 : Math.max(0, 100 - Math.round(((profile?.missing_topics ?? 0) / sample) * 100));
  const langCoverage =
    sample === 0
      ? 0
      : Math.max(0, 100 - Math.round(((profile?.missing_language ?? 0) / sample) * 100));

  return (
    <>
      <PageHeader title={t.profileTitle} description={t.profileDesc} />

      <form
        className="flex flex-wrap items-end gap-3"
        onSubmit={(e) => {
          e.preventDefault();
          void load();
        }}
      >
        <div className="space-y-1.5">
          <Label htmlFor="profile-source">{t.source}</Label>
          <select
            id="profile-source"
            className="flex h-9 rounded-md border border-input bg-transparent px-3 text-sm"
            value={sourceType}
            onChange={(e) => setSourceType(e.target.value)}
            data-testid="profile-source"
          >
            <option value="">{t.all}</option>
            <option value="native_star">native_star</option>
            <option value="human_direct">human_direct</option>
            <option value="user_directed_agent">user_directed_agent</option>
          </select>
        </div>
        <Button type="submit" variant="secondary">
          {t.refresh}
        </Button>
      </form>

      {loading ? <p className="text-sm text-muted-foreground">{t.loadingShort}</p> : null}
      {error ? (
        <p className="text-sm text-destructive" role="alert">
          {error}
        </p>
      ) : null}

      {profile ? (
        <div className="space-y-6" data-testid="profile-view">
          <p className="text-xs text-muted-foreground">
            {profile.algorithm_version} · samples {profile.sample_count} · as of {profile.as_of}
          </p>

          <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard label={t.dashRepos} value={profile.sample_count} />
            <StatCard label={t.dashEndorsements} value={profile.endorsement_count ?? 0} />
            <StatCard label={t.dashTopics} value={profile.topics?.length ?? 0} />
            <StatCard label={t.dashCoverage} value={`${topicCoverage}%`} hint={t.topics} />
          </section>

          <section className="grid gap-6 lg:grid-cols-2">
            <div className="rounded-xl border border-border bg-card p-4">
              <h2 className="mb-3 text-sm font-medium">{t.topics}</h2>
              <BarList rows={(profile.topics ?? []).slice(0, 12)} empty={t.noTopics} />
            </div>
            <div className="rounded-xl border border-border bg-card p-4">
              <h2 className="mb-3 text-sm font-medium">{t.languages}</h2>
              <BarList rows={profile.languages ?? []} empty={t.noLanguages} />
            </div>
            <div className="rounded-xl border border-border bg-card p-4">
              <h2 className="mb-3 text-sm font-medium">{t.months}</h2>
              <BarList rows={profile.months ?? []} empty={t.noMonths} />
            </div>
            <div className="space-y-4 rounded-xl border border-border bg-card p-4">
              <div>
                <h2 className="mb-3 text-sm font-medium">{t.dashSources}</h2>
                <BarList rows={profile.source_counts ?? []} empty={t.none} />
              </div>
              <div>
                <h2 className="mb-3 text-sm font-medium">{t.dashDimensions}</h2>
                <div className="flex flex-wrap gap-1.5">
                  {(profile.dimension_counts ?? []).length ? (
                    (profile.dimension_counts ?? []).map((row) => (
                      <Badge key={row.key} variant="outline">
                        {row.key} · {row.count}
                      </Badge>
                    ))
                  ) : (
                    <p className="text-sm text-muted-foreground">{t.none}</p>
                  )}
                </div>
              </div>
            </div>
          </section>

          <section className="rounded-xl border border-border bg-card p-4">
            <h2 className="text-sm font-medium">{t.missing}</h2>
            <p className="mt-2 text-sm text-muted-foreground">
              {profile.missing_topics ?? 0} {t.dashMissingTopics} · language coverage {langCoverage}% ·{" "}
              {profile.missing_language ?? 0} {t.dashMissingLang}
            </p>
          </section>

          <section className="space-y-2">
            <h2 className="text-sm font-medium">{t.evidence}</h2>
            <ul className="grid gap-1 sm:grid-cols-2">
              {(profile.topics ?? [])
                .flatMap((row) => row.evidence_object_ids ?? [])
                .filter((id, i, arr) => arr.indexOf(id) === i)
                .slice(0, 12)
                .map((objectId) => (
                  <li key={objectId} className="truncate font-mono text-xs text-muted-foreground">
                    {objectId}
                  </li>
                ))}
            </ul>
          </section>
        </div>
      ) : null}
    </>
  );
}
