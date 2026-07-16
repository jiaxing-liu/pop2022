import type { ReactNode } from "react";
import { NavLink, useNavigate } from "react-router-dom";

import { useAuth } from "@/app/AuthContext";

function Navigation() {
  const auth = useAuth();
  const navigate = useNavigate();
  return (
    <nav aria-label="Primary navigation">
      <NavLink to="/model">Model</NavLink>
      <NavLink to="/guide">Guide</NavLink>
      <NavLink to="/formats">Formats</NavLink>
      <NavLink className="nav-explorer" to="/explorer">
        Explorer <span aria-hidden="true">↗</span>
      </NavLink>
      {auth.status === "authenticated" ? (
        <button
          className="nav-session"
          type="button"
          onClick={() => {
            void auth.logout().finally(() => navigate("/"));
          }}
        >
          Log out
        </button>
      ) : null}
    </nav>
  );
}

export function SiteShell({ children }: { children: ReactNode }) {
  return (
    <>
      <a className="skip-link" href="#main-content">
        Skip to main content
      </a>
      <header className="site-header">
        <NavLink className="wordmark" to="/" aria-label="OpenFusionLab home">
          <span className="mark" aria-hidden="true">O</span>
          <span>OpenFusionLab</span>
        </NavLink>
        <Navigation />
      </header>
      <main id="main-content">{children}</main>
      <footer className="site-footer section-shell">
        <p>Open scientific experiment · one validated Python Kernel</p>
        <p><span>COCOS 3</span> · ψ = Φp / (2π) · no extra 2π</p>
      </footer>
    </>
  );
}
