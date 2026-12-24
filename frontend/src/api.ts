export const API_BASE: string = ((import.meta.env.VITE_API_BASE_URL as string | undefined) || "/api/v1").replace(/\/$/, "");
export const API_ORIGIN: string = /^https?:\/\//i.test(API_BASE) ? new URL(API_BASE).origin : "";

const TOKEN_KEY = "sf3d_token";

export function getToken(): string | null {
  try { return localStorage.getItem(TOKEN_KEY); } catch { return null; }
}
export function setToken(token: string | null): void {
  try { if (token) localStorage.setItem(TOKEN_KEY, token); else localStorage.removeItem(TOKEN_KEY); } catch { /* private mode */ }
}

/** Return the URL only if it is an absolute http(s) link. Blocks javascript:, data: and other schemes. */
export function safeHttpUrl(url: string | null | undefined): string {
  if (!url) return "";
  const value = url.trim();
  if (!value || /[\u0000-\u0020\u007f]/.test(value)) return "";
  if (!/^https?:\/\//i.test(value)) return "";
  try {
    const parsed = new URL(value);
    if (parsed.protocol !== "http:" && parsed.protocol !== "https:") return "";
    return parsed.href;
  } catch {
    return "";
  }
}

/** Resolve an asset path from the app. Only http(s), local blob, raster data URLs and same-origin paths are allowed. */
export function staticUrl(path: string | null | undefined): string {
  if (!path) return "";
  const value = path.trim();
  if (!value) return "";
  if (/^https?:\/\//i.test(value)) return safeHttpUrl(value);
  if (/^blob:/i.test(value)) return value;
  if (/^data:image\/(png|jpe?g|webp|gif);base64,[a-z0-9+/=]+$/i.test(value)) return value;
  if ((value.startsWith("/api/") || value.startsWith("/static/")) && API_ORIGIN) return API_ORIGIN + value;
  if (value.startsWith("/") && !value.startsWith("//") && !value.includes("\\")) return value;
  return "";
}

export class ApiError extends Error {
  status: number;
  code: string;
  detail: unknown;
  constructor(status: number, code: string, message: string, detail?: unknown) {
    super(message);
    this.status = status;
    this.code = code;
    this.detail = detail;
  }
}

type Opts = Omit<RequestInit, "body"> & { body?: unknown; token?: string | null; raw?: boolean };

async function request<T>(path: string, opts: Opts = {}): Promise<T> {
  const { body, token, raw, headers: extraHeaders, ...rest } = opts;
  const headers: Record<string, string> = { Accept: "application/json", ...(extraHeaders as Record<string, string> | undefined) };
  const authToken = token === undefined ? getToken() : token;
  if (authToken) headers.Authorization = `Bearer ${authToken}`;
  let finalBody: BodyInit | undefined;
  if (body instanceof FormData) {
    finalBody = body;
  } else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    finalBody = JSON.stringify(body);
  }
  let res: Response;
  try {
    res = await fetch(API_BASE + path, { ...rest, headers, body: finalBody });
  } catch {
    throw new ApiError(0, "NETWORK_ERROR", "Cannot reach the server. Check your connection and try again.");
  }
  if (raw) {
    if (!res.ok) throw await parseError(res);
    return (await res.blob()) as unknown as T;
  }
  const text = await res.text();
  let data: unknown = null;
  if (text) { try { data = JSON.parse(text); } catch { data = text; } }
  if (!res.ok) throw toError(res.status, data);
  return data as T;
}

function toError(status: number, data: unknown): ApiError {
  const d = (data as { detail?: unknown } | null)?.detail;
  if (d && typeof d === "object" && !Array.isArray(d)) {
    const obj = d as { code?: string; message?: string };
    return new ApiError(status, obj.code || "ERROR", obj.message || "Request failed.", data);
  }
  if (typeof d === "string") return new ApiError(status, "ERROR", d, data);
  if (Array.isArray(d) && d.length) return new ApiError(status, "VALIDATION_ERROR", String((d[0] as { msg?: string }).msg || "Invalid input"), data);
  return new ApiError(status, "ERROR", `Request failed (${status}).`, data);
}

async function parseError(res: Response): Promise<ApiError> {
  let data: unknown = null;
  try { data = await res.json(); } catch { /* ignore */ }
  return toError(res.status, data);
}

export const api = {
  get: <T>(path: string, opts?: Opts) => request<T>(path, { ...opts, method: "GET" }),
  post: <T>(path: string, body?: unknown, opts?: Opts) => request<T>(path, { ...opts, method: "POST", body }),
  put: <T>(path: string, body?: unknown, opts?: Opts) => request<T>(path, { ...opts, method: "PUT", body }),
  patch: <T>(path: string, body?: unknown, opts?: Opts) => request<T>(path, { ...opts, method: "PATCH", body }),
  delete: <T>(path: string, body?: unknown, opts?: Opts) => request<T>(path, { ...opts, method: "DELETE", body }),
  blob: (path: string, opts?: Opts) => request<Blob>(path, { ...opts, raw: true }),
};

export function saveBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
}

export function errorMessage(err: unknown): { code: string; message: string; status: number } {
  if (err instanceof ApiError) return { code: err.code, message: err.message, status: err.status };
  return { code: "UNKNOWN", message: err instanceof Error ? err.message : "Unexpected error.", status: 0 };
}
