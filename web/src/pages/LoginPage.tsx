import { type FormEvent, useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";

import { useAuth } from "@/app/AuthContext";

export function LoginPage() {
  const auth = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(auth.startupError);
  const [submitting, setSubmitting] = useState(false);
  const next = new URLSearchParams(location.search).get("next") === "/explorer" ? "/explorer" : "/explorer";

  if (auth.status === "authenticated") return <Navigate to={next} replace />;

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await auth.login(username, password);
      navigate(next, { replace: true });
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Authentication failed.");
    } finally {
      setPassword("");
      setSubmitting(false);
    }
  };

  return (
    <section className="login-page section-shell">
      <div className="login-copy"><p className="eyebrow">Protected instrument</p><h1>Sign in to Equilibrium Explorer</h1><p>Public model documentation needs no account. Exact compute is protected because one campus workstation supplies the finite queue.</p><ul><li>Session cookies are Secure, HttpOnly and SameSite strict.</li><li>CSRF tokens stay in memory.</li><li>Credentials are not saved by this client.</li></ul></div>
      <form className="login-card" onSubmit={(event) => void submit(event)}>
        <h2>Owner session</h2>
        <label>Username<input name="username" autoComplete="username" value={username} onChange={(event) => setUsername(event.target.value)} required /></label>
        <label>Password<input name="password" type="password" autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} required /></label>
        {error ? <p className="form-error" role="alert">{error}</p> : null}
        <button className="button button-primary" type="submit" disabled={submitting || auth.status === "checking"}>{submitting ? "Signing in…" : "Sign in"}</button>
        <p className="privacy-note">No calculation runs until authentication succeeds.</p>
      </form>
    </section>
  );
}
