"use client";

import { Brand } from "@/components/brand";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Crosshair,
  FolderGit2,
  GitGraph,
  Plug,
  ThumbsUp,
  UserRound,
} from "lucide-react";
import { useEffect, useState } from "react";
import { useLocale } from "@/components/locale-provider";
import { Landing } from "@/components/landing";
import { LocaleToggle } from "@/components/locale-toggle";
import { ThemeToggle } from "@/components/theme-toggle";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { ApiError } from "@/lib/api";
import { clearCsrf, getCsrf, setCsrf } from "@/lib/csrf";
import { getProfile, logoutSession, pairSession } from "@/lib/client";
import { cn } from "@/lib/utils";

export function AppShell({ children }: { children: React.ReactNode }) {
  const { t } = useLocale();
  const pathname = usePathname();
  const router = useRouter();
  const [ready, setReady] = useState(false);
  const [authed, setAuthed] = useState(false);
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const workspace = [
    { href: "/likes", label: t.navLikes, icon: ThumbsUp },
    { href: "/discover", label: t.navDiscover, icon: Crosshair },
    { href: "/graph", label: t.navGraph, icon: GitGraph },
    { href: "/profile", label: t.navProfile, icon: UserRound },
  ] as const;


  const sources = [{ href: "/integrations", label: t.navGithub, icon: FolderGit2 }] as const;

  async function probe() {
    try {
      if (!getCsrf()) {
        setAuthed(false);
        setReady(true);
        return;
      }
      await getProfile();
      setAuthed(true);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        clearCsrf();
        setAuthed(false);
      } else if (err instanceof ApiError) {
        setAuthed(Boolean(getCsrf()));
      } else {
        setAuthed(false);
      }
    } finally {
      setReady(true);
    }
  }

  useEffect(() => {
    const timer=setTimeout(probe,0);
    const onUnauthorized = () => {
      clearCsrf();
      setAuthed(false);
      router.push("/");
    };
    window.addEventListener("yescue:unauthorized", onUnauthorized);
    return () => { clearTimeout(timer); window.removeEventListener("yescue:unauthorized", onUnauthorized); };
  }, [router]);

  async function onPair(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const session = await pairSession(code.trim());
      setCsrf(session.csrf_token);
      setCode("");
      setAuthed(true);
      await router.push("/likes");
      router.refresh();
    } catch (err) {
      clearCsrf();
      setAuthed(false);
      setError(err instanceof Error ? err.message : t.pairFailed);
    } finally {
      setBusy(false);
    }
  }

  async function onLogout() {
    try {
      await logoutSession();
    } catch {
      /* cookie may already be gone */
    }
    clearCsrf();
    setAuthed(false);
    router.push("/");
  }

  if (!ready) {
    return (
      <div className="grid min-h-screen place-items-center text-sm text-muted-foreground" role="status">
        {t.loading}
      </div>
    );
  }

  if (!authed) {
    return (
      <Landing
        code={code}
        setCode={setCode}
        busy={busy}
        error={error}
        onPair={onPair}
      />
    );
  }

  return (
    <div className="flex min-h-screen flex-col md:flex-row">
      <aside className="flex shrink-0 flex-col border-b border-border bg-sidebar px-3 py-3 md:w-56 md:border-b-0 md:border-r md:py-4">
        <div className="mb-3 flex items-center justify-between gap-2 md:mb-6 md:block">
          <Link href="/" className="brand-mark px-2 text-lg font-semibold text-foreground">
            <Brand />
          </Link>
          <div className="flex items-center gap-1 md:hidden">
            <LocaleToggle />
            <ThemeToggle />
            <Button type="button" variant="ghost" size="sm" onClick={() => void onLogout()}>
              {t.signOut}
            </Button>
          </div>
        </div>

        <nav aria-label="Primary" className="grid grid-cols-3 gap-1 md:flex md:flex-col md:flex-1 md:gap-6">
          <NavGroup title={t.workspace}>
            {workspace.map((item) => (
              <NavLink
                key={item.href}
                href={item.href}
                label={item.label}
                icon={item.icon}
                active={pathname.startsWith(item.href)}
              />
            ))}

          </NavGroup>

          <NavGroup title={t.sources}>
            {sources.map((item) => (
              <NavLink
                key={item.href}
                href={item.href}
                label={item.label}
                icon={item.icon}
                active={pathname.startsWith(item.href)}
              />
            ))}

          </NavGroup>

          <div className="contents md:block md:space-y-1 md:mt-auto">
            <Separator className="mb-3 hidden md:block" />
            <NavLink
              href="/mcp"
              label={t.navMcp}
              icon={Plug}
              active={pathname.startsWith("/mcp")}
            />
          </div>
        </nav>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="hidden h-12 items-center justify-end gap-2 border-b border-border px-4 md:flex">
          <LocaleToggle />
          <ThemeToggle />
          <Button type="button" variant="ghost" size="sm" onClick={() => void onLogout()}>
            {t.signOut}
          </Button>
        </header>
        <main className="mx-auto w-full max-w-6xl flex-1 space-y-6 px-4 py-6 sm:px-6">
          {children}
        </main>
      </div>
    </div>
  );
}

function NavGroup({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="contents md:block md:space-y-1">
      <p className="hidden md:block px-2 text-[11px] font-medium uppercase tracking-wide text-muted-foreground">
        {title}
      </p>
      <div className="contents md:block md:space-y-0.5">{children}</div>
    </div>
  );
}

function NavLink({
  href,
  label,
  icon: Icon,
  active,
}: {
  href: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  active: boolean;
}) {
  return (
    <Link
      href={href} aria-current={active?"page":undefined}
      className={cn(
        "flex items-center min-h-11 justify-center gap-2 rounded-md px-1 py-1.5 text-xs md:justify-start md:text-sm text-sidebar-foreground transition-colors hover:bg-accent hover:text-accent-foreground",
        active && "bg-accent font-medium text-sidebar-active",
      )}
    >
      <Icon className="hidden h-4 w-4 shrink-0 opacity-70 md:block" />
      {label}
    </Link>
  );
}
