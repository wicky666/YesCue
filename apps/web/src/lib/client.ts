"use client";

import { apiFetch } from "./api";
import { idempotencyKeyFor } from "./idempotency";
import type {
  ApprovalItem,
  CreatedClient,
  ClientItem,
  DiscoverResponse,
  Feedback, FeedbackKind,
  GraphResponse,
  EndorseResult,
  Endorsement,
  GitHubAccount,
  ImportRun,
  ProfileResponse,
  SearchResponse,
  SessionPairResponse,
} from "./types";

export function pairSession(code: string) {
  return apiFetch<SessionPairResponse>("/v1/session", {
    method: "POST",
    body: { code },
    skipCsrf: true,
  });
}

export function logoutSession() {
  return apiFetch<void>("/v1/session", { method: "DELETE" });
}

export function getDiscover(params?: {
  mode?: "auto" | "personal" | "collaborative";
  limit?: number;
  created_within_days?: number | null;
  max_stars?: number | null;
  prefer_indie?: boolean;
  commercial_research?: boolean;
  min_score?: number;
  min_similarity?: number;
}) {
  const q = new URLSearchParams();
  if (params?.mode) q.set("mode", params.mode);
  if (params?.limit != null) q.set("limit", String(params.limit));
  if (params?.created_within_days != null) {
    q.set("created_within_days", String(params.created_within_days));
  }
  if (params?.max_stars != null) q.set("max_stars", String(params.max_stars));
  if (params?.prefer_indie != null) q.set("prefer_indie", String(params.prefer_indie));
  if (params?.commercial_research != null) {
    q.set("commercial_research", String(params.commercial_research));
  }
  if (params?.min_score != null) q.set("min_score", String(params.min_score));
  if (params?.min_similarity != null) q.set("min_similarity", String(params.min_similarity));
  const suffix = q.toString() ? `?${q}` : "";
  return apiFetch<DiscoverResponse>(`/v1/discover${suffix}`);
}

export function getGraph(params?: { min_similarity?: number; object_limit?: number }) {
  const q = new URLSearchParams();
  if (params?.min_similarity != null) q.set("min_similarity", String(params.min_similarity));
  if (params?.object_limit != null) q.set("object_limit", String(params.object_limit));
  const suffix = q.toString() ? `?${q}` : "";
  return apiFetch<GraphResponse>(`/v1/graph${suffix}`);
}

export function listFeedback() {
  return apiFetch<{items:Feedback[]}>("/v1/feedback");
}

export function markFeedback(id:string, kind?:FeedbackKind) {
  return apiFetch<void>("/v1/feedback/"+encodeURIComponent(id),
    kind ? {method:"PUT",body:{kind}} : {method:"DELETE"});
}

export function getProfile(params?: {
  source_type?: string;
  from?: string;
  to?: string;
}) {
  const q = new URLSearchParams();
  if (params?.source_type) q.set("source_type", params.source_type);
  if (params?.from) q.set("from", params.from);
  if (params?.to) q.set("to", params.to);
  const suffix = q.toString() ? `?${q}` : "";
  return apiFetch<ProfileResponse>(`/v1/profile${suffix}`);
}

export function searchEndorsements(params: {
  source_type?: string;
  dimension?: string;
  q?: string;
  status?: string;
  cursor?: string | null;
  limit?: number;
}) {
  const q = new URLSearchParams();
  if (params.source_type) q.set("source_type", params.source_type);
  if (params.dimension) q.set("dimension", params.dimension);
  if (params.q) q.set("q", params.q);
  if (params.status) q.set("status", params.status);
  if (params.cursor) q.set("cursor", params.cursor);
  if (params.limit) q.set("limit", String(params.limit));
  const suffix = q.toString() ? `?${q}` : "";
  return apiFetch<SearchResponse>(`/v1/endorsements${suffix}`);
}

