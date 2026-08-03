import React, { useEffect, useMemo, useState } from "react";
import { apiGet, apiLogin, TokenResponse } from "./api";

type Me = { id: number; name: string; email: string; role: string; school_id: number | null };
type School = {
  id: number;
  name: string;
  city: string | null;
  board_type: string | null;
  timezone: string;
  send_time: string;
  lead_days: number;
  status: string;
};

const AUTH_STORAGE_KEY = "edcoach.auth";

function readStoredTokens(): TokenResponse | null {
  try {
    const raw = localStorage.getItem(AUTH_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as TokenResponse;
    if (!parsed?.access_token) return null;
    return parsed;
  } catch {
    return null;
  }
}

function Card(props: { title: string; children: React.ReactNode }) {
  return (
    <div className="rounded-xl border bg-white p-4 shadow-sm">
      <div className="text-sm font-semibold text-slate-700">{props.title}</div>
      <div className="mt-2 text-sm text-slate-900">{props.children}</div>
    </div>
  );
}

export default function App() {
  const [email, setEmail] = useState("admin@example.com");
  const [password, setPassword] = useState("admin");
  const [tokens, setTokens] = useState<TokenResponse | null>(() => readStoredTokens());
  const [me, setMe] = useState<Me | null>(null);
  const [schools, setSchools] = useState<School[]>([]);
  const [loginError, setLoginError] = useState<string | null>(null);
  const access = tokens?.access_token ?? "";

  const isAuthed = useMemo(() => Boolean(tokens?.access_token), [tokens]);

  useEffect(() => {
    if (!tokens?.access_token) {
      localStorage.removeItem(AUTH_STORAGE_KEY);
      return;
    }
    localStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify(tokens));
  }, [tokens]);

  useEffect(() => {
    if (!isAuthed) return;
    apiGet<Me>("/api/auth/me", access)
      .then(setMe)
      .catch(() => {
        setMe(null);
        setTokens(null);
      });
    apiGet<School[]>("/api/schools", access).then(setSchools).catch(() => setSchools([]));
  }, [isAuthed, access]);

  async function onLogin(e: React.FormEvent) {
    e.preventDefault();
    setLoginError(null);
    try {
      const t = await apiLogin(email, password);
      setTokens(t);
    } catch {
      setLoginError("Login failed");
    }
  }

  function onLogout() {
    setTokens(null);
    setMe(null);
    setSchools([]);
  }

  return (
    <div className="min-h-screen">
      <div className="border-b bg-white">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-3">
          <div className="text-lg font-bold">EdCoach+</div>
          <div className="flex items-center gap-3 text-xs text-slate-600">
            <span>{me ? `${me.name} (${me.role})` : "Not signed in"}</span>
            {isAuthed && (
              <button
                type="button"
                onClick={onLogout}
                className="rounded-lg border px-2 py-1 font-medium text-slate-700 hover:bg-slate-50"
              >
                Log out
              </button>
            )}
          </div>
        </div>
      </div>

      <div className="mx-auto max-w-5xl px-4 py-6">
        {!isAuthed ? (
          <div className="mx-auto max-w-md rounded-2xl border bg-white p-6 shadow-sm">
            <div className="text-base font-semibold">Sign in</div>
            <div className="mt-1 text-sm text-slate-600">MVP scaffold login (replace with invitation + reset flow).</div>
            <form onSubmit={onLogin} className="mt-4 space-y-3">
              <label className="block">
                <div className="text-xs font-medium text-slate-700">Email</div>
                <input
                  className="mt-1 w-full rounded-lg border px-3 py-2 text-sm"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                />
              </label>
              <label className="block">
                <div className="text-xs font-medium text-slate-700">Password</div>
                <input
                  className="mt-1 w-full rounded-lg border px-3 py-2 text-sm"
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
              </label>
              {loginError && <div className="text-sm text-red-600">{loginError}</div>}
              <button className="w-full rounded-lg bg-slate-900 px-3 py-2 text-sm font-semibold text-white hover:bg-slate-800">
                Login
              </button>
            </form>
          </div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            <Card title="Schools">
              <div className="text-xs text-slate-600">From `/api/schools`</div>
              <ul className="mt-2 space-y-1">
                {schools.map((s) => (
                  <li key={s.id} className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2">
                    <span className="font-medium">{s.name}</span>
                    <span className="text-xs text-slate-600">{s.status}</span>
                  </li>
                ))}
                {schools.length === 0 && <li className="text-sm text-slate-600">No schools yet.</li>}
              </ul>
            </Card>
            <Card title="Next pages (to build)">
              <ul className="list-disc pl-5 text-sm text-slate-700">
                <li>Curriculum CSV upload + validation</li>
                <li>Topic-to-content linking + Content Missing banner</li>
                <li>MCQ authoring with WhatsApp list limits enforced</li>
                <li>Delivery health + engagement analytics rollups</li>
              </ul>
            </Card>
          </div>
        )}
      </div>
    </div>
  );
}
