import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  devIndicators: false,
  // /v1 and /healthz are proxied by App Router route handlers so Set-Cookie
  // reaches the browser on the Next origin (127.0.0.1:3000).
};

export default nextConfig;
