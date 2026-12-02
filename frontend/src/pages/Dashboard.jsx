import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client.js";
import { Breakdown, ClicksChart } from "../components/Charts.jsx";
import CreateLinkForm from "../components/CreateLinkForm.jsx";
import { ErrorBox, Spinner, Stat } from "../components/ui.jsx";
import { formatDate, shortHost } from "../lib/format.js";

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [expiring, setExpiring] = useState([]);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      const [overview, soon] = await Promise.all([api("/api/analytics/overview"), api("/api/links/expiring?days=7")]);
      setData(overview);
      setExpiring(soon);
    } catch (err) {
      setError(err.message);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  if (error) return <ErrorBox message={error} />;
  if (!data) return <Spinner />;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Dashboard</h1>

      {expiring.length > 0 && (
        <div role="alert" className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900">
          <p className="font-medium">
            {expiring.length} link{expiring.length > 1 ? "s" : ""} expiring within 7 days
          </p>
          <ul className="mt-1 list-disc pl-5">
            {expiring.slice(0, 5).map((l) => (
              <li key={l.id}>
                <Link className="underline" to={`/links/${l.id}`}>/{l.code}</Link> expires {formatDate(l.expires_at)}
              </li>
            ))}
          </ul>
        </div>
      )}

      <CreateLinkForm onCreated={load} />

      <div className="grid gap-4 sm:grid-cols-3">
        <Stat label="Total links" value={data.total_links} />
        <Stat label="Total clicks" value={data.total_clicks} />
        <Stat label="Clicks, last 7 days" value={data.clicks_last_7_days} />
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <ClicksChart daily={data.daily} monthly={data.monthly} title="Clicks over time" />
        </div>
        <div className="card">
          <h3 className="mb-3 font-semibold">Most popular links</h3>
          {data.top_links.length === 0 ? (
            <p className="text-sm text-slate-500">Clicks will appear here once people use your links.</p>
          ) : (
            <ol className="space-y-3">
              {data.top_links.map((l) => (
                <li key={l.id} className="flex items-start justify-between gap-2 text-sm">
                  <Link to={`/links/${l.id}`} className="min-w-0">
                    <span className="block truncate font-medium text-indigo-700">/{l.code}</span>
                    <span className="block truncate text-xs text-slate-500">{l.title || shortHost(l.original_url)}</span>
                  </Link>
                  <span className="tabular-nums font-semibold">{l.clicks}</span>
                </li>
              ))}
            </ol>
          )}
        </div>
      </div>
    </div>
  );
}
