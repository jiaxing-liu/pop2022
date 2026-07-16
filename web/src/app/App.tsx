import { lazy, Suspense, type ReactNode } from "react";
import { Navigate, Route, Routes } from "react-router-dom";

import type { ApiClient } from "@/api/client";
import { HomePage } from "@/pages/HomePage";
import { AuthProvider, useAuth } from "./AuthContext";
import { SiteShell } from "@/components/SiteShell";

const ExplorerPage = lazy(() => import("@/explorer/ExplorerPage").then((module) => ({ default: module.ExplorerPage })));
const FormatsPage = lazy(() => import("@/pages/FormatsPage").then((module) => ({ default: module.FormatsPage })));
const GuidePage = lazy(() => import("@/pages/GuidePage").then((module) => ({ default: module.GuidePage })));
const LoginPage = lazy(() => import("@/pages/LoginPage").then((module) => ({ default: module.LoginPage })));
const ModelPage = lazy(() => import("@/pages/ModelPage").then((module) => ({ default: module.ModelPage })));

function RoutePending() {
  return <section className="initialization section-shell" role="status"><span aria-hidden="true">ψ</span><h1>Loading this surface</h1><p>No calculation has run.</p></section>;
}

function Deferred({ children }: { children: ReactNode }) {
  return <Suspense fallback={<RoutePending />}>{children}</Suspense>;
}

function RequireAuth() {
  const auth = useAuth();
  if (auth.status === "checking") {
    return <section className="initialization section-shell" role="status"><span aria-hidden="true">ψ</span><h1>Checking the protected session</h1><p>No calculation has run.</p></section>;
  }
  if (auth.status !== "authenticated") return <Navigate to="/login?next=/explorer" replace />;
  return <Deferred><ExplorerPage /></Deferred>;
}

function NotFound() {
  return <section className="initialization section-shell"><p className="eyebrow">404</p><h1>That surface does not exist</h1><p>No result or calculation was inferred from this route.</p></section>;
}

export function App({ client }: { client: ApiClient }) {
  return (
    <AuthProvider client={client}>
      <SiteShell>
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/model" element={<Deferred><ModelPage /></Deferred>} />
          <Route path="/guide" element={<Deferred><GuidePage /></Deferred>} />
          <Route path="/formats" element={<Deferred><FormatsPage /></Deferred>} />
          <Route path="/login" element={<Deferred><LoginPage /></Deferred>} />
          <Route path="/explorer" element={<RequireAuth />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </SiteShell>
    </AuthProvider>
  );
}
