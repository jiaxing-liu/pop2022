import { useI18n } from "@/i18n";

export type TruthTone = "preview" | "info" | "success" | "warning" | "danger" | "neutral";

export interface TruthBannerProps {
  tone: TruthTone;
  eyebrow: string;
  title: string;
  detail: string;
  badge: string;
  progress?: number | null;
  action?: React.ReactNode;
}

export function TruthBanner({ tone, eyebrow, title, detail, badge, progress, action }: TruthBannerProps) {
  const { t } = useI18n();
  const live = tone === "danger" || tone === "warning" ? "assertive" : "polite";
  return (
    <section className="truth-banner section-shell" data-tone={tone} aria-live={live} aria-atomic="true">
      <div className="truth-symbol" aria-hidden="true">
        {tone === "success" ? "✓" : tone === "danger" ? "!" : tone === "warning" ? "△" : "ψ"}
      </div>
      <div className="truth-copy">
        <p className="status-eyebrow">{eyebrow}</p>
        <h2>{title}</h2>
        <p>{detail}</p>
      </div>
      <div className="truth-actions">
        <span className={`badge badge-${tone}`}>{badge}</span>
        {action}
      </div>
      {progress !== undefined && progress !== null ? (
        <div className="progress-track" role="progressbar" aria-label={t("truth.progress")} aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.min(100, Math.max(0, progress))}>
          <span style={{ width: `${Math.min(100, Math.max(0, progress))}%` }} />
        </div>
      ) : null}
    </section>
  );
}
