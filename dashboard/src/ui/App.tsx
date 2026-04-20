import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { apiFetch, clearAuth, getAccessToken, login, logout, setAccessToken } from "./api";

type School = {
  id: number;
  name: string;
  city?: string | null;
  board_type?: string | null;
  timezone: string;
  send_time: string;
  lead_days: number;
  status: string;
};

export function App() {
  const [email, setEmail] = useState("admin@example.com");
  const [password, setPassword] = useState("admin123");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const authed = Boolean(getAccessToken());

  const schoolsQuery = useQuery({
    queryKey: ["schools"],
    queryFn: () => apiFetch<School[]>("/api/schools"),
    enabled: authed,
    retry: false,
  });

  async function onLogin(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setIsSubmitting(true);
    try {
      const t = await login(email, password);
      setAccessToken(t.access_token);
      localStorage.setItem("edcoach.refresh_token", t.refresh_token);
      window.location.reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Invalid email or password.");
    } finally {
      setIsSubmitting(false);
    }
  }

  async function onLogout() {
    await logout();
    clearAuth();
    window.location.reload();
  }

  if (!getAccessToken()) {
    return (
      <div className="min-h-screen flex items-center justify-center p-6">
        <div className="w-full max-w-md rounded-2xl border bg-white p-6 shadow-sm">
          <div className="mb-6">
            <h1 className="text-xl font-semibold">EdCoach+ Dashboard</h1>
            <p className="text-sm text-slate-600">Sign in to manage schools and curricula.</p>
          </div>

          <form onSubmit={onLogin} className="space-y-4">
            <label className="block" htmlFor="email-input">
              <div className="text-sm font-medium">Email</div>
              <input
                id="email-input"
                className="mt-1 w-full rounded-lg border px-3 py-2 outline-none focus:ring-2 focus:ring-slate-200"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                autoComplete="username"
                required
              />
            </label>

            <label className="block" htmlFor="password-input">
              <div className="text-sm font-medium">Password</div>
              <input
                id="password-input"
                className="mt-1 w-full rounded-lg border px-3 py-2 outline-none focus:ring-2 focus:ring-slate-200"
                value={password}
                type="password"
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="current-password"
                required
              />
            </label>

            {error ? <div className="text-sm text-red-600">{error}</div> : null}

            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full rounded-lg bg-slate-900 px-4 py-2 text-white hover:bg-slate-800"
            >
              {isSubmitting ? "Signing in..." : "Sign in"}
            </button>
          </form>

          <div className="mt-4 text-xs text-slate-500">
            This scaffold expects a seeded super-admin at <span className="font-mono">admin@example.com</span>.
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen">
      <header className="border-b bg-white">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-6 py-4">
          <div>
            <div className="text-sm text-slate-500">EdCoach+</div>
            <div className="text-lg font-semibold">Super-admin</div>
          </div>
          <button onClick={onLogout} className="rounded-lg border px-3 py-2 text-sm hover:bg-slate-50">
            Log out
          </button>
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-6 py-6">
        <div className="mb-4 flex items-end justify-between">
          <div>
            <h2 className="text-xl font-semibold">Schools</h2>
            <p className="text-sm text-slate-600">Network-wide overview (MVP scaffold).</p>
          </div>
        </div>

        {schoolsQuery.isLoading ? <div className="text-sm text-slate-600">Loading…</div> : null}
        {schoolsQuery.isError ? (
          <div className="rounded-xl border bg-white p-4 text-sm text-red-700">
            Could not load schools. Make sure the API is running and your user is a super-admin.{" "}
            <button className="underline" onClick={() => schoolsQuery.refetch()}>
              Retry
            </button>
          </div>
        ) : null}

        {!schoolsQuery.isLoading && !schoolsQuery.isError && schoolsQuery.data?.length === 0 ? (
          <div className="rounded-xl border bg-white p-4 text-sm text-slate-600">
            No schools found yet. Create your first school from the admin setup flow.
          </div>
        ) : null}

        {schoolsQuery.data ? (
          <div className="overflow-hidden rounded-2xl border bg-white">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-slate-700">
                <tr>
                  <th className="px-4 py-3">Name</th>
                  <th className="px-4 py-3">City</th>
                  <th className="px-4 py-3">Timezone</th>
                  <th className="px-4 py-3">Send time</th>
                  <th className="px-4 py-3">Lead days</th>
                  <th className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody>
                {schoolsQuery.data.map((s) => (
                  <tr key={s.id} className="border-t">
                    <td className="px-4 py-3 font-medium">{s.name}</td>
                    <td className="px-4 py-3">{s.city ?? "—"}</td>
                    <td className="px-4 py-3">{s.timezone}</td>
                    <td className="px-4 py-3">{s.send_time}</td>
                    <td className="px-4 py-3">{s.lead_days}</td>
                    <td className="px-4 py-3">{s.status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : null}
      </main>
    </div>
  );
}

