import { describe, expect, it } from "vitest";
import { isProtectedPath, postLoginPath, resolveAccess } from "./guards";

describe("route guards", () => {
  it("protects /app and nested paths only", () => {
    expect(isProtectedPath("/app")).toBe(true);
    expect(isProtectedPath("/app/organisations")).toBe(true);
    expect(isProtectedPath("/login")).toBe(false);
    expect(isProtectedPath("/apple")).toBe(false);
  });
  it("reports loading before deciding", () => {
    expect(resolveAccess("/app", { loading: true, authenticated: false }).action).toBe("loading");
  });
  it("redirects anonymous users from protected paths with a next parameter", () => {
    const decision = resolveAccess("/app/organisations", { loading: false, authenticated: false });
    expect(decision).toEqual({ action: "redirect", to: "/login?next=%2Fapp%2Forganisations" });
  });
  it("redirects authenticated users away from auth pages", () => {
    expect(resolveAccess("/login", { loading: false, authenticated: true })).toEqual({ action: "redirect", to: "/app" });
  });
  it("allows public paths for anonymous users", () => {
    expect(resolveAccess("/forgot-password", { loading: false, authenticated: false }).action).toBe("allow");
  });
  it("accepts only same-site post-login paths", () => {
    expect(postLoginPath("/app/organisations")).toBe("/app/organisations");
    expect(postLoginPath("//evil.example")).toBe("/app");
    expect(postLoginPath("https://evil.example")).toBe("/app");
    expect(postLoginPath(undefined)).toBe("/app");
  });
});
