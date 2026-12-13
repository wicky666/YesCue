import { NextRequest, NextResponse } from "next/server";

const API_ORIGIN = process.env.YESCUE_API_ORIGIN ?? "http://127.0.0.1:8765";

async function proxy(request: NextRequest, pathSegments: string[]) {
  const suffix = pathSegments.join("/");
  const url = new URL(request.url);
  const target = `${API_ORIGIN}/v1/${suffix}${url.search}`;

  const headers = new Headers();
  const pass = [
    "content-type",
    "cookie",
    "x-csrf-token",
    "x-confirm-code",
    "if-match",
    "accept",
  ];
  for (const name of pass) {
    const value = request.headers.get(name);
    if (value) headers.set(name, value);
  }
  // Preserve browser Origin so FastAPI CSRF/Host gates see loopback web origin.
  const origin = request.headers.get("origin");
  if (origin) headers.set("origin", origin);
  headers.set("host", new URL(API_ORIGIN).host);

  const init: RequestInit = {
    method: request.method,
    headers,
    redirect: "manual",
    cache: "no-store",
  };
  if (request.method !== "GET" && request.method !== "HEAD") {
    init.body = await request.arrayBuffer();
  }

  const upstream = await fetch(target, init);
  const responseHeaders = new Headers();
  const contentType = upstream.headers.get("content-type");
  if (contentType) responseHeaders.set("content-type", contentType);
  responseHeaders.set("cache-control", "no-store");

  // Forward every Set-Cookie (Node fetch may join; split carefully).
  const getSetCookie = (
    upstream.headers as Headers & { getSetCookie?: () => string[] }
  ).getSetCookie?.();
  if (getSetCookie && getSetCookie.length > 0) {
    for (const cookie of getSetCookie) {
      responseHeaders.append("set-cookie", cookie);
    }
  } else {
    const single = upstream.headers.get("set-cookie");
    if (single) responseHeaders.append("set-cookie", single);
  }

  const buffer = await upstream.arrayBuffer();
  return new NextResponse(upstream.status===204 ? null : buffer, {
    status: upstream.status,
    headers: responseHeaders,
  });
}

type Ctx = { params: Promise<{ path: string[] }> };

export async function GET(request: NextRequest, ctx: Ctx) {
  const { path } = await ctx.params;
  return proxy(request, path);
}

export async function POST(request: NextRequest, ctx: Ctx) {
  const { path } = await ctx.params;
  return proxy(request, path);
}

export async function PUT(request: NextRequest, ctx: Ctx) {
  const { path } = await ctx.params;
  return proxy(request, path);
}

export async function PATCH(request: NextRequest, ctx: Ctx) {
  const { path } = await ctx.params;
  return proxy(request, path);
}

export async function DELETE(request: NextRequest, ctx: Ctx) {
  const { path } = await ctx.params;
  return proxy(request, path);
}
