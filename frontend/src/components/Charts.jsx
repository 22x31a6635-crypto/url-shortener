import { useState } from "react";
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

const COLOR = "#4f46e5";

export function ClicksChart({ daily, monthly, title = "Clicks" }) {
  const [mode, setMode] = useState("daily");
  const data = mode === "daily" ? daily : monthly;
  const xKey = mode === "daily" ? "date" : "month";
  const empty = !data || data.every((d) => d.clicks === 0);
  return (
    <div className="card">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="font-semibold">{title}</h3>
        <div className="inline-flex rounded-lg border border-slate-300 p-0.5 text-xs" role="group" aria-label="Chart range">
          {["daily", "monthly"].map((m) => (
            <button
              key={m}
              onClick={() => setMode(m)}
              aria-pressed={mode === m}
              className={`rounded-md px-3 py-1 capitalize ${mode === m ? "bg-indigo-600 text-white" : "text-slate-600"}`}
            >
              {m}
            </button>
          ))}
        </div>
      </div>
      {empty ? (
        <p className="py-16 text-center text-sm text-slate-500">No clicks in this period yet.</p>
      ) : (
        <div className="h-64" role="img" aria-label={`${mode} clicks chart`}>
          <ResponsiveContainer width="100%" height="100%">
            {mode === "daily" ? (
              <LineChart data={data} margin={{ top: 5, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey={xKey} tick={{ fontSize: 11 }} tickFormatter={(v) => v.slice(5)} minTickGap={24} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Line type="monotone" dataKey="clicks" stroke={COLOR} strokeWidth={2} dot={false} isAnimationActive={false} />
              </LineChart>
            ) : (
              <BarChart data={data} margin={{ top: 5, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey={xKey} tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="clicks" fill={COLOR} radius={[4, 4, 0, 0]} isAnimationActive={false} />
              </BarChart>
            )}
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}

// Simple horizontal bars (no chart library needed, easy to read for screen readers too)
export function Breakdown({ title, rows }) {
  const max = Math.max(1, ...rows.map((r) => r.clicks));
  return (
    <div className="card">
      <h3 className="mb-3 font-semibold">{title}</h3>
      {rows.length === 0 ? (
        <p className="text-sm text-slate-500">No data yet.</p>
      ) : (
        <ul className="space-y-2">
          {rows.map((r) => (
            <li key={r.name} className="text-sm">
              <div className="flex justify-between">
                <span className="truncate pr-2">{r.name}</span>
                <span className="tabular-nums text-slate-500">{r.clicks}</span>
              </div>
              <div className="mt-1 h-1.5 rounded bg-slate-100">
                <div className="h-1.5 rounded bg-indigo-500" style={{ width: `${(r.clicks / max) * 100}%` }} />
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
