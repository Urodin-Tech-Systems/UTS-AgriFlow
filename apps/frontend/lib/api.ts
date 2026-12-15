/**
 * Centralised same-origin API client for the Django backend.
 *
 * Architecture (see docs/design/DESIGN-SYSTEM.md and LOCAL-SETUP.md):
 * - Browser code only ever calls same-origin `/api/v1/...` paths.
 * - In development, Next.js rewrites proxy those paths to Django; in
 *   production a reverse proxy in front of the deployment must do the same.
 * - Authentication is the Django session cookie (HttpOnly). This client
 *   never reads, stores, or sends bearer tokens, and browser storage is
 *   never used for credentials.
 * - Unsafe methods send the `csrftoken` cookie value as `X-CSRFToken`,
 *   initializing it via `GET /api/v1/auth/csrf` when absent.
 */

import type { FieldErrors } from "./types";

const API_BASE = "/api/v1";
const CSRF_COOKIE = "csrftoken";
const CSRF_HEADER = "X-CSRFToken";
const UNSAFE_METHODS = new Set(["POST", "PUT", "PATCH", "DELETE"]);

export class ApiError extends Error {
  readonly status: number;
  readonly fieldErrors: FieldErrors;
  readonly detail: string;

  constructor(status: number, detail: string, fieldErrors: FieldErrors = {}) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
    this.fieldErrors = fieldErrors;
  }

  /** First server message for a field, if present. */
  fieldMessage(field: string): string | undefined {
    return this.fieldErrors[field]?.[0];
  }
}

export function readCookie(name: string): string | undefined {
  if (typeof document === "undefined") return undefined;
  const prefix = `${name}=`;
  for (const part of document.cookie.split(";")) {
    const trimmed = part.trim();
    if (trimmed.startsWith(prefix)) {
      return decodeURIComponent(trimmed.slice(prefix.length));
    }
  }
  return undefined;
}

let csrfInitPromise: Promise<void> | null = null;

/** Ensure the csrftoken cookie exists, initializing it via the backend once. */
export function ensureCsrfToken(): Promise<void> {
  if (readCookie(CSRF_COOKIE)) return Promise.resolve();
  csrfInitPromise ??= fetch(`${API_BASE}/auth/csrf`, {
    method: "GET",
    credentials: "same-origin",
  })
    .then(() => undefined)
    .finally(() => {
      csrfInitPromise = null;
    });
  return csrfInitPromise;
}

function flattenFieldErrors(data: unknown): FieldErrors {
  if (!data || typeof data !== "object" || Array.isArray(data)) return {};
  const out: FieldErrors = {};
  for (const [key, value] of Object.entries(data as Record<string, unknown>)) {
    if (key === "detail") continue;
    if (Array.isArray(value)) {
      out[key] = value.map((v) => String(v));
    } else if (typeof value === "string") {
      out[key] = [value];
    } else if (value && typeof value === "object") {
      out[key] = [JSON.stringify(value)];
    }
  }
  return out;
}

function detailFrom(data: unknown, status: number): string {
  if (data && typeof data === "object" && "detail" in data) {
    const detail = (data as { detail: unknown }).detail;
    if (typeof detail === "string" && detail) return detail;
  }
  const fieldErrors = flattenFieldErrors(data);
  const first = Object.values(fieldErrors)[0]?.[0];
  if (first) return first;
  if (status === 401 || status === 403) return "Your session has expired or you do not have access. Please sign in again.";
  if (status === 404) return "The requested resource was not found.";
  if (status >= 500) return "A server error occurred. Please try again shortly.";
  return "The request could not be completed.";
}

export interface ApiRequestOptions {
  method?: string;
  body?: unknown;
  headers?: Record<string, string>;
}

export async function apiRequest<T>(path: string, options: ApiRequestOptions = {}): Promise<T> {
  const method = (options.method ?? "GET").toUpperCase();
  const headers: Record<string, string> = { ...(options.headers ?? {}) };

  if (UNSAFE_METHODS.has(method)) {
    await ensureCsrfToken();
    const csrf = readCookie(CSRF_COOKIE);
    if (csrf) headers[CSRF_HEADER] = csrf;
  }

  let body: string | undefined;
  if (options.body !== undefined) {
    headers["Content-Type"] = headers["Content-Type"] ?? "application/json";
    body = JSON.stringify(options.body);
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      headers,
      body,
      credentials: "same-origin",
    });
  } catch {
    throw new ApiError(0, "Network error. Check your connection and try again.");
  }

  if (response.status === 204) return undefined as T;

  const text = await response.text();
  let data: unknown = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = null;
    }
  }

  if (!response.ok) {
    throw new ApiError(response.status, detailFrom(data, response.status), flattenFieldErrors(data));
  }
  return data as T;
}

export const api = {
  get: <T>(path: string) => apiRequest<T>(path, { method: "GET" }),
  post: <T>(path: string, body?: unknown) => apiRequest<T>(path, { method: "POST", body }),
  patch: <T>(path: string, body?: unknown) => apiRequest<T>(path, { method: "PATCH", body }),
  delete: <T>(path: string) => apiRequest<T>(path, { method: "DELETE" }),
};
