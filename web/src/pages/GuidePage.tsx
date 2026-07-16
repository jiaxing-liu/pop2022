export function GuidePage() {
  const steps = [
    ["Authenticate", "The protected Explorer uses a same-site HttpOnly session. The browser never stores your password."],
    ["Edit signed currents", "Each value is normalized current I-hat. Total, delta, sign and the coupled domain distance remain visible."],
    ["Inspect preview", "The fast field response is a frozen-source preview and explicitly not an equilibrium."],
    ["Request exact solve", "One asynchronous Kernel worker queues, runs and can cancel the immutable request."],
    ["Read diagnostics", "Check qualification, residuals, critical points, warnings, versions and result identity before reuse."],
  ];
  return (
    <article className="document-page section-shell">
      <header><p className="eyebrow">Operator guide</p><h1>From current edit to qualified result</h1><p>The interface keeps preview, pending work and exact truth visually distinct.</p></header>
      <ol className="guide-steps">{steps.map(([title, copy], index) => <li key={title}><span>{String(index + 1).padStart(2, "0")}</span><div><h2>{title}</h2><p>{copy}</p></div></li>)}</ol>
      <aside className="document-callout"><h2>When a solve fails</h2><p>Use the attempted-run code and threshold, reduce the signed perturbation, and submit a new job. A retained old result remains explicitly stale and is never silently returned as the new state.</p></aside>
    </article>
  );
}
