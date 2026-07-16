export function ModelPage() {
  return (
    <article className="document-page section-shell">
      <header><p className="eyebrow">Frozen scientific contract</p><h1>Model, conventions and limits</h1><p>The web client displays this contract; it does not implement it.</p></header>
      <section><h2>Equilibrium model</h2><p>The maintained Python Kernel solves the accepted Solov&apos;ev reference problem and a qualified local fixed-I<sub>p</sub>, fixed-axis-pressure free-boundary continuation model.</p><div className="equation">Δ*ψ = −R Jφ, &nbsp; Jφ = −aR − b/R</div></section>
      <section><h2>Flux and field convention</h2><dl className="definition-list"><div><dt>COCOS</dt><dd>3</dd></div><div><dt>Poloidal flux</dt><dd>ψ = R Aφ = Φp / (2π), in Wb/rad after SI conversion</dd></div><div><dt>Poloidal field</dt><dd>B<sub>R</sub> = −(1/R) ∂ψ/∂Z; B<sub>Z</sub> = +(1/R) ∂ψ/∂R</dd></div><div><dt>Array order</dt><dd>(NZ, NR), Z outer and R inner; GEQDSK writes R fastest</dd></div></dl></section>
      <section><h2>Two different products</h2><div className="comparison"><article><h3>Frozen-source preview</h3><p>Changed coil flux over the accepted fixed plasma source. Fast and useful, but not an MHD equilibrium and never exportable.</p></article><article><h3>Exact equilibrium</h3><p>Re-equilibrated by the Python Kernel, accepted only when residual, topology, domain and artifact gates pass.</p></article></div></section>
      <section><h2>Current release limits</h2><ul><li>One interactive case: <code>symmetric_baseline</code>.</li><li>A very small, coupled, ellipsoidal PF-current neighborhood around the accepted anchor; no clipping.</li><li>One exact worker on the campus desktop; a solve is measured in minutes, not animation frames.</li><li>The separatrix/X-point q endpoint uses the documented last-interior hold.</li><li>No unrestricted devices, profiles, limiters or topology branches are claimed.</li></ul></section>
    </article>
  );
}
