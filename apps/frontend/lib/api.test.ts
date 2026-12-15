import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, apiRequest, ensureCsrfToken } from "./api";

interface FakeDocument { cookie: string }

function installDocument(initialCookie = ""): FakeDocument {
  const doc: FakeDocument = { cookie: initialCookie };
  Object.defineProperty(globalThis, "document", { value: doc, configurable: true });
  return doc;
}

afterEach(() => {
  vi.unstubAllGlobals();
  // @ts-expect-error test cleanup
  delete globalThis.document;
});

describe("api client", () => {
  it("sends no CSRF header for safe GET requests", async () => {
    installDocument();
    const fetchMock = vi.fn(async () => new Response(JSON.stringify({ ok: true }), { status: 200, headers: { "Content-Type": "application/json" } }));
    vi.stubGlobal("fetch", fetchMock);
    const result = await apiRequest<{ ok: boolean }>("/auth/me");
    expect(result.ok).toBe(true);
    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
    expect(init.headers).not.toHaveProperty("X-CSRFToken");
    expect(init.credentials).toBe("same-origin");
  });

  it("initialises CSRF via /auth/csrf and sends the cookie value on unsafe requests", async () => {
    const doc = installDocument();
    const seen: Array<{ url: string; headers: Record<string, string> }> = [];
    const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
      seen.push({ url: String(url), headers: (init?.headers ?? {}) as Record<string, string> });
      if (String(url).includes("/auth/csrf")) {
        doc.cookie = "csrftoken=test-csrf-value";
        return new Response(null, { status: 204 });
      }
      return new Response(JSON.stringify({ detail: "done" }), { status: 200, headers: { "Content-Type": "application/json" } });
    });
    vi.stubGlobal("fetch", fetchMock);
    await apiRequest("/auth/login", { method: "POST", body: { email: "a@example.test", password: "secret-password" } });
    expect(seen[0].url).toContain("/api/v1/auth/csrf");
    expect(seen[1].headers["X-CSRFToken"]).toBe("test-csrf-value");
  });

  it("ensureCsrfToken is a no-op when the cookie already exists", async () => {
    installDocument("csrftoken=already-present");
    const fetchMock = vi.fn(async () => new Response(null, { status: 204 }));
    vi.stubGlobal("fetch", fetchMock);
    await ensureCsrfToken();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("normalises DRF field errors", async () => {
    installDocument("csrftoken=x");
    vi.stubGlobal("fetch", vi.fn(async () => new Response(JSON.stringify({ email: ["An account with this email already exists."] }), { status: 400, headers: { "Content-Type": "application/json" } })));
    const err = await apiRequest("/auth/register", { method: "POST", body: {} }).catch((e: unknown) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect((err as ApiError).status).toBe(400);
    expect((err as ApiError).fieldMessage("email")).toBe("An account with this email already exists.");
  });

  it("maps 204 responses to undefined", async () => {
    installDocument("csrftoken=x");
    vi.stubGlobal("fetch", vi.fn(async () => new Response(null, { status: 204 })));
    await expect(apiRequest("/auth/logout", { method: "POST" })).resolves.toBeUndefined();
  });

  it("converts network failures to ApiError with status 0", async () => {
    installDocument("csrftoken=x");
    vi.stubGlobal("fetch", vi.fn(async () => { throw new TypeError("offline"); }));
    const err = await apiRequest("/auth/me").catch((e: unknown) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect((err as ApiError).status).toBe(0);
  });
});
