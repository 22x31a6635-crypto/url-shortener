import { useState } from "react";
import { api } from "../api/client.js";
import { ErrorBox } from "../components/ui.jsx";
import { useAuth } from "../context/AuthContext.jsx";

export default function Profile() {
  const { user, setUser } = useAuth();
  const [form, setForm] = useState({ name: user.name, brand_name: user.brand_name, brand_color: user.brand_color });
  const [pw, setPw] = useState({ current_password: "", new_password: "" });
  const [msg, setMsg] = useState({ profile: "", password: "" });
  const [err, setErr] = useState({ profile: "", password: "" });

  async function saveProfile(e) {
    e.preventDefault();
    setErr({ ...err, profile: "" }); setMsg({ ...msg, profile: "" });
    try {
      setUser(await api("/api/users/me", { method: "PATCH", body: form }));
      setMsg({ ...msg, profile: "Profile saved" });
    } catch (e2) { setErr({ ...err, profile: e2.message }); }
  }

  async function changePassword(e) {
    e.preventDefault();
    setErr({ ...err, password: "" }); setMsg({ ...msg, password: "" });
    try {
      await api("/api/users/me/password", { method: "POST", body: pw });
      setPw({ current_password: "", new_password: "" });
      setMsg({ ...msg, password: "Password changed. Other devices were logged out." });
    } catch (e2) { setErr({ ...err, password: e2.message }); }
  }

  return (
    <div className="mx-auto max-w-xl space-y-6">
      <h1 className="text-2xl font-semibold">Profile</h1>

      <form onSubmit={saveProfile} className="card space-y-3">
        <h2 className="font-semibold">Account & branding</h2>
        <p className="text-sm text-slate-500">Email: {user.email}</p>
        <div>
          <label className="label" htmlFor="pname">Name</label>
          <input id="pname" className="input" value={form.name} maxLength={100} onChange={(e) => setForm({ ...form, name: e.target.value })} />
        </div>
        <div>
          <label className="label" htmlFor="bname">Brand name (shown in the header)</label>
          <input id="bname" className="input" value={form.brand_name} maxLength={60} onChange={(e) => setForm({ ...form, brand_name: e.target.value })} />
        </div>
        <div>
          <label className="label" htmlFor="bcolor">Brand color (header and QR codes)</label>
          <input id="bcolor" type="color" className="h-10 w-20 cursor-pointer rounded border border-slate-300" value={form.brand_color}
                 onChange={(e) => setForm({ ...form, brand_color: e.target.value })} />
        </div>
        <ErrorBox message={err.profile} />
        {msg.profile && <p className="text-sm text-emerald-700" role="status">{msg.profile}</p>}
        <button className="btn-primary">Save</button>
      </form>

      <form onSubmit={changePassword} className="card space-y-3">
        <h2 className="font-semibold">Change password</h2>
        <div>
          <label className="label" htmlFor="cur">Current password</label>
          <input id="cur" type="password" className="input" autoComplete="current-password" value={pw.current_password}
                 onChange={(e) => setPw({ ...pw, current_password: e.target.value })} required />
        </div>
        <div>
          <label className="label" htmlFor="new">New password</label>
          <input id="new" type="password" className="input" autoComplete="new-password" minLength={8} value={pw.new_password}
                 onChange={(e) => setPw({ ...pw, new_password: e.target.value })} required />
        </div>
        <ErrorBox message={err.password} />
        {msg.password && <p className="text-sm text-emerald-700" role="status">{msg.password}</p>}
        <button className="btn-primary">Change password</button>
      </form>
    </div>
  );
}
