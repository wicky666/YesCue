"use client";

import Link from "next/link";
import { clearCsrf } from "@/lib/csrf";
import { useEffect, useState } from "react";
import { useLocale } from "@/components/locale-provider";
import { PageHeader } from "@/components/page-header";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

import { ApiError } from "@/lib/api";
import {
  cancelGithubImport,
  clearMe,
  exportMe,
  getGithubImport,
  githubAccount,
  startGithubImport,
} from "@/lib/client";
import { resetIdempotency } from "@/lib/idempotency";
import type { GitHubAccount, ImportRun } from "@/lib/types";

export default function IntegrationsPage() {
  const {t,locale}=useLocale();
  const zh=locale==="zh";
  const [account,setAccount]=useState<GitHubAccount>();
  const [run,setRun]=useState<ImportRun>();
  const [error,setError]=useState("");
  const [busy,setBusy]=useState(false);
  const [snapshot,setSnapshot]=useState<Record<string,unknown>>();
  const [confirm,setConfirm]=useState("");
  const [cleared,setCleared]=useState(false);
  const action="import:"+account?.provider_subject;
  const running=run && ["queued","running"].includes(run.status);

  async function act(task:()=>Promise<void>){
    setError("");setBusy(true);
    try {await task()}
    catch(err){
      if(err instanceof ApiError && err.status===424){
        setAccount(undefined);
        setError(zh?"检查本地服务的 GitHub 凭据。研究清单仍可使用。":"Check the GitHub token in your local service. Your research list is still available.");
      }else setError(err instanceof Error?err.message:t.loadFailed);
    }finally{setBusy(false)}
  }
  function update(row:ImportRun){
    if(!["queued","running"].includes(row.status)) resetIdempotency(action);
    setRun(row);
  }
  useEffect(()=>{
    if(!running || !run || error || busy) return;
    let live=true;
    const timer=setTimeout(async()=>{
      try{
        const row=await getGithubImport(run.run_id);
        if(!live)return;
        if(!["queued","running"].includes(row.status)) resetIdempotency(action);
        setRun(row);
      }catch(err){if(live)setError(err instanceof Error?err.message:t.loadFailed)}
    },800);
    return ()=>{live=false;clearTimeout(timer)};
  },[run,running,busy,error,action,t.loadFailed]);

  function download(){
    const url=URL.createObjectURL(new Blob([JSON.stringify(snapshot,null,2)],{type:"application/json"}));
    const a=document.createElement("a");
    a.href=url;a.download="yescue-private.json";a.click();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
    setSnapshot(undefined);
  }
  if(cleared)return <p role="status">{zh?"数据已清除。请重启本地服务。":"Data cleared. Restart the local service."}</p>;
  return <>
    <PageHeader title={t.integrationsTitle} description={zh?"连接 GitHub，管理本机数据。":"Connect GitHub and manage your local data."}/>
    {error && <p className="text-destructive" role="alert">{error}</p>}
    <section className="max-w-2xl space-y-4 border-t pt-6">
      <h2 className="text-xl font-medium">GitHub Stars</h2>
      <p>{zh?"只读取你标星的公开仓库，不改变 GitHub 上的 Star。仅完整同步后才核对取消标星的项目。":"Read public starred repositories only. Nothing changes on GitHub. Removed stars are checked after a complete sync."}</p>
      <details><summary>{zh?"如何连接？":"How do I connect?"}</summary>
        <p className="mt-2 text-sm">{zh?"在 API 启动环境中设置只读 YESCUE_GITHUB_TOKEN，重启后配对。不要把令牌粘贴到网页。":"Set a read-only YESCUE_GITHUB_TOKEN in the API environment, restart and pair. Never paste a token into this page."}</p>
      </details>
      <div className="flex flex-wrap gap-2">
        <Button variant={account?"outline":"default"} disabled={busy||running} data-testid="gh-preview"
          onClick={()=>act(async()=>{setAccount(await githubAccount());setRun(undefined)})}>
          {zh?"核对账号":"Check account"}
        </Button>
        {account && <Button disabled={busy||running} data-testid="gh-import" onClick={()=>act(async()=>{
          const row=await startGithubImport(account.provider_subject,action);
          update(row);
        })}>{zh?"确认导入公开 Stars":"Import public stars"} · @{account.login}</Button>}
        {running && <Button variant="outline" disabled={busy} onClick={()=>act(async()=>update(await cancelGithubImport(run.run_id)))}>{zh?"取消":"Cancel"}</Button>}
        {running && error && <Button onClick={()=>setError("")}>{zh?"恢复进度查询":"Resume polling"}</Button>}
      </div>
      <div role="status">
        {busy && t.loadingShort}
        {run && <div data-testid="run" className="space-y-1 border-l-2 border-primary pl-3">
          <p>{run.status} · {zh?"页":"Page"} {run.page??0}</p>
          <p>{zh?"已读取":"Seen"} {run.counts?.seen??0} · {zh?"新增":"New"} {run.counts?.created??0} · {zh?"更新":"Updated"} {run.counts?.updated??0} · {zh?"移除":"Removed"} {run.counts?.revoked??0}</p>
          {run.error_code && <p>{run.error_code} · {zh?"请核对账号后重试":"Check your account and retry"} {run.retry_at && new Date(run.retry_at).toLocaleString()}</p>}
        </div>}
      </div>
      <Link className="underline" href="/likes">{t.navLikes}</Link>
      <Link className="ml-5 underline" href="/discover">{t.navDiscover} →</Link>
    </section>
    <section className="max-w-2xl space-y-4 border-t pt-6">
      <h2 className="text-xl font-medium">{zh?"我的数据":"My data"}</h2>
      <Button variant="outline" data-testid="preview" disabled={busy||running} onClick={()=>act(async()=>setSnapshot(await exportMe()))}>{zh?"预览导出":"Preview export"}</Button>
      {snapshot && <div className="space-y-3">
        <p>{zh?"包含私人理由，请妥善保存。":"Includes private notes. Keep this file safe."}</p>
        <ul>{Object.entries(snapshot).filter(([,v])=>Array.isArray(v)).map(([k,v])=><li key={k}>{k} · {(v as unknown[]).length}</li>)}</ul>
        <Button data-testid="download" onClick={download}>{zh?"下载快照":"Download snapshot"}</Button>
      </div>}
      <details><summary className="text-destructive">{zh?"永久删除本机数据":"Permanently erase local data"}</summary>
        <form className="mt-3 space-y-3" onSubmit={e=>{
          e.preventDefault();
          if(window.confirm(t.clearConfirm))void act(async()=>{
            await clearMe(confirm.trim());clearCsrf();setSnapshot(undefined);setCleared(true);
          });
        }}>
          <Label htmlFor="confirm">{zh?"先停止 MCP，再输入终端中的清除确认码。此操作不可恢复。":"Stop MCP first. Enter the terminal confirm code. This cannot be undone."}</Label>
          <Input id="confirm" type="password" autoComplete="off" required value={confirm} onChange={e=>setConfirm(e.target.value)}/>
          <Button variant="destructive" disabled={busy||running}>{zh?"永久删除":"Erase permanently"}</Button>
        </form>
      </details>
    </section>
  </>
}
