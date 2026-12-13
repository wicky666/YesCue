import { NextResponse } from "next/server";

const API_ORIGIN = process.env.UNILIKE_API_ORIGIN ?? "http://127.0.0.1:8765";

export async function GET() {
  const upstream = await fetch(`${API_ORIGIN}/healthz`, { cache: "no-store" });
  const body = await upstream.text();
  return new NextResponse(body, {
    status: upstream.status,
    headers: {
      "content-type": upstream.headers.get("content-type") ?? "application/json",
      "cache-control": "no-store",
    },
  });
}
