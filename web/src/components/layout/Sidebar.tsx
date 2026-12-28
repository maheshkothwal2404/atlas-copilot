import { NavLink } from "react-router-dom";

export default function Sidebar() {
  return (
    <aside className="w-60 shrink-0 bg-slate-900 p-5 text-white max-sm:w-16 max-sm:px-2">
      <nav aria-label="Primary navigation" className="space-y-2">
        <NavLink
          to="/dashboard"
          className={({ isActive }) =>
            `block rounded px-3 py-2 ${isActive ? "bg-slate-700" : "hover:bg-slate-800"}`
          }
        >
          Dashboard
        </NavLink>
        <NavLink
          to="/chat"
          className={({ isActive }) =>
            `block rounded px-3 py-2 ${isActive ? "bg-slate-700" : "hover:bg-slate-800"}`
          }
        >
          AI Assistant
        </NavLink>
      </nav>
    </aside>
  );
}