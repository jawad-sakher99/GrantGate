import {
  ClipboardCheck,
  FileText,
  GraduationCap,
  LayoutDashboard,
  LogOut,
  Building2,
} from "lucide-react";
import { NavLink } from "react-router";

import { csrfToken } from "../api.js";

export function navFor(role) {
  const home = { to: "/", label: role === "researcher" ? "Home" : "Calls", icon: LayoutDashboard };
  if (role === "researcher") {
    return [
      home,
      { to: "/proposals", label: "My proposals", icon: FileText },
      { to: "/reviews", label: "My reviews", icon: ClipboardCheck },
    ];
  }
  if (role === "admin")
    return [home, { to: "/departments", label: "Departments", icon: Building2 }];
  return [home];
}

export function Sidebar({ me, onNavigate }) {
  return (
    <aside className="sidebar" id="sidebar">
      <span className="sidebar__brand">
        <span className="sidebar__mark">
          <GraduationCap size={20} aria-hidden="true" />
        </span>
        GrantGate
      </span>
      <nav className="sidebar__nav" aria-label="Main">
        {navFor(me.role).map(({ to, label, icon: Icon }) => (
          <NavLink key={to} to={to} end={to === "/"} className="sidebar__link" onClick={onNavigate}>
            <Icon size={18} aria-hidden="true" />
            {label}
          </NavLink>
        ))}
      </nav>
      <div className="sidebar__user">
        <div>
          <div className="sidebar__name">{me.full_name}</div>
          <div className="sidebar__meta">
            {me.role}
            {me.department && ` · ${me.department.name}`}
          </div>
        </div>
        <form method="post" action="/oidc/logout/">
          <input type="hidden" name="csrfmiddlewaretoken" value={csrfToken()} />
          <button type="submit" className="sidebar__signout">
            <LogOut size={16} aria-hidden="true" />
            Sign out
          </button>
        </form>
      </div>
    </aside>
  );
}
