import { Link } from "react-router-dom";

export function HomePage() {
  return (
    <>
      <section className="hero section-shell">
        <div className="hero-copy">
          <p className="eyebrow">A transparent equilibrium experiment</p>
          <h1>Shape the field.<br />Keep the physics visible.</h1>
          <p className="hero-deck">
            Explore a qualified Solov&apos;ev equilibrium, inspect the signed PF currents and diagnostics,
            and request exact computation from one maintained Python Kernel.
          </p>
          <div className="hero-actions">
            <Link className="button button-primary" to="/explorer">Open Explorer</Link>
            <Link className="text-link" to="/model">Read the model and limits <span aria-hidden="true">→</span></Link>
          </div>
          <dl className="hero-facts">
            <div><dt>Reference model</dt><dd>Solov&apos;ev</dd></div>
            <div><dt>Convention</dt><dd>COCOS 3</dd></div>
            <div><dt>Compute</dt><dd>Local Python Kernel</dd></div>
          </dl>
        </div>
        <div className="hero-visual" aria-label="Abstract R-Z equilibrium diagram">
          <svg viewBox="0 0 520 600" role="img" aria-labelledby="hero-plot-title">
            <title id="hero-plot-title">Stylized nested magnetic surfaces in an R-Z plane</title>
            <rect x="28" y="24" width="464" height="540" rx="16" className="plot-bg" />
            {[0, 1, 2, 3, 4].map((index) => (
              <ellipse key={index} cx="268" cy="294" rx={58 + index * 35} ry={92 + index * 47} className="hero-flux" />
            ))}
            <path d="M 111 220 C 120 80, 411 64, 429 226 C 443 350, 367 498, 262 534 C 148 498, 84 359, 111 220 Z" className="hero-lcfs" />
            <path d="M260 280h16M268 272v16" className="hero-axis" />
            <path d="M139 118l14 14m0-14l-14 14M139 459l14 14m0-14l-14 14" className="hero-x" />
            <text x="47" y="52">Z ↑</text><text x="432" y="548">R →</text>
          </svg>
          <p className="visual-caption"><span>Illustration only</span><span>Exact geometry is Kernel-returned</span></p>
        </div>
      </section>
      <section className="trust-strip" aria-label="Product trust principles">
        <strong>One scientific Kernel</strong><span aria-hidden="true">•</span>
        <strong>Explicit signs and units</strong><span aria-hidden="true">•</span>
        <strong>Failures stay failures</strong><span aria-hidden="true">•</span>
        <strong>Local-first data</strong>
      </section>
      <section className="editorial-section section-shell">
        <div className="section-heading"><p className="eyebrow">What this is</p><h2>A small instrument with a strict boundary.</h2></div>
        <div className="principle-grid">
          <article><span>01</span><h3>Preview honestly</h3><p>Fast frozen-source superposition helps exploration, but is always labelled not an equilibrium.</p></article>
          <article><span>02</span><h3>Solve exactly</h3><p>A queued local job re-equilibrates only inside the published qualified PF-current domain.</p></article>
          <article><span>03</span><h3>Inspect evidence</h3><p>Critical points, residuals, versions, conventions and immutable identities remain visible.</p></article>
          <article><span>04</span><h3>Fail atomically</h3><p>Non-convergence, topology change or service outage cannot impersonate an old success.</p></article>
        </div>
        <aside className="limits-callout">
          <div className="limits-icon" aria-hidden="true">!</div>
          <div><h3>Experimental scope</h3><p>This is not a general-purpose tokamak free-boundary solver.</p></div>
          <Link to="/model">Review limitations</Link>
        </aside>
      </section>
    </>
  );
}
