"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { ArrowUpRight, Check, Undo2 } from "lucide-react";
import { useLocale } from "@/components/locale-provider";
import { Button } from "@/components/ui/button";
import { createEndorsement, getDiscover, listFeedback, markFeedback, revokeEndorsement } from "@/lib/client";
import { resetIdempotency } from "@/lib/idempotency";
import type {DiscoverResponse, FeedbackKind, Feedback, EndorseResult} from "@/lib/types";

export default function Discover() {
  const {locale,t} = useLocale();
  const zh = locale === "zh";
  const [response,setResponse] = useState<DiscoverResponse>();
  const [marks,setMarks] = useState<Feedback[]>([]);
  const [selected,select] = useState(0);
  const [saved,setSaved] = useState<{name:string; result:EndorseResult}>();
  const [notice,setNotice] = useState("");
  const [error,setError] = useState("");
  const [busy,setBusy] = useState(false);
  const [days,setDays] = useState(30);
  const [stars,setStars] = useState(500);
  const [draft,setDraft] = useState<Record<string,string>>({});
  const focus = useRef<HTMLButtonElement>(null);
  const items = response?.items.filter(i=>!marks.some(m=>m.github_repo_id===i.github_repo_id)) ?? [];
  const index = Math.min(selected,Math.max(0,items.length-1));
  const item = items[index];
  const labels = {known:zh?"已知":"Already know", irrelevant:zh?"不相关":"Irrelevant", later:zh?"稍后看":"Later"};
  useEffect(()=>{
    let live=true;
    listFeedback().then(data=>{if(live) setMarks(data.items)}).catch(()=>{if(live) setError(t.loadFailed)});
    return ()=>{live=false};
  },[t.loadFailed]);

  async function act(fn:()=>Promise<void>) {
    if(busy) return;
    setBusy(true);setError("");setNotice("");
    try { await fn() }
    catch(err) { setError(err instanceof Error ? err.message : t.loadFailed) }
    finally {setBusy(false)}
  }
  function refresh(){
    void act(async()=>{
      const data=await getDiscover({mode:"personal",limit:5,created_within_days:days,max_stars:stars});
      setResponse(data);select(0);
      requestAnimationFrame(()=>focus.current?.focus({preventScroll:true}));
    });
  }
  function endorse(){
    void act(async()=>{
      const id=item.github_repo_id;
      const key="discover:"+id;
      const result=await createEndorsement({url:"https://github.com/"+item.full_name,
        githubRepoId:id,expected_version:0,dimensions:["worth_studying"],
        reason:draft[id]?.trim()||null,actionKey:key});
      resetIdempotency(key);
      setSaved({name:item.full_name,result});
    });
  }
  function undo(){
    if(!saved) return;
    void act(async()=>{
      const {endorsement_id:id,result_version:version}=saved.result;
      const key="undo:"+id+":"+version;
      await revokeEndorsement(id,version,key);
      resetIdempotency(key);setSaved(undefined);setNotice(zh?"已撤销认可":"Endorsement revoked");
    });
  }
  function mark(id:string,kind?:FeedbackKind){
    void act(async()=>{
      await markFeedback(id,kind);
      setMarks(prev=>{
        const rest=prev.filter(m=>m.github_repo_id!==id);
        return kind?[{github_repo_id:id,kind,updated_at:new Date().toISOString()},...rest]:rest;
      });
      setNotice(kind?labels[kind]:(zh?"已恢复，可重新查找":"Restored. Search again to refresh."));
    });
  }
  return <section className="discovery space-y-5" onKeyDown={e=>{
    if(!items.length||busy||e.ctrlKey||e.metaKey||e.altKey||!["j","k"].includes(e.key)||
      (e.target as Element).matches("input, textarea, select")) return;
    e.preventDefault();select((index+(e.key==="j"?1:-1)+items.length)%items.length);
    focus.current?.focus();
  }}>
    <header className="flex flex-wrap items-center justify-between gap-2">
      <h1 className="text-3xl font-semibold tracking-tight">{t.navDiscover}</h1>
      <Button data-testid="discover-refresh" disabled={busy} onClick={refresh}>
        {busy?t.loadingShort:zh?"查找公开项目":"Find projects"}
      </Button>
    </header>
    <div className="space-y-2 text-sm text-muted-foreground">
      <p>{zh?"点击查找会将兴趣主题发送至 GitHub 搜索。你的理由留在本机。":"Search sends your topics to GitHub. Your notes stay local."}</p>
      <details><summary>{zh?"调整项目范围":"Search filters"}</summary>
        <div className="mt-2 flex flex-wrap gap-4">
          <label>{zh?"创建天数以内 ":"Created within "}
            <select value={days} onChange={e=>setDays(+e.target.value)}>{[7,30,90,180,365].map(n=><option key={n} value={n}>{n}{zh?" 天":" days"}</option>)}</select></label>
          <label>{zh?"星数低于 ":"Stars below "}
            <select value={stars} onChange={e=>setStars(+e.target.value)}>{[100,500,1000,5000].map(n=><option key={n}>{n}</option>)}</select></label>
        </div>
      </details>
    </div>
    {error && <p role="alert" className="text-destructive">{error} <Link href="/integrations" className="underline">{zh?"检查连接":"Check connection"}</Link></p>}
    <div role="status" className="empty:hidden">{notice}{saved && <div className="flex flex-wrap items-center gap-3 bg-accent p-3">
      <Check size={18}/>{saved.name} · {zh?"已认可":"Endorsed"}
      <Link className="underline" href={"/likes/"+saved.result.endorsement_id}>{zh?"补充理由":"Edit note"}</Link>
      <Button variant="outline" disabled={busy} onClick={undo} data-testid="undo"><Undo2 size={16}/>{zh?"撤销":"Undo"}</Button>
    </div>}</div>
    {response && <p className="text-xs tracking-wide text-muted-foreground" data-testid="discover-meta">
      GitHub Search · {response.effective_filters.created_within_days}{zh?" 天内":" days"} · &lt; {response.effective_filters.max_stars} ★
    </p>}
    {item ? <div className="grid border-y lg:grid-cols-[minmax(0,1fr)_20rem]">
      <article className="min-w-0 space-y-4 py-5 lg:pr-8" data-testid="candidate">
        <div aria-live="polite">
          <p className="mb-2 text-xs tabular-nums text-muted-foreground">{index+1} / {items.length}　·　{item.language}　{item.stargazers_count} ★</p>
          <h2 className="text-2xl font-semibold tracking-tight">
            <a href={"https://github.com/"+item.full_name} rel="noreferrer" target="_blank">{item.full_name} <ArrowUpRight className="inline" size={20}/></a>
          </h2>
          <p className="mt-2 line-clamp-3 text-sm">{item.description}</p>
          <p className="mt-4 border-l-2 border-primary pl-3 text-sm">{zh?"与你重合的主题或语言":"Shared topics or language"} · {item.matched_topics.join(", ")||item.language}</p>
        </div>
        <details><summary>{zh?"补充自己的理由（可选）":"Add a note (optional)"}</summary>
          <textarea aria-label={t.reason} maxLength={1000} value={draft[item.github_repo_id]||""}
            onChange={e=>setDraft({...draft,[item.github_repo_id]:e.target.value})}
            className="mt-2 w-full rounded-md border bg-background p-2"/>
        </details>
        <div className="flex flex-wrap gap-1">
          <Button ref={focus} onClick={endorse} disabled={busy||saved?.name===item.full_name} data-testid="discover-endorse">
            <Check size={17}/>{zh?"认可 · 值得研究":"Endorse · Worth studying"}
          </Button>
          {(Object.keys(labels) as FeedbackKind[]).map(k=><Button key={k} disabled={busy} variant="ghost" data-testid={"mark-"+k} onClick={()=>mark(item.github_repo_id,k)}>{labels[k]}</Button>)}
        </div>
      </article>
      <aside className="min-w-0 border-t py-5 lg:border-l lg:border-t-0 lg:pl-6">
        <p className="mb-3 text-xs text-muted-foreground">{zh?"本次候选":"This search"}　·　J / K</p>
        {items.map((row,i)=><button key={row.github_repo_id} aria-pressed={index===i}
          className="block w-full rounded-md px-3 py-3 text-left text-sm hover:underline aria-pressed:bg-accent"
          onClick={()=>{select(i);focus.current?.focus()}}>{row.full_name}</button>)}
      </aside>
    </div>: !busy && <div className="space-y-4 border-y py-8">
      <h2 className="text-xl font-medium">{!response || response.status==="insufficient_profile"?
        zh?"先导入 Stars，再按兴趣发现项目":"Start with your GitHub Stars":
        response.status==="missing_github_token"?zh?"需要 GitHub 凭据":"Connect GitHub":
        zh?"暂无新候选，试试扩大范围":"No new matches. Try broader filters."}</h2>
      <Link className="underline" href="/integrations">{zh?"连接 GitHub":"Connect GitHub"}</Link>
      <Link className="ml-5 underline" href="/likes">{t.navLikes}</Link>
    </div>}
    <details className="text-sm"><summary>{zh?"稍后与隐藏项目":"Later & hidden"} · {marks.length}</summary>
      <p className="my-2 text-muted-foreground">{zh?"仅本地保留，移除前不再推荐，不计为认可。":"Hidden locally until restored. These choices never count as endorsements."}</p>
      {marks.map(m=><div key={m.github_repo_id} className="flex items-center justify-between gap-2 border-t py-2">
        <a href={"https://api.github.com/repositories/"+m.github_repo_id} rel="noreferrer" target="_blank">{labels[m.kind]} · GitHub #{m.github_repo_id}</a>
        <Button variant="outline" disabled={busy} onClick={()=>mark(m.github_repo_id)} data-testid="restore">{zh?"恢复":"Restore"}</Button>
      </div>)}
    </details>
  </section>
}
