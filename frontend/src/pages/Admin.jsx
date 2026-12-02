import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client.js";
import { ErrorBox, Spinner, Stat, StatusBadge } from "../components/ui.jsx";
import { formatDate, shortHost } from "../lib/format.js";

export default function Admin() {
  const [stats, setStats] = useState(null);
  const [users, setUsers] = useState([]);
  const [links, setLinks] = useState(null);
  const [userSearch, setUserSearch] = useState("");
  const [linkSearch, setLinkSearch] = useState("");
  const [error, setError] = useState("");

  const loadAll = useCallback(async () => {
    try {
      const [s, u, l] = await Promise.all([
        api("/api/admin/stats"),
        api(`/api/admin/users?search=${encodeURIComponent(userSearch)}`),
        api(`/api/admin/links?search=${encodeURIComponent(linkSearch)}&page_size=20`),
      ]);
      setStats(s); setUsers(u); setLinks(l); setError("");
    } catch (err) { setError(err.message); }
  }, [userSearch, linkSearch]);

  useEffect(() => { const t = setTimeout(loadAll, 250); return () => clearTimeout(t); }, [loadAll]);

  async function act(fn) {
    try { await fn(); loadAll(); } catch (err) { setError(err.message); }
  }

  if (!stats) return error ? <ErrorBox message={error} /> : <Spinner />;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Admin dashboard</h1>
      <ErrorBox message={error} />
      <div className="grid gap-4 sm:grid-cols-4">
        <Stat label="Users" value={stats.total_users} />
        <Stat label="Links" value={stats.total_links} hint={`${stats.disabled_links} disabled`} />
        <Stat label="Total clicks" value={stats.total_clicks} />
        <Stat label="Clicks, 7 days" value={stats.clicks_last_7_days} />
      </div>

      <section className="card">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-semibold">Users</h2>
          <input className="input w-64" placeholder="Search email" aria-label="Search users" value={userSearch}
                 onChange={(e) => setUserSearch(e.target.value)} />
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="text-xs uppercase text-slate-500">
              <tr><th className="py-2">Email</th><th>Role</th><th>Links</th><th>Joined</th><th>Status</th><th /></tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id} className="border-t border-slate-100">
                  <td className="py-2">{u.email}</td>
                  <td>{u.role}</td>
                  <td>{u.link_count}</td>
                  <td>{formatDate(u.created_at)}</td>
                  <td><span className={`badge ${u.is_active ? "bg-emerald-100 text-emerald-700" : "bg-red-100 text-red-700"}`}>{u.is_active ? "active" : "blocked"}</span></td>
                  <td className="space-x-1 whitespace-nowrap py-2 text-right">
                    <button className="btn-secondary btn-sm"
                            onClick={() => act(() => api(`/api/admin/users/${u.id}`, { method: "PATCH", body: { is_active: !u.is_active } }))}>
                      {u.is_active ? "Block" : "Unblock"}
                    </button>
                    <button className="btn-secondary btn-sm"
                            onClick={() => act(() => api(`/api/admin/users/${u.id}`, { method: "PATCH", body: { role: u.role === "admin" ? "user" : "admin" } }))}>
                      {u.role === "admin" ? "Make user" : "Make admin"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="card">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-semibold">All links {links && <span className="text-sm font-normal text-slate-500">({links.total})</span>}</h2>
          <input className="input w-64" placeholder="Search code or URL" aria-label="Search links" value={linkSearch}
                 onChange={(e) => setLinkSearch(e.target.value)} />
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="text-xs uppercase text-slate-500">
              <tr><th className="py-2">Code</th><th>Destination</th><th>Clicks</th><th>Status</th><th /></tr>
            </thead>
            <tbody>
              {links?.items.map((l) => (
                <tr key={l.id} className="border-t border-slate-100">
                  <td className="py-2 font-medium">/{l.code}</td>
                  <td className="max-w-xs truncate" title={l.original_url}>{shortHost(l.original_url)}</td>
                  <td>{l.clicks}</td>
                  <td><StatusBadge status={l.status} /></td>
                  <td className="space-x-1 whitespace-nowrap py-2 text-right">
                    {l.is_active && (
                      <button className="btn-secondary btn-sm" onClick={() => act(() => api(`/api/admin/links/${l.id}/disable`, { method: "PATCH" }))}>Disable</button>
                    )}
                    <button className="btn-danger btn-sm"
                            onClick={() => window.confirm(`Delete /${l.code}?`) && act(() => api(`/api/admin/links/${l.id}`, { method: "DELETE" }))}>Delete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
