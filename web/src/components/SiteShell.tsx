import type { ReactNode } from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";

import { useAuth } from "@/app/AuthContext";
import { useI18n, type AppLocale } from "@/i18n";

function Navigation() {
  const auth = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const { locale, path, t } = useI18n();
  const switchLocale = (next: AppLocale) => {
    navigate(`${path(location.pathname, next)}${location.search}${location.hash}`);
  };
  return (
    <nav aria-label={t("nav.primary")}>
      <NavLink to={path("/model")}>{t("nav.model")}</NavLink>
      <NavLink to={path("/guide")}>{t("nav.guide")}</NavLink>
      <NavLink to={path("/formats")}>{t("nav.formats")}</NavLink>
      <NavLink className="nav-explorer" to={path("/explorer")}>
        {t("nav.explorer")} <span aria-hidden="true">↗</span>
      </NavLink>
      <label className="locale-switch"><span className="sr-only">{t("nav.language")}</span><select aria-label={t("nav.language")} value={locale} onChange={(event) => switchLocale(event.currentTarget.value as AppLocale)}><option value="en">{t("nav.english")}</option><option value="zh-Hans">{t("nav.chinese")}</option></select></label>
      {auth.status === "authenticated" ? (
        <button
          className="nav-session"
          type="button"
          onClick={() => {
            void auth.logout().finally(() => navigate(path("/")));
          }}
        >
          {t("nav.logout")}
        </button>
      ) : null}
    </nav>
  );
}

export function SiteShell({ children }: { children: ReactNode }) {
  const { path, t } = useI18n();
  return (
    <>
      <a className="skip-link" href="#main-content">
        {t("nav.skip")}
      </a>
      <header className="site-header">
        <NavLink className="wordmark" to={path("/")} aria-label={t("nav.home")}>
          <span className="mark" aria-hidden="true">O</span>
          <span>OpenFusionLab</span>
        </NavLink>
        <Navigation />
      </header>
      <main id="main-content">{children}</main>
      <footer className="site-footer section-shell">
        <p>{t("footer.kernel")}</p>
        <p>{t("footer.convention")}</p>
      </footer>
    </>
  );
}
