export type TokenResponse = { access_token: string; refresh_token: string; token_type: string };

export async function apiLogin(email: string, password: string): Promise<TokenResponse> {
  const res = await fetch("/api/auth/login", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ email, password })
  });
  if (!res.ok) throw new Error("Login failed");
  return await res.json();
}

export async function apiGet<T>(path: string, accessToken: string): Promise<T> {
  const res = await fetch(path, { headers: { Authorization: `Bearer ${accessToken}` } });
  if (!res.ok) throw new Error(`Request failed: ${res.status}`);
  return (await res.json()) as T;
}

