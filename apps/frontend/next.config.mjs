import path from "node:path";
import { fileURLToPath } from "node:url";

/**
 * Same-origin API architecture.
 *
 * Browser code only calls same-origin `/api/v1/...`. In development the
 * rewrite below proxies those requests to Django (API_ORIGIN, default
 * http://localhost:8000), so the Django session cookie is first-party.
 * In production a reverse proxy in front of the deployment MUST route
 * `/api/v1/` to Django and serve the frontend from the same origin;
 * see docs/design/DESIGN-SYSTEM.md.
 * No secrets belong in this file: API_ORIGIN is a non-secret origin only.
 *
 * @type {import('next').NextConfig}
 */
const apiOrigin = process.env.API_ORIGIN ?? "http://localhost:8000";

const nextConfig = {
  // Pin the tracing root to this package so an unrelated lockfile higher
  // in the directory tree cannot be mistaken for the workspace root.
  outputFileTracingRoot: path.join(path.dirname(fileURLToPath(import.meta.url))),
  async rewrites() {
    return [{ source: "/api/v1/:path*", destination: `${apiOrigin}/api/v1/:path*` }];
  },
};
export default nextConfig;
