import { type FormEvent, useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";

import { useAuth } from "@/app/AuthContext";
import { useI18n } from "@/i18n";

export function LoginPage() {
  const auth = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const { path, t } = useI18n();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(auth.startupError);
  const [submitting, setSubmitting] = useState(false);
  const requested = new URLSearchParams(location.search).get("next");
  const next = requested === path("/explorer") ? requested : path("/explorer");

  if (auth.status === "authenticated") return <Navigate to={next} replace />;

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await auth.login(username, password);
      navigate(next, { replace: true });
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : t("login.failure"));
    } finally {
      setPassword("");
      setSubmitting(false);
    }
  };

  return (
    <section className="login-page section-shell">
      <div className="login-copy"><p className="eyebrow">{t("login.eyebrow")}</p><h1>{t("login.title")}</h1><p>{t("login.lead")}</p><ul><li>{t("login.cookie")}</li><li>{t("login.csrf")}</li><li>{t("login.credentials")}</li></ul></div>
      <form className="login-card" onSubmit={(event) => void submit(event)}>
        <h2>{t("login.owner")}</h2>
        <label>{t("login.username")}<input name="username" autoComplete="username" value={username} onChange={(event) => setUsername(event.target.value)} required /></label>
        <label>{t("login.password")}<input name="password" type="password" autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} required /></label>
        {error ? <p className="form-error" role="alert">{error}</p> : null}
        <button className="button button-primary" type="submit" disabled={submitting || auth.status === "checking"}>{submitting ? t("login.signing") : t("login.submit")}</button>
        <p className="privacy-note">{t("login.noCompute")}</p>
      </form>
    </section>
  );
}
