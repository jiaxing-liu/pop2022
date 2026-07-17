import { lazy, Suspense, type ReactNode } from "react";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";

import type { ApiClient } from "@/api/client";
import { HomePage } from "@/pages/HomePage";
import { AuthProvider, useAuth } from "./AuthContext";
import { SiteShell } from "@/components/SiteShell";
import { LocaleBoundary, localeFromPath, localizedPath, preferredLocale, useI18n } from "@/i18n";

const ExplorerPage = lazy(() => import("@/explorer/ExplorerPage").then((module) => ({ default: module.ExplorerPage })));
const FormatsPage = lazy(() => import("@/pages/FormatsPage").then((module) => ({ default: module.FormatsPage })));
const GuidePage = lazy(() => import("@/pages/GuidePage").then((module) => ({ default: module.GuidePage })));
const LoginPage = lazy(() => import("@/pages/LoginPage").then((module) => ({ default: module.LoginPage })));
const ModelPage = lazy(() => import("@/pages/ModelPage").then((module) => ({ default: module.ModelPage })));

function RoutePending() {
  const { t } = useI18n();
  return <section className="initialization section-shell" role="status"><span aria-hidden="true">ψ</span><h1>{t("app.loading.title")}</h1><p>{t("app.loading.detail")}</p></section>;
}

function Deferred({ children }: { children: ReactNode }) {
  return <Suspense fallback={<RoutePending />}>{children}</Suspense>;
}

function RequireAuth() {
  const auth = useAuth();
  const { t, path } = useI18n();
  if (auth.status === "checking") {
    return <section className="initialization section-shell" role="status"><span aria-hidden="true">ψ</span><h1>{t("app.session.checking")}</h1><p>{t("app.loading.detail")}</p></section>;
  }
  if (auth.status !== "authenticated") return <Navigate to={`${path("/login")}?next=${encodeURIComponent(path("/explorer"))}`} replace />;
  return <Deferred><ExplorerPage /></Deferred>;
}

function NotFound() {
  const { t } = useI18n();
  return <section className="initialization section-shell"><p className="eyebrow">404</p><h1>{t("app.notFound.title")}</h1><p>{t("app.notFound.detail")}</p></section>;
}

export function App({ client }: { client: ApiClient }) {
  const location = useLocation();
  const locale = localeFromPath(location.pathname);
  if (locale === null) {
    const destination = `${localizedPath(location.pathname, preferredLocale())}${location.search}${location.hash}`;
    return <Navigate to={destination} replace />;
  }
  return (
    <LocaleBoundary locale={locale}>
      <AuthProvider client={client}>
        <SiteShell>
          <Routes>
            <Route path="/:locale" element={<HomePage />} />
            <Route path="/:locale/model" element={<Deferred><ModelPage /></Deferred>} />
            <Route path="/:locale/guide" element={<Deferred><GuidePage /></Deferred>} />
            <Route path="/:locale/formats" element={<Deferred><FormatsPage /></Deferred>} />
            <Route path="/:locale/login" element={<Deferred><LoginPage /></Deferred>} />
            <Route path="/:locale/explorer" element={<RequireAuth />} />
            <Route path="*" element={<NotFound />} />
          </Routes>
        </SiteShell>
      </AuthProvider>
    </LocaleBoundary>
  );
}
