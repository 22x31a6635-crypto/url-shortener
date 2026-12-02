// Small wrapper around fetch(). Cookies are sent automatically (credentials: "include").
const BASE = import.meta.env.VITE_API_URL || "";

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

// FastAPI returns errors as {detail: "text"} or {detail: [{msg, loc}, ...]}
function errorMessage(body, status) {
  if (!body || !body.detail) return `Request failed (${status})`;
  if (typeof body.detail === "string") return body.detail;
  if (Array.isArray(body.detail)) {
    return body.detail.map((d) => (d.msg || "").replace(/^Value error, /, "")).join(". ");
  }
  return `Request failed (${status})`;
}

export async function api(path, { method = "GET", body } = {}) {
  let res;
  try {
    res = await fetch(`${BASE}${path}`, {
      method,
      credentials: "include",
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError("Cannot reach the server. Check your connection.", 0);
  }
  if (res.status === 204) return null;
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    if (res.status === 429) throw new ApiError("Too many requests. Please wait a moment.", 429);
    throw new ApiError(errorMessage(data, res.status), res.status);
  }
  return data;
}

export const apiUrl = (path) => `${BASE}${path}`;
