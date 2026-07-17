import { useI18n } from "@/i18n";

export function FormatsPage() {
  const { t } = useI18n();
  return (
    <article className="document-page section-shell">
      <header><p className="eyebrow">{t("formats.eyebrow")}</p><h1>{t("formats.title")}</h1><p>{t("formats.lead")}</p></header>
      <div className="format-grid">
        <article><h2>JSON</h2><p>{t("formats.json")}</p></article><article><h2>CSV</h2><p>{t("formats.csv")}</p></article><article><h2>NPZ</h2><p>{t("formats.npz")}</p></article><article><h2>GEQDSK</h2><p>{t("formats.geqdsk")}</p></article>
      </div>
      <section><h2>{t("formats.verified")}</h2><p>{t("formats.verified.copy")}</p></section><section><h2>{t("formats.local")}</h2><p>{t("formats.local.copy")}</p></section>
    </article>
  );
}
