"use client";

import { clearCsrf, getCsrf } from "./csrf";
import type { ApiErrorBody } from "./types";

export class ApiError extends Error {
  code: string;
  status: number;
  retryable: boolean;
  body: ApiErrorBody | null;

  constructor(status: number, body: ApiErrorBody | null, fallback: string) {
    super(body?.error?.message ?? fallback);
    this.name = "ApiError";
    this.status = status;
    this.code = body?.error?.code ?? "HTTP_ERROR";
    this.retryable = Boolean(body?.error?.retryable);
    this.body = body;
  }
}

type RequestOptions = {
  method?: string;
  body?: unknown;
  headers?: Record<string, string>;
  signal?: AbortSignal;
  timeoutMs?: number;
  /** Skip CSRF header (pairing POST still needs Origin via browser). */
  skipCsrf?: boolean;
};

async function parseError(response: Response): Promise<ApiErrorBody | null> {
  try {
    return (await response.json()) as ApiErrorBody;
  } catch {
    return null;
  }
}

export async function apiFetch<T>(
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  const controller = new AbortController();
  const timeout = setTimeout(
    () => controller.abort(),
    options.timeoutMs ?? 30_000,
  );
  if (options.signal) {
    options.signal.addEventListener("abort", () => controller.abort());
  }

  const method = options.method ?? "GET";
  const headers: Record<string, string> = {
    Accept: "application/json",
    ...options.headers,
  };
  if (options.body !== undefined) {
    headers["Content-Type"] = "application/json";
  }
  const write = !["GET", "HEAD", "OPTIONS"].includes(method.toUpperCase());
  if (write && !options.skipCsrf) {
    const csrf = getCsrf();
    if (csrf) headers["X-CSRF-Token"] = csrf;
  }

  try {
    const response = await fetch(path, {
      method,
      credentials: "include",
      headers,
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
      signal: controller.signal,
      cache: "no-store",
    });

    if (response.status === 401) {
      clearCsrf();
      if (typeof window !== "undefined" && !path.includes("/v1/session")) {
        window.dispatchEvent(new Event("unilike:unauthorized"));
      }
    }

    if (response.status === 204) {
      return undefined as T;
    }

    if (!response.ok) {
      const errBody = await parseError(response);
      throw new ApiError(response.status, errBody, response.statusText);
    }

    if (response.headers.get("content-type")?.includes("application/json")) {
      return (await response.json()) as T;
    }
    return undefined as T;
  } finally {
    clearTimeout(timeout);
  }
}
