import { Link, NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../context/AuthContext.jsx";

const linkClass = ({ isActive }) =>
  `rounded-lg px-3 py-1.5 text-sm font-medium ${isActive ? "bg-indigo-50 text-indigo-700" : "text-slate-600 hover:bg-slate-100"}`;

export default function Layout() {
  const { user, logout } = useAuth();
  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-3 px-4 py-3">
          <Link to="/" className="flex items-center gap-2 font-semibold" style={{ color: user.brand_color }}>
            <span className="inline-block h-6 w-6 rounded-md" style={{ background: user.brand_color }} aria-hidden="true" />
            {user.brand_name || "Smart Shortener"}
          </Link>
          <nav className="flex flex-1 flex-wrap gap-1" aria-label="Main">
            <NavLink to="/" end className={linkClass}>Dashboard</NavLink>
            <NavLink to="/links" className={linkClass}>My links</NavLink>
            <NavLink to="/profile" className={linkClass}>Profile</NavLink>
            {user.role === "admin" && <NavLink to="/admin" className={linkClass}>Admin</NavLink>}
          </nav>
          <span className="hidden text-sm text-slate-500 sm:inline">{user.email}</span>
          <button className="btn-secondary btn-sm" onClick={logout}>Log out</button>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-6">
        <Outlet />
      </main>
    </div>
  );
}