export function getEndorsement(id: string) {
  return apiFetch<Endorsement>(`/v1/endorsements/${id}`);
}

export async function createEndorsement(input: {
  githubRepoId?: string;
  url?: string;
  object_id?: string;
  dimensions?: string[];
  reason?: string | null;
  expected_version: number;
  actionKey: string;
}) {
  if (input.url && !input.object_id) {
    const url = new URL(input.url);
    const name = url.pathname.replace(/^\/|\/$/g,"").replace(/\.git$/i,"");
    const github = ["github.com","www.github.com"].includes(url.hostname.toLowerCase());
    if (input.githubRepoId || (github && /^[^/]+\/[^/]+$/.test(name))) {
      if (!github || url.username || url.password || url.port || url.protocol !== "https:") {
        throw new Error("Use a public https://github.com/owner/repository link.");
      }
      const verified = await apiFetch<{object_id:string; revoked_version?:number}>(
        "/v1/objects/resolve-github", {method:"POST",body:{
          full_name:name,expected_repo_id:input.githubRepoId
        }});
      input = {...input,url:undefined,object_id:verified.object_id,
        expected_version:input.expected_version || verified.revoked_version || 0};
    }
  }
  return apiFetch<EndorseResult>("/v1/endorsements", {
    method: "POST",
    body: {
      idempotency_key: idempotencyKeyFor(input.actionKey),
      expected_version: input.expected_version,
      url: input.url,
      object_id: input.object_id,
      dimensions: input.dimensions,
      reason: input.reason,
    },
  });
}

export function revokeEndorsement(id: string, expected_version: number, actionKey: string) {
  return apiFetch<EndorseResult>(`/v1/endorsements/${id}/revoke`, {
    method: "POST",
    body: {
      idempotency_key: idempotencyKeyFor(actionKey),
      expected_version,
    },
  });
}

export function deleteEndorsement(id: string, version: number) {
  return apiFetch<void>(`/v1/endorsements/${id}`, {
    method: "DELETE",
    headers: { "If-Match": String(version) },
  });
}

export function exportMe() {
  return apiFetch<Record<string, unknown>>("/v1/me/export", { method: "POST" });
}

export function clearMe(confirmCode: string) {
  return apiFetch<void>("/v1/me", {
    method: "DELETE",
    headers: { "X-Confirm-Code": confirmCode },
  });
}

export function listClients() {
  return apiFetch<{ items: ClientItem[] }>("/v1/clients");
}

export function createClient(input: {
  name: string;
  request_write: boolean;
  confirmed: boolean;
}) {
  return apiFetch<CreatedClient>("/v1/clients", {
    method: "POST",
    body: input,
  });
}

export function revokeClient(id: string) {
  return apiFetch<void>(`/v1/clients/${id}`, { method: "DELETE" });
}

export function listApprovals() {
  return apiFetch<{ items: ApprovalItem[]; recent:{client_id:string; request_id:string; operation:string; state:string}[] }>("/v1/approvals");
}

export function decideApproval(requestId: string, decision: "approve" | "deny") {
  return apiFetch<{ state: string }>(`/v1/approvals/${encodeURIComponent(requestId)}`, {
    method: "POST",
    body: { decision },
  });
}

export function githubAccount() {
  return apiFetch<GitHubAccount>("/v1/github/account");
}

export function startGithubImport(confirmed_subject: string, actionKey: string) {
  return apiFetch<ImportRun>("/v1/imports/github", {
    method: "POST",
    body: {
      idempotency_key: idempotencyKeyFor(actionKey),
      confirmed_subject,
    },
  });
}

export function getGithubImport(runId: string) {
  return apiFetch<ImportRun & Record<string, unknown>>(`/v1/imports/github/${runId}`);
}

export function cancelGithubImport(runId: string) {
  return apiFetch<ImportRun>(`/v1/imports/github/${runId}/cancel`, {
    method: "POST",
  });
}
