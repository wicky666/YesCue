"use client";

import type { FormEvent } from "react";
import { LocaleToggle } from "@/components/locale-toggle";
import { Brand } from "@/components/brand";
import { ThemeToggle } from "@/components/theme-toggle";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useLocale } from "@/components/locale-provider";

export function Landing({
  code,
  setCode,
  busy,
  error,
  onPair,
}: {
  code: string;
  setCode: (value: string) => void;
  busy: boolean;
  error: string | null;
  onPair: (e: FormEvent) => void;
}) {
  const { t } = useLocale();
  return (
    <div className="min-h-screen bg-background">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-4 py-5 sm:px-6">
        <div>
          <div className="text-xl"><Brand /></div>
          <p className="text-xs text-muted-foreground">{t.brandTag}</p>
        </div>
        <div className="flex items-center gap-1">
          <LocaleToggle />
          <ThemeToggle />
        </div>
      </header>

      <main>
        <section className="mx-auto grid max-w-6xl gap-10 px-4 pb-16 pt-6 sm:px-6 lg:grid-cols-[1.1fr_0.9fr] lg:items-center">
          <div className="space-y-6">
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-muted-foreground">
              {t.landingKicker}
            </p>
            <h1 className="max-w-3xl text-4xl font-semibold leading-[1.1] tracking-tight sm:text-5xl">
              {t.landingHero}
            </h1>
            <p className="max-w-xl text-base leading-relaxed text-muted-foreground">
              {t.landingSub}
            </p>
            <ul className="grid gap-2 text-sm text-muted-foreground sm:grid-cols-2">
              {t.landingBullets.map((item) => (
                <li key={item} className="rounded-lg border border-border bg-card px-3 py-2">
                  {item}
                </li>
              ))}
            </ul>
          </div>

          <form
            onSubmit={onPair}
            className="space-y-4 rounded-2xl border border-border bg-card p-5 shadow-sm"
          >
            <h2 className="text-lg font-semibold">{t.pairTitle}</h2>
            <p className="text-sm text-muted-foreground">{t.pairHint}</p>
            <div className="space-y-1.5">
              <Label htmlFor="pair-code">{t.pairingCode}</Label>
              <Input
                id="pair-code"
                name="code"
                autoComplete="off"
                value={code}
                onChange={(e) => setCode(e.target.value)}
                required
                data-testid="pairing-code"
              />
            </div>
            {error ? (
              <p className="text-sm text-destructive" role="alert">
                {error}
              </p>
            ) : null}
            <Button
              type="submit"
              className="w-full"
              disabled={busy || !code.trim()}
              data-testid="pair-submit"
            >
              {busy ? t.pairing : t.openVault}
            </Button>
            <ol className="list-decimal space-y-1 pl-4 text-xs text-muted-foreground">
              {t.pairHowSteps.slice(0, 3).map((step) => (
                <li key={step}>{step}</li>
              ))}
            </ol>
          </form>
        </section>

        <section className="border-y border-border bg-muted/40">
          <div className="mx-auto grid max-w-6xl gap-4 px-4 py-12 sm:grid-cols-2 sm:px-6 lg:grid-cols-3">
            {t.landingFeatures.map((feature) => (
              <article key={feature.title} className="rounded-xl border border-border bg-background p-5">
                <h3 className="text-base font-semibold">{feature.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{feature.body}</p>
              </article>
            ))}
          </div>
        </section>

        <section className="mx-auto max-w-6xl px-4 py-14 sm:px-6">
          <h2 className="text-2xl font-semibold tracking-tight">{t.landingHowTitle}</h2>
          <div className="mt-6 grid gap-4 md:grid-cols-3">
            {t.landingSteps.map((step, index) => (
              <article key={step.title} className="rounded-xl border border-border p-5">
                <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                  {String(index + 1).padStart(2, "0")}
                </p>
                <h3 className="mt-2 font-semibold">{step.title}</h3>
                <p className="mt-2 text-sm text-muted-foreground">{step.body}</p>
              </article>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}
