"use client";

import { useLocale } from "@/components/locale-provider";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export function LocaleToggle() {
  const { locale, setLocale, t } = useLocale();

  return (
    <div
      className="inline-flex items-center rounded-md border border-border p-0.5"
      role="group"
      aria-label={t.toggleLang}
    >
      <Button
        type="button"
        variant="ghost"
        size="sm"
        className={cn("h-7 px-2 text-xs", locale === "en" && "bg-accent")}
        data-testid="locale-en"
        onClick={() => setLocale("en")}
      >
        {t.langEn}
      </Button>
      <Button
        type="button"
        variant="ghost"
        size="sm"
        className={cn("h-7 px-2 text-xs", locale === "zh" && "bg-accent")}
        data-testid="locale-zh"
        onClick={() => setLocale("zh")}
      >
        {t.langZh}
      </Button>
    </div>
  );
}
