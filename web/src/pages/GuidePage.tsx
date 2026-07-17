import { useI18n } from "@/i18n";

export function GuidePage() {
  const { t } = useI18n();
  const steps = [
    [t("guide.authenticate"), t("guide.authenticate.copy")], [t("guide.edit"), t("guide.edit.copy")],
    [t("guide.inspect"), t("guide.inspect.copy")], [t("guide.request"), t("guide.request.copy")],
    [t("guide.diagnostics"), t("guide.diagnostics.copy")], [t("guide.download"), t("guide.download.copy")],
    [t("guide.reuse"), t("guide.reuse.copy")],
  ];
  return (
    <article className="document-page section-shell">
      <header><p className="eyebrow">{t("guide.eyebrow")}</p><h1>{t("guide.title")}</h1><p>{t("guide.lead")}</p></header>
      <ol className="guide-steps">{steps.map(([title, copy], index) => <li key={title}><span>{String(index + 1).padStart(2, "0")}</span><div><h2>{title}</h2><p>{copy}</p></div></li>)}</ol>
      <aside className="document-callout"><h2>{t("guide.failure")}</h2><p>{t("guide.failure.copy")}</p></aside>
    </article>
  );
}
