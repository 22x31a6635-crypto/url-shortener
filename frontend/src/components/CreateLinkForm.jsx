import { useState } from "react";
import { api } from "../api/client.js";
import { copyText, localInputToIso } from "../lib/format.js";
import { ErrorBox } from "./ui.jsx";

export default function CreateLinkForm({ onCreated }) {
  const [url, setUrl] = useState("");
  const [alias, setAlias] = useState("");
  const [title, setTitle] = useState("");
  const [expires, setExpires] = useState("");
  const [advanced, setAdvanced] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [created, setCreated] = useState(null);
  const [copied, setCopied] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setError("");
    setCreated(null);
    setBusy(true);
    try {
      const link = await api("/api/links", {
        method: "POST",
        body: {
          original_url: url.trim(),
          custom_alias: alias.trim() || null,
          title: title.trim(),
          expires_at: localInputToIso(expires),
        },
      });
      setCreated(link);
      setUrl(""); setAlias(""); setTitle(""); setExpires("");
      onCreated?.(link);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function copy() {
    if (await copyText(created.short_url)) {
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    }
  }

  return (
    <form onSubmit={submit} className="card space-y-3" aria-label="Create short link">
      <h2 className="font-semibold">Shorten a link</h2>
      <div className="flex flex-col gap-2 sm:flex-row">
        <label className="sr-only" htmlFor="long-url">Long URL</label>
        <input id="long-url" className="input" placeholder="https://example.com/a/very/long/link" value={url}
               onChange={(e) => setUrl(e.target.value)} required />
        <button className="btn-primary whitespace-nowrap" disabled={busy}>{busy ? "Creating…" : "Shorten"}</button>
      </div>
      <button type="button" className="text-sm text-indigo-600 hover:underline" onClick={() => setAdvanced(!advanced)}
              aria-expanded={advanced}>
        {advanced ? "Hide options" : "More options (alias, title, expiry)"}
      </button>
      {advanced && (
        <div className="grid gap-3 sm:grid-cols-3">
          <div>
            <label className="label" htmlFor="alias">Custom alias</label>
            <input id="alias" className="input" placeholder="my-link" value={alias} maxLength={32}
                   onChange={(e) => setAlias(e.target.value)} />
          </div>
          <div>
            <label className="label" htmlFor="title">Title</label>
            <input id="title" className="input" placeholder="Optional" value={title} maxLength={120}
                   onChange={(e) => setTitle(e.target.value)} />
          </div>
          <div>
            <label className="label" htmlFor="expires">Expires at</label>
            <input id="expires" type="datetime-local" className="input" value={expires}
                   onChange={(e) => setExpires(e.target.value)} />
          </div>
        </div>
      )}
      <ErrorBox message={error} />
      {created && (
        <div className="flex flex-wrap items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm" role="status">
          <span>Your short link:</span>
          <a href={created.short_url} target="_blank" rel="noreferrer" className="font-semibold text-indigo-700 underline">
            {created.short_url}
          </a>
          <button type="button" className="btn-secondary btn-sm" onClick={copy}>{copied ? "Copied ✓" : "Copy"}</button>
        </div>
      )}
    </form>
  );
}
