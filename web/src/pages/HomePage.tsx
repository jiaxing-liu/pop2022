import { Link } from "react-router-dom";
import { useI18n } from "@/i18n";

export function HomePage() {
  const { path, t } = useI18n();
  return (
    <>
      <section className="hero section-shell">
        <div className="hero-copy">
          <p className="eyebrow">{t("home.eyebrow")}</p>
          <h1>{t("home.title")}</h1>
          <p className="hero-deck">{t("home.deck")}</p>
          <div className="hero-actions">
            <Link className="button button-primary" to={path("/explorer")}>{t("home.open")}</Link>
            <Link className="text-link" to={path("/model")}>{t("home.read")} <span aria-hidden="true">→</span></Link>
          </div>
          <dl className="hero-facts">
            <div><dt>{t("home.reference")}</dt><dd>Solov&apos;ev</dd></div>
            <div><dt>{t("home.convention")}</dt><dd>COCOS 3</dd></div>
            <div><dt>{t("home.compute")}</dt><dd>{t("home.computeValue")}</dd></div>
          </dl>
        </div>
        <div className="hero-visual" aria-label={t("home.diagram")}>
          <svg viewBox="0 0 520 600" role="img" aria-labelledby="hero-plot-title">
            <title id="hero-plot-title">{t("home.diagramTitle")}</title>
            <rect x="28" y="24" width="464" height="540" rx="16" className="plot-bg" />
            {[0, 1, 2, 3, 4].map((index) => (
              <ellipse key={index} cx="268" cy="294" rx={58 + index * 35} ry={92 + index * 47} className="hero-flux" />
            ))}
            <path d="M 111 220 C 120 80, 411 64, 429 226 C 443 350, 367 498, 262 534 C 148 498, 84 359, 111 220 Z" className="hero-lcfs" />
            <path d="M260 280h16M268 272v16" className="hero-axis" />
            <path d="M139 118l14 14m0-14l-14 14M139 459l14 14m0-14l-14 14" className="hero-x" />
            <text x="47" y="52">Z ↑</text><text x="432" y="548">R →</text>
          </svg>
          <p className="visual-caption"><span>{t("home.illustration")}</span><span>{t("home.kernelReturned")}</span></p>
        </div>
      </section>
      <section className="trust-strip" aria-label={t("home.trust")}>
        <strong>{t("home.trust.one")}</strong><span aria-hidden="true">•</span>
        <strong>{t("home.trust.signs")}</strong><span aria-hidden="true">•</span>
        <strong>{t("home.trust.failures")}</strong><span aria-hidden="true">•</span>
        <strong>{t("home.trust.local")}</strong>
      </section>
      <section className="editorial-section section-shell">
        <div className="section-heading"><p className="eyebrow">{t("home.what")}</p><h2>{t("home.boundary")}</h2></div>
        <div className="principle-grid">
          <article><span>01</span><h3>{t("home.preview.title")}</h3><p>{t("home.preview.copy")}</p></article>
          <article><span>02</span><h3>{t("home.solve.title")}</h3><p>{t("home.solve.copy")}</p></article>
          <article><span>03</span><h3>{t("home.inspect.title")}</h3><p>{t("home.inspect.copy")}</p></article>
          <article><span>04</span><h3>{t("home.fail.title")}</h3><p>{t("home.fail.copy")}</p></article>
        </div>
        <aside className="limits-callout">
          <div className="limits-icon" aria-hidden="true">!</div>
          <div><h3>{t("home.scope")}</h3><p>{t("home.scope.copy")}</p></div>
          <Link to={path("/model")}>{t("home.scope.link")}</Link>
        </aside>
      </section>
    </>
  );
}
