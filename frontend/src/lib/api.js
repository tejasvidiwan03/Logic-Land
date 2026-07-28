/**
 * Central API client for the LogicLand backend.
 *
 * Base URL resolution:
 *   - VITE_API_BASE_URL set (production build pointed at a separate API
 *     origin, e.g. CloudFront+S3 frontend / App Runner backend) -> absolute URL
 *   - unset (default) -> relative "/api/..." paths, which work automatically
 *     via the Vite dev server proxy (`npm run dev`, see vite.config.js) and
 *     via the nginx reverse proxy in the Docker image (see nginx.conf),
 *     so the frontend never needs to know the backend's real address in
 *     either of those two run modes.
 */
const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
const TOKEN_KEY = "logicland_token";

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

function url(path) {
  return `${API_BASE}${path}`;
}

function authHeaders() {
  const token = getToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

class ApiError extends Error {
  constructor(message, status, code, extra) {
    super(message);
    this.status = status;
    this.code = code;
    this.extra = extra;
  }
}

async function request(path, { method = "GET", body, headers = {} } = {}) {
  const res = await fetch(url(path), {
    method,
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(),
      ...headers,
    },
    body: body ? JSON.stringify(body) : undefined,
  });

  if (res.status === 204) return null;

  let data = null;
  try {
    data = await res.json();
  } catch {
    // no JSON body (e.g. some error responses) — fall through
  }

  if (!res.ok) {
    const err = data?.error || {};
    throw new ApiError(err.message || res.statusText || "Request failed", res.status, err.code, err);
  }
  return data;
}

/* ---------------------------- Auth ---------------------------- */

export async function register({ email, username, password }) {
  return request("/api/auth/register", { method: "POST", body: { email, username, password } });
}

export async function login({ email, password }) {
  const data = await request("/api/auth/login", { method: "POST", body: { email, password } });
  setToken(data.access_token);
  return data;
}

export async function me() {
  return request("/api/auth/me");
}

export function logout() {
  setToken(null);
}

/* ---------------------------- Games ---------------------------- */

export async function listGames({ limit = 50, offset = 0 } = {}) {
  return request(`/api/games?limit=${limit}&offset=${offset}`);
}

export async function getGame(gameId) {
  return request(`/api/games/${gameId}`);
}

export async function deleteGame(gameId) {
  return request(`/api/games/${gameId}`, { method: "DELETE" });
}

export async function listHistory({ limit = 50, offset = 0 } = {}) {
  return request(`/api/history?limit=${limit}&offset=${offset}`);
}

export async function listFavorites() {
  return request("/api/favorites");
}

export async function addFavorite(gameId) {
  return request(`/api/favorites/${gameId}`, { method: "POST" });
}

export async function removeFavorite(gameId) {
  return request(`/api/favorites/${gameId}`, { method: "DELETE" });
}

/* ------------------------ Streaming generation ------------------------ */

/**
 * Streams a game generation request. Consumes the backend's SSE-style
 * frames (`data: {...}\n\n`) over a plain fetch ReadableStream, so it
 * pairs naturally with an AbortController (unlike a native EventSource,
 * which can't do POST or be aborted the same way).
 *
 * @param {string} prompt
 * @param {object} handlers - { onThinking, onChunk, onRetry, onDone, onError }
 * @param {AbortSignal} signal
 */
export async function generateGameStream(prompt, handlers, signal) {
  const token = getToken();
  const res = await fetch(url("/api/generate-game"), {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify({ prompt }),
    signal,
  });

  if (!res.ok || !res.body) {
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      message = data?.error?.message || message;
    } catch {
      /* ignore */
    }
    throw new ApiError(message, res.status);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    let idx;
    while ((idx = buffer.indexOf("\n\n")) !== -1) {
      const frame = buffer.slice(0, idx);
      buffer = buffer.slice(idx + 2);
      if (!frame.startsWith("data: ")) continue;

      let event;
      try {
        event = JSON.parse(frame.slice(6));
      } catch {
        continue;
      }

      switch (event.type) {
        case "thinking":
          handlers.onThinking?.(event);
          break;
        case "chunk":
          handlers.onChunk?.(event.content);
          break;
        case "retry":
          handlers.onRetry?.(event);
          break;
        case "done":
          handlers.onDone?.(event);
          break;
        case "error":
          handlers.onError?.(event);
          break;
        default:
          break;
      }
    }
  }
}

export { ApiError };
