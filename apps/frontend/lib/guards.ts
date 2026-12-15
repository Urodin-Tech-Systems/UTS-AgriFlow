/**
 * Pure route-access decisions for the client-side guard.
 *
 * These decisions control navigation only. They are not a security
 * boundary: the Django backend authorizes every API operation.
 */

export const PUBLIC_PATHS = ["/", "/login", "/register", "/forgot-password", "/reset-password", "/verify-email"] as const;

/** Auth-only pages that an authenticated user should leave. */
const AUTH_PAGES = new Set(["/login", "/register"]);

export function isProtectedPath(pathname: string): boolean {
  return pathname === "/app" || pathname.startsWith("/app/");
}

export function isPublicPath(pathname: string): boolean {
  return (PUBLIC_PATHS as readonly string[]).includes(pathname);
}

export type AccessDecision =
  | { action: "allow" }
  | { action: "loading" }
  | { action: "redirect"; to: string };

export function resolveAccess(pathname: string, state: { loading: boolean; authenticated: boolean }): AccessDecision {
  if (state.loading) return { action: "loading" };
  if (isProtectedPath(pathname) && !state.authenticated) {
    return { action: "redirect", to: `/login?next=${encodeURIComponent(pathname)}` };
  }
  if (state.authenticated && AUTH_PAGES.has(pathname)) {
    return { action: "redirect", to: "/app" };
  }
  return { action: "allow" };
}

/** Accept only same-site absolute paths as post-authentication redirects. */
export function postLoginPath(next: string | null | undefined): string {
  if (!next) return "/app";
  if (!next.startsWith("/") || next.startsWith("//") || next.includes("\\")) return "/app";
  return next;
}
