/**
 * Empty string = same-origin `/api/...` (use Vite dev proxy in development to avoid CORS).
 * Set `VITE_API_BASE` to a full URL (e.g. http://localhost:8000) only if you are not using the proxy.
 */
const API_BASE = import.meta.env.VITE_API_BASE ?? '';

const TOKEN_KEY = 'cognily_token';
const USER_KEY = 'cognily_user';

export function getApiBase(): string {
  return API_BASE.replace(/\/$/, '');
}

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setAuth(token: string, userJson: string): void {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, userJson);
}

export function clearAuth(): void {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

async function parseError(res: Response): Promise<string> {
  try {
    const j = (await res.json()) as { detail?: unknown };
    if (j.detail !== undefined) {
      return typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail);
    }
  } catch {
    /* ignore */
  }
  try {
    const t = await res.text();
    if (t) return t;
  } catch {
    /* ignore */
  }
  return `HTTP ${res.status}`;
}

function authHeader(): Record<string, string> {
  const t = getToken();
  return t ? { Authorization: `Bearer ${t}` } : {};
}

/** Unauthenticated auth endpoints must not send a stale Bearer token. */
function isPublicAuthPath(path: string): boolean {
  return /\/api\/auth\/(login|register-college|register-user)/.test(path);
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const url = `${getApiBase()}${path.startsWith('/') ? path : `/${path}`}`;
  const res = await fetch(url, {
    ...init,
    headers: {
      ...(isPublicAuthPath(path) ? {} : authHeader()),
      ...(init?.headers as Record<string, string>),
    },
  });

  if (res.status === 401) {
    clearAuth();
    window.dispatchEvent(new CustomEvent('cognily:auth-expired'));
    throw new Error('Session expired. Please sign in again.');
  }

  if (!res.ok) {
    throw new Error(await parseError(res));
  }

  const ct = res.headers.get('content-type') || '';
  if (ct.includes('application/json')) {
    return (await res.json()) as T;
  }
  return (await res.text()) as unknown as T;
}

export async function apiJson<T>(path: string, method: string, body?: unknown): Promise<T> {
  return apiFetch<T>(path, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
}

export async function uploadPapers(
  files: File[],
  subject = 'General',
  unit = '1'
): Promise<{ source_file_ids: number[]; questions_created: number }> {
  const form = new FormData();
  files.forEach((f) => form.append('files', f));
  form.append('subject', subject);
  form.append('unit', unit);
  const url = `${getApiBase()}/api/ingest/papers`;
  const res = await fetch(url, {
    method: 'POST',
    headers: authHeader(),
    body: form,
  });
  if (res.status === 401) {
    clearAuth();
    window.dispatchEvent(new CustomEvent('cognily:auth-expired'));
    throw new Error('Session expired. Please sign in again.');
  }
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function uploadBulkZip(
  file: File,
  subject = 'General',
  unit = '1'
): Promise<{ source_file_ids: number[]; questions_created: number }> {
  const form = new FormData();
  form.append('file', file);
  form.append('subject', subject);
  form.append('unit', unit);
  const url = `${getApiBase()}/api/ingest/papers/bulk`;
  const res = await fetch(url, {
    method: 'POST',
    headers: authHeader(),
    body: form,
  });
  if (res.status === 401) {
    clearAuth();
    window.dispatchEvent(new CustomEvent('cognily:auth-expired'));
    throw new Error('Session expired. Please sign in again.');
  }
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function downloadAuthorized(path: string): Promise<Blob> {
  const url = `${getApiBase()}${path.startsWith('/') ? path : `/${path}`}`;
  const res = await fetch(url, { headers: authHeader() });
  if (res.status === 401) {
    clearAuth();
    window.dispatchEvent(new CustomEvent('cognily:auth-expired'));
    throw new Error('Session expired. Please sign in again.');
  }
  if (!res.ok) throw new Error(await parseError(res));
  return res.blob();
}
