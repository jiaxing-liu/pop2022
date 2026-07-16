import { Navigate, Route, Routes } from "react-router-dom";

import type { ApiClient } from "@/api/client";
import { ExplorerPage } from "@/explorer/ExplorerPage";
import { FormatsPage } from "@/pages/FormatsPage";
import { GuidePage } from "@/pages/GuidePage";
import { HomePage } from "@/pages/HomePage";
import { LoginPage } from "@/pages/LoginPage";
import { ModelPage } from "@/pages/ModelPage";
import { AuthProvider, useAuth } from "./AuthContext";
import { SiteShell } from "@/components/SiteShell";

function RequireAuth() {
  const auth = useAuth();
  if (auth.status === "checking") {
    return <section className="initialization section-shell" role="status"><span aria-hidden="true">ψ</span><h1>Checking the protected session</h1><p>No calculation has run.</p></section>;
  }
  if (auth.status !== "authenticated") return <Navigate to="/login?next=/explorer" replace />;
  return <ExplorerPage />;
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
          <Route path="/model" element={<ModelPage />} />
          <Route path="/guide" element={<GuidePage />} />
          <Route path="/formats" element={<FormatsPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/explorer" element={<RequireAuth />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </SiteShell>
    </AuthProvider>
  );
}
