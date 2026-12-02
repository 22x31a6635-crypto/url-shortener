import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, apiUrl } from "../api/client.js";
import { Breakdown, ClicksChart } from "../components/Charts.jsx";
import QrModal from "../components/QrModal.jsx";
import { ErrorBox, Spinner, Stat, StatusBadge } from "../components/ui.jsx";
import { copyText, formatDate, isoToLocalInput, localInputToIso } from "../lib/format.js";

export default function LinkDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [link, setLink] = useState(null);
  const [stats, setStats] = useState(null);
  const [days, setDays] = useState(30);
  const [error, setError] = useState("");
  const [saved, setSaved] = useState("");
  const [showQr, setShowQr] = useState(false);
  const [form, setForm] = useState({ title: "", original_url: "", expires: "" });

  const load = useCallback(async () => {
    try {
      const [l, s] = await Promise.all([api(`/api/links/${id}`), api(`/api/links/${id}/analytics?days=${days}`)]);
      setLink(l);
      setStats(s);
      setForm({ title: l.title, original_url: l.original_url, expires: isoToLocalInput(l.expires_at) });
    } catch (err) {
      setError(err.message);
    }
  }, [id, days]);

  useEffect(() => { load(); }, [load]);

  async function save(e) {
    e.preventDefault();
    setError(""); setSaved("");
    try {
      const updated = await api(`/api/links/${id}`, {
        method: "PATCH",
        body: { title: form.title, original_url: form.original_url, expires_at: localInputToIso(form.expires) },
      });
      setLink(updated);
      setSaved("Saved");
    } catch (err) { setError(err.message); }
  }

  if (error && !link) return <div className="space-y-3"><ErrorBox message={error} /><Link to="/links" className="text-indigo-600 underline">Back to links</Link></div>;
  if (!link || !stats) return <Spinner />;

  return (
    <div className="space-y-6">
      <div>
        <Link to="/links" className="text-sm text-indigo-600 hover:underline">← All links</Link>
        <div className="mt-1 flex flex-wrap items-center gap-3">
          <h1 className="text-2xl font-semibold">/{link.code}</h1>
          <StatusBadge status={link.status} />
        </div>
        <p className="break-all text-sm text-slate-500">{link.short_url} → {link.original_url}</p>
        <div className="mt-3 flex flex-wrap gap-2">
          <button className="btn-secondary btn-sm" onClick={() => copyText(link.short_url)}>Copy link</button>
          <button className="btn-secondary btn-sm" onClick={() => setShowQr(true)}>QR code</button>
          <a className="btn-secondary btn-sm" href={apiUrl(`/api/links/${id}/clicks.csv`)}>Export clicks CSV</a>
        </div>
      </div>

      <div className="flex items-center gap-2 text-sm">
        <label htmlFor="range">Time range</label>
        <select id="range" className="input w-auto" value={days} onChange={(e) => setDays(Number(e.target.value))}>
          <option value={7}>Last 7 days</option>
          <option value={30}>Last 30 days</option>
          <option value={90}>Last 90 days</option>
          <option value={365}>Last year</option>
        </select>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Stat label="All-time clicks" value={stats.total_clicks} />
        <Stat label={`Clicks, last ${days} days`} value={stats.clicks_in_range} />
        <Stat label="Unique visitors" value={stats.unique_visitors} hint="Counted once per day, no IP stored" />
      </div>

      <ClicksChart daily={stats.daily} monthly={stats.monthly} title="Click trend" />

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        <Breakdown title="Devices" rows={stats.devices} />
        <Breakdown title="Browsers" rows={stats.browsers} />
        <Breakdown title="Operating systems" rows={stats.operating_systems} />
        <Breakdown title="Countries" rows={stats.countries} />
        <Breakdown title="Referrers" rows={stats.referrers} />
      </div>

      <form onSubmit={save} className="card space-y-3">
        <h2 className="font-semibold">Edit link</h2>
        <div className="grid gap-3 sm:grid-cols-2">
          <div>
            <label className="label" htmlFor="t">Title</label>
            <input id="t" className="input" value={form.title} maxLength={120} onChange={(e) => setForm({ ...form, title: e.target.value })} />
          </div>
          <div>
            <label className="label" htmlFor="x">Expires at (leave empty for never)</label>
            <input id="x" type="datetime-local" className="input" value={form.expires} onChange={(e) => setForm({ ...form, expires: e.target.value })} />
          </div>
          <div className="sm:col-span-2">
            <label className="label" htmlFor="u">Destination URL</label>
            <input id="u" className="input" value={form.original_url} onChange={(e) => setForm({ ...form, original_url: e.target.value })} required />
          </div>
        </div>
        <ErrorBox message={error} />
        {saved && <p className="text-sm text-emerald-700" role="status">{saved}</p>}
        <div className="flex gap-2">
          <button className="btn-primary">Save changes</button>
          <button type="button" className="btn-danger" onClick={async () => {
            if (!window.confirm("Delete this link and all its click history?")) return;
            await api(`/api/links/${id}`, { method: "DELETE" });
            navigate("/links");
          }}>Delete link</button>
        </div>
        <p className="text-xs text-slate-400">Created {formatDate(link.created_at)}</p>
      </form>
      {showQr && <QrModal link={link} onClose={() => setShowQr(false)} />}
    </div>
  );
}
