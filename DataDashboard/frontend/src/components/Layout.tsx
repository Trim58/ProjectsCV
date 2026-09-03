import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const links = [
  { to: "/", label: "Overview" },
  { to: "/metrics", label: "Metrics" },
];

export function Layout() {
  const { user, logout } = useAuth();

  return (
    <div className="min-h-svh bg-paper lg:grid lg:grid-cols-[240px_1fr]">
      <aside className="bg-ink text-paper px-5 py-6 flex flex-col gap-8">
        <div>
          <p className="font-mono text-[11px] tracking-[0.22em] uppercase text-paper/55">Nimbus Labs</p>
          <h1 className="mt-1 text-xl font-semibold tracking-tight">Pulseboard</h1>
        </div>
        <nav className="flex gap-2 lg:flex-col">
          {links.map((link) => (
            <NavLink
              key={link.to}
              to={link.to}
              end={link.to === "/"}
              className={({ isActive }) =>
                `rounded-md px-3 py-2 text-sm transition ${
                  isActive ? "bg-ink-soft text-white" : "text-paper/70 hover:text-white"
                }`
              }
            >
              {link.label}
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto pt-4 border-t border-white/10">
          <p className="text-sm font-medium">{user?.name}</p>
          <p className="text-xs text-paper/55 truncate">{user?.email}</p>
          <button
            type="button"
            onClick={logout}
            className="mt-3 text-xs uppercase tracking-widest text-paper/70 hover:text-white"
          >
            Sign out
          </button>
        </div>
      </aside>
      <main className="px-4 py-6 sm:px-8">
        <Outlet />
      </main>
    </div>
  );
}
