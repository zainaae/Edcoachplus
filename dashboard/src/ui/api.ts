export type TokenResponse = {
  access_token: string;
  refresh_token: string;
  token_type: "bearer";
};

type ApiSuccess<T> = {
  success: true;
  data: T;
  meta?: {
    page: number;
    page_size: number;
    total: number;
  };
};

type ApiError = {
  success: false;
  error: string;
  code?: string;
  request_id?: string;
};

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://localhost:8001";

export function getAccessToken(): string | null {
  return localStorage.getItem("edcoach.access_token");
}

export function setAccessToken(token: string) {
  localStorage.setItem("edcoach.access_token", token);
}

export function clearAuth() {
  localStorage.removeItem("edcoach.access_token");
  localStorage.removeItem("edcoach.refresh_token");
}

export async function login(email: string, password: string): Promise<TokenResponse> {
  const body = new URLSearchParams();
  body.set("username", email);
  body.set("password", password);

  const res = await fetch(`${API_BASE}/api/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body,
  });

  const payload = (await res.json()) as ApiSuccess<TokenResponse> | ApiError;
  if (!res.ok || !payload.success) {
    throw new Error(payload.success ? "Login failed" : payload.error);
  }
  return payload.data;
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const token = getAccessToken();
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      ...(init?.headers ?? {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  });

  const payload = (await res.json()) as ApiSuccess<T> | ApiError;
  if (!res.ok || !payload.success) {
    const message = payload.success ? `${res.status} ${res.statusText}` : payload.error;
    throw new Error(message);
  }
  return payload.data;
}

export async function logout(): Promise<void> {
  const token = getAccessToken();
  if (!token) return;
  await fetch(`${API_BASE}/api/auth/logout`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
  });
}

