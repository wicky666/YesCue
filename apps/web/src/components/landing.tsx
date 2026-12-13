"use client";

import { useRef, type FormEvent } from "react";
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
  const {locale} = useLocale();
  const zh=locale==="zh";
  const demo=useRef<HTMLDialogElement>(null);
  return <main className="mx-auto flex min-h-screen max-w-6xl flex-col px-5 sm:px-10">
    <header className="flex items-center justify-between border-b py-5">
      <div className="text-xl"><Brand/></div><div className="flex gap-2"><LocaleToggle/><ThemeToggle/></div>
    </header>
    <section className="my-auto grid items-center gap-12 py-12 lg:grid-cols-[1.6fr_1fr]">
      <div className="space-y-6">
        <p className="text-xs font-semibold uppercase tracking-[0.16em]">Every yes is a signal.</p>
        <h1 className="text-5xl font-semibold leading-[1.06] tracking-[-0.045em] sm:text-6xl">{zh?"从点过的星，":"From starred"}<br/>{zh?"找到下一个好项目。":"to worth trying."}</h1>
        <p className="max-w-md text-lg text-muted-foreground">{zh?"用你的 GitHub Stars 发现相关项目。留下自己的判断，下次选型时，和 AI 一起找回来。":"Find projects related to your GitHub Stars. Keep your own reasons and let a trusted AI client look them up later."}</p>
        <Button size="lg" onClick={()=>demo.current?.showModal()} data-testid="demo">{zh?"先试用示例 →":"Try a sample →"}</Button>
        <p className="text-sm text-muted-foreground">{zh?"无需账号 · 本地示例，刷新即重置":"No account · Offline sample · Resets on reload"}</p>
      </div>
      <form onSubmit={onPair} className="space-y-4 border-t pt-6 lg:border-l lg:border-t-0 lg:pl-10">
        <h2 className="text-xl font-semibold">{zh?"使用我的数据":"Use my own data"}</h2>
        <p className="text-sm text-muted-foreground">{zh?"输入启动窗口中的一次性配对码。若已失效，请重启本地服务。":"Enter the one-time code from your YesCue terminal. Restart the local service for a fresh code."}</p>
        <Label htmlFor="pair">{zh?"配对码":"Pairing code"}</Label>
        <Input id="pair" type="password" required autoComplete="off" value={code} onChange={e=>setCode(e.target.value)} data-testid="pairing-code"/>
        {error && <p role="alert">{error}</p>}
        <Button type="submit" variant="outline" disabled={busy} data-testid="pair-submit">{zh?"打开研究清单":"Open research list"}</Button>
      </form>
    </section>
    <dialog ref={demo} className="w-[min(95vw,680px)] rounded-xl bg-background text-foreground backdrop:bg-black/50">
      <div className="flex justify-end p-2"><Button variant="ghost" onClick={()=>demo.current?.close()}>{zh?"关闭":"Close"} ×</Button></div>
      <iframe className="h-[min(70vh,520px)] w-full" title={zh?"离线示例":"Offline sample"} sandbox="allow-scripts" src={"/demo.html#"+locale}/>
    </dialog>
  </main>
}
