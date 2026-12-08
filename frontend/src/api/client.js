import { buildQuery } from "./query.js";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api";
const TOKEN_KEY = "propertyops.tokens";

export function getTokens() {
  try {
    return JSON.parse(localStorage.getItem(TOKEN_KEY));
  } catch {
    return null;
  }
}

export function setTokens(tokens) {
  localStorage.setItem(TOKEN_KEY, JSON.stringify(tokens));
}

export function clearTokens() {
  localStorage.removeItem(TOKEN_KEY);
}

export class ApiError extends Error {
  constructor(status, data) {
    super(messageFrom(data));
    this.status = status;
    this.data = data;
  }
}

/** Turns DRF error payloads ({detail}, {field: [msg]}) into one readable line. */
function messageFrom(data) {
  if (!data) return "The request could not be completed.";
  if (typeof data === "string") return data;
  if (data.detail) return data.detail;
  const [field, value] = Object.entries(data)[0] || [];
  if (field) {
    const text = Array.isArray(value) ? value[0] : value;
    return typeof text === "string" ? `${field}: ${text}` : "Validation failed.";
  }
  return "The request could not be completed.";
}

async function refreshAccessToken() {
  const tokens = getTokens();
  if (!tokens?.refresh) return false;
  const response = await fetch(`${API_URL}/auth/token/refresh/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh: tokens.refresh }),
  });
  if (!response.ok) {
    clearTokens();
    return false;
  }
  const data = await response.json();
  setTokens({ ...tokens, access: data.access, refresh: data.refresh ?? tokens.refresh });
  return true;
}

/**
 * Calls the PropertyOps API. Adds the bearer token, retries once after a
 * refresh when the access token has expired, and throws ApiError on failure.
 */
export async function apiFetch(path, { method = "GET", body, auth = true, retry = true } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (auth) {
    const tokens = getTokens();
    if (tokens?.access) headers.Authorization = `Bearer ${tokens.access}`;
  }

  const response = await fetch(`${API_URL}${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  });

  if (response.status === 401 && auth && retry && (await refreshAccessToken())) {
    return apiFetch(path, { method, body, auth, retry: false });
  }
  if (response.status === 204) return null;

  const data = await response.json().catch(() => null);
  if (!response.ok) throw new ApiError(response.status, data);
  return data;
}

export const api = {
  get: (path) => apiFetch(path),
  list: (path, params) => apiFetch(`${path}${buildQuery(params)}`),
  post: (path, body) => apiFetch(path, { method: "POST", body }),
  patch: (path, body) => apiFetch(path, { method: "PATCH", body }),
  remove: (path) => apiFetch(path, { method: "DELETE" }),
};
