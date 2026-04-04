import { loginResponseSchema } from '../schemas/auth'

/** Default when `VITE_API_BASE_URL` is unset; use the same host as the Vite URL (e.g. both `localhost`). */
const defaultBase = 'http://localhost:8000'

export function apiBaseUrl(): string {
  const raw = import.meta.env.VITE_API_BASE_URL?.trim()
  return (raw && raw.length > 0 ? raw : defaultBase).replace(/\/$/, '')
}

let accessToken: string | null = null

/** In-memory access token (not localStorage). Synced by AuthProvider after login/refresh/logout. */
export function setAccessToken(token: string | null): void {
  accessToken = token
}

export function getAccessToken(): string | null {
  return accessToken
}

function authPathNoRefreshRetry(path: string): boolean {
  return /\/api\/v1\/auth\/(login|register|refresh|logout)\/?(\?.*)?$/.test(path)
}

/**
 * Fetch against the API: sends cookies on all requests; attaches Bearer access when set.
 * On 401 (except auth endpoints), attempts one refresh via cookie, then retries the request once.
 */
export async function apiFetch(
  path: string,
  init?: RequestInit & { _retry?: boolean },
): Promise<Response> {
  const base = apiBaseUrl()
  const normalized = path.startsWith('/') ? path : `/${path}`
  const url = `${base}${normalized}`
  const headers = new Headers(init?.headers)
  if (accessToken) {
    headers.set('Authorization', `Bearer ${accessToken}`)
  }
  const res = await fetch(url, {
    ...init,
    headers,
    credentials: 'include',
  })
  if (
    res.status === 401 &&
    !init?._retry &&
    !authPathNoRefreshRetry(normalized)
  ) {
    const refreshed = await refreshAccess()
    if (refreshed) {
      return apiFetch(path, { ...init, _retry: true })
    }
  }
  return res
}

let refreshBootstrapInFlight: Promise<void> | null = null

/** Single in-flight refresh for app init (avoids double StrictMode refresh invalidating the cookie). */
export function bootstrapSessionRefresh(): Promise<void> {
  if (!refreshBootstrapInFlight) {
    refreshBootstrapInFlight = refreshAccess().then(() => {
      /* result ignored; token set inside refreshAccess */
    })
  }
  return refreshBootstrapInFlight
}

export async function refreshAccess(): Promise<boolean> {
  const base = apiBaseUrl()
  const res = await fetch(`${base}/api/v1/auth/refresh/`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: '{}',
  })
  if (!res.ok) {
    return false
  }
  const json: unknown = await res.json()
  const parsed = loginResponseSchema.safeParse(json)
  if (!parsed.success) {
    return false
  }
  setAccessToken(parsed.data.access)
  return true
}
