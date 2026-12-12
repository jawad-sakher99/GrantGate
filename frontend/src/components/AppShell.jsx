import { Menu } from "lucide-react";
import { useState } from "react";

import { Sidebar } from "./Sidebar.jsx";
import { ToastProvider } from "./Toast.jsx";

export function AppShell({ me, children }) {
  const [open, setOpen] = useState(false);
  return (
    <ToastProvider>
      <div className={`shell${open ? " shell--open" : ""}`}>
        <div className="topbar">
          <button
            type="button"
            className="btn btn--ghost btn--small"
            aria-expanded={open}
            aria-controls="sidebar"
            onClick={() => setOpen(!open)}
          >
            <Menu size={18} aria-hidden="true" />
            Menu
          </button>
          <span className="topbar__brand">GrantGate</span>
        </div>
        <Sidebar me={me} onNavigate={() => setOpen(false)} />
        <div className="scrim" onClick={() => setOpen(false)} aria-hidden="true" />
        <main className="page">{children}</main>
      </div>
    </ToastProvider>
  );
}
