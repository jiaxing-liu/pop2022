import { useI18n } from "@/i18n";

export function ModelPage() {
  const { t } = useI18n();
  return (
    <article className="document-page section-shell">
      <header><p className="eyebrow">{t("model.eyebrow")}</p><h1>{t("model.title")}</h1><p>{t("model.lead")}</p></header>
      <section><h2>{t("model.equilibrium")}</h2><p>{t("model.equilibrium.copy")}</p><div className="equation">Δ*ψ = −R Jφ, &nbsp; Jφ = −aR − b/R</div></section>
      <section><h2>{t("model.flux")}</h2><dl className="definition-list"><div><dt>COCOS</dt><dd>3</dd></div><div><dt>{t("model.poloidalFlux")}</dt><dd>ψ = R Aφ = Φp / (2π), Wb/rad</dd></div><div><dt>{t("model.poloidalField")}</dt><dd>B<sub>R</sub> = −(1/R) ∂ψ/∂Z; B<sub>Z</sub> = +(1/R) ∂ψ/∂R</dd></div><div><dt>{t("model.arrayOrder")}</dt><dd>{t("model.arrayValue")}</dd></div></dl></section>
      <section><h2>{t("model.products")}</h2><div className="comparison"><article><h3>{t("model.preview")}</h3><p>{t("model.preview.copy")}</p></article><article><h3>{t("model.exact")}</h3><p>{t("model.exact.copy")}</p></article></div></section>
      <section><h2>{t("model.limits")}</h2><ul><li>{t("model.limit.one")}</li><li>{t("model.limit.two")}</li><li>{t("model.limit.three")}</li><li>{t("model.limit.four")}</li><li>{t("model.limit.five")}</li></ul></section>
    </article>
  );
}
