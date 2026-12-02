import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, apiUrl } from "../api/client.js";
import QrModal from "../components/QrModal.jsx";
import { Empty, ErrorBox, Spinner, StatusBadge } from "../components/ui.jsx";
import { copyText, formatDate, shortHost } from "../lib/format.js";

const PAGE_SIZE = 10;

export default function Links() {
  const [search, setSearch] = useState("");
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("all");
  const [sort, setSort] = useState("newest");
  const [page, setPage] = useState(1);
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [qr, setQr] = useState(null);
  const [copiedId, setCopiedId] = useState(null);

  // Wait 300 ms after typing stops before searching.
  useEffect(() => {
    const t = setTimeout(() => { setQuery(search); setPage(1); }, 300);
    return () => clearTimeout(t);
  }, [search]);

  const load = useCallback(async () => {
    const params = new URLSearchParams({ search: query, status, sort, page, page_size: PAGE_SIZE });
    try {
      setData(await api(`/api/links?${params}`));
      setError("");
    } catch (err) {
      setError(err.message);
    }
  }, [query, status, sort, page]);

  useEffect(() => { load(); }, [load]);

  async function copy(link) {
    if (await copyText(link.short_url)) {
      setCopiedId(link.id);
      setTimeout(() => setCopiedId(null), 1500);
    }
  }

  async function toggle(link) {
    try {
      await api(`/api/links/${link.id}`, { method: "PATCH", body: { is_active: !link.is_active } });
      load();
    } catch (err) { setError(err.message); }
  }

  async function remove(link) {
    if (!window.confirm(`Delete /${link.code}? Its click history will be deleted too. This cannot be undone.`)) return;
    try {
      await api(`/api/links/${link.id}`, { method: "DELETE" });
      load();
    } catch (err) { setError(err.message); }
  }

  const pages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-2xl font-semibold">My links</h1>
        <a className="btn-secondary btn-sm" href={apiUrl("/api/links/export.csv")}>Export CSV</a>
      </div>

      <div className="card grid gap-3 sm:grid-cols-4">
        <div className="sm:col-span-2">
          <label className="label" htmlFor="search">Search</label>
          <input id="search" className="input" placeholder="Code, title or URL" value={search}
                 onChange={(e) => setSearch(e.target.value)} />
        </div>
        <div>
          <label className="label" htmlFor="status">Status</label>
          <select id="status" className="input" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
            <option value="all">All</option>
            <option value="active">Active</option>
            <option value="expired">Expired</option>
            <option value="disabled">Disabled</option>
          </select>
        </div>
        <div>
          <label className="label" htmlFor="sort">Sort by</label>
          <select id="sort" className="input" value={sort} onChange={(e) => { setSort(e.target.value); setPage(1); }}>
            <option value="newest">Newest</option>
            <option value="oldest">Oldest</option>
            <option value="clicks">Most clicks</option>
          </select>
        </div>
      </div>

      <ErrorBox message={error} />
      {!data ? <Spinner /> : data.items.length === 0 ? (
        <div className="card"><Empty>No links found. Create one from the dashboard.</Empty></div>
      ) : (
        <ul className="space-y-3">
          {data.items.map((l) => (
            <li key={l.id} className="card flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <a href={l.short_url} target="_blank" rel="noreferrer" className="font-semibold text-indigo-700 hover:underline">
                    {l.short_url.replace(/^https?:\/\//, "")}
                  </a>
                  <StatusBadge status={l.status} />
                </div>
                <p className="truncate text-sm text-slate-600" title={l.original_url}>
                  {l.title ? `${l.title} · ` : ""}{shortHost(l.original_url)}
                </p>
                <p className="text-xs text-slate-400">
                  Created {formatDate(l.created_at)}{l.expires_at ? ` · Expires ${formatDate(l.expires_at)}` : ""}
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <span className="mr-2 text-sm"><b className="tabular-nums">{l.clicks}</b> clicks</span>
                <button className="btn-secondary btn-sm" onClick={() => copy(l)}>{copiedId === l.id ? "Copied ✓" : "Copy"}</button>
                <button className="btn-secondary btn-sm" onClick={() => setQr(l)}>QR</button>
                <Link className="btn-secondary btn-sm" to={`/links/${l.id}`}>Analytics</Link>
                <button className="btn-secondary btn-sm" onClick={() => toggle(l)}>{l.is_active ? "Disable" : "Enable"}</button>
                <button className="btn-danger btn-sm" onClick={() => remove(l)}>Delete</button>
              </div>
            </li>
          ))}
        </ul>
      )}

      {data && data.total > PAGE_SIZE && (
        <div className="flex items-center justify-center gap-3 text-sm">
          <button className="btn-secondary btn-sm" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
          <span>Page {page} of {pages}</span>
          <button className="btn-secondary btn-sm" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</button>
        </div>
      )}
      {qr && <QrModal link={qr} onClose={() => setQr(null)} />}
    </div>
  );
}
