import { Component, useEffect, useState, type ErrorInfo, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { staticUrl } from "../api";
import { useI18n } from "../i18n";
import { useToast } from "../store";
import { Icon, type IconName } from "./Icons";

export function Spinner({ size = 22 }: { size?: number }) {
  return <span className="spinner" style={{ width: size, height: size }} aria-hidden="true" />;
}

export function LoadingBlock({ label, compact = false }: { label?: string; compact?: boolean }) {
  const { t } = useI18n();
  return (
    <div className={`loading-block ${compact ? "compact" : ""}`} role="status" aria-busy="true" aria-live="polite">
      <Spinner size={compact ? 18 : 26} />
      <span>{label || t("Loading…", "جارٍ التحميل…")}</span>
    </div>
  );
}

export function Skeleton({ w, h, radius, className = "" }: { w?: number | string; h?: number | string; radius?: number | string; className?: string }) {
  return <span className={`skeleton ${className}`} style={{ width: w, height: h, borderRadius: radius }} aria-hidden="true" />;
}

/** Loading region for layouts whose final shape is known. The placeholder keeps that shape; the real content replaces it when loading ends. */
export function SkeletonRegion({ label, className = "", children }: { label?: string; className?: string; children: ReactNode }) {
  const { t } = useI18n();
  return (
    <div className={className} role="status" aria-busy="true" aria-live="polite">
      <span className="sr-only">{label || t("Loading…", "جارٍ التحميل…")}</span>
      <div className="skeleton-visual" aria-hidden="true">{children}</div>
    </div>
  );
}

export function ErrorBox({ message, code, onRetry }: { message: string; code?: string; onRetry?: () => void }) {
  const { t } = useI18n();
  return (
    <div className="error-box" role="alert">
      <Icon name="alert" size={20} />
      <div>
        <strong>{t("Something went wrong", "حدث خطأ")}</strong>
        <p>{message}</p>
        {code && <code>{code}</code>}
      </div>
      {onRetry && <button className="btn ghost small" onClick={onRetry}><Icon name="refresh" size={15} /> {t("Retry", "إعادة المحاولة")}</button>}
    </div>
  );
}

export function EmptyState({ icon = "info", title, text, action }: { icon?: IconName; title: string; text?: string; action?: ReactNode }) {
  return (
    <div className="empty-state">
      <span className="empty-icon"><Icon name={icon} size={28} /></span>
      <h3>{title}</h3>
      {text && <p>{text}</p>}
      {action}
    </div>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const { t } = useI18n();
  const map: Record<string, { en: string; ar: string; cls: string }> = {
    confirmed: { en: "Confirmed", ar: "مؤكد", cls: "green" },
    likely: { en: "Likely", ar: "مرجح", cls: "amber" },
    uncertain: { en: "Uncertain", ar: "غير مؤكد", cls: "slate" },
  };
  const item = map[status] || { en: status, ar: status, cls: "slate" };
  return <span className={`badge status-${item.cls}`}><i />{t(item.en, item.ar)}</span>;
}

export function SafetyBanner({ level, notices, professional }: { level: string; notices?: { en: string; ar: string }[]; professional?: boolean }) {
  const { t, tl } = useI18n();
  const texts: Record<string, { en: string; ar: string }> = {
    normal: { en: "Educational assessment only. SMART FIX 3D did not physically test this device.", ar: "تقييم تعليمي فقط. لم تختبر SMART FIX 3D هذا الجهاز فعلياً." },
    caution: { en: "Caution: this system can be hazardous. Do not open or repair it yourself. Let a qualified technician inspect it.", ar: "حذر: قد يشكل هذا النظام خطراً. لا تفتحه أو تصلحه بنفسك. اطلب فحصه من فني مؤهل." },
    danger: { en: "Danger: stop using the device, keep people away, and contact a qualified technician or emergency service. Do not open or touch it.", ar: "خطر: توقف عن استخدام الجهاز وأبعد الأشخاص وتواصل مع فني مؤهل أو خدمة طوارئ. لا تفتحه أو تلمسه." },
  };
  const fallback = texts[level] || texts.normal;
  const text = notices && notices.length ? tl(notices[0].en, notices[0].ar) : t(fallback.en, fallback.ar);
  return (
    <div className={`safety-banner safety-${level}`} role={level === "normal" ? undefined : "alert"}>
      <span className="safety-icon"><Icon name={level === "normal" ? "info" : "alert"} size={20} /></span>
      <div>
        <strong>{level === "danger" ? t("Safety warning", "تحذير سلامة") : level === "caution" ? t("Safety notice", "تنبيه سلامة") : t("Important note", "ملاحظة مهمة")}</strong>
        <p>{text}</p>
        {professional && level !== "danger" && (
          <p className="safety-extra">{t("Professional inspection is recommended for this case.", "يُنصح بفحص احترافي لهذه الحالة.")}</p>
        )}
      </div>
    </div>
  );
}

export function ConfidenceBar({ value, showLabel = true }: { value: number; showLabel?: boolean }) {
  const { t, percent } = useI18n();
  const pct = Math.max(0, Math.min(1, value));
  return (
    <div className="confidence">
      {showLabel && <div className="confidence-top"><span>{t("Confidence estimate", "تقدير الثقة")}</span><strong>{percent(pct)}</strong></div>}
      <div className="confidence-track"><span style={{ width: `${pct * 100}%` }} /></div>
    </div>
  );
}

const CATEGORY_ICON: Record<string, IconName> = { smartphone: "phone", laptop: "laptop", car: "car", refrigerator: "fridge", appliances: "fridge" };

export function CategoryArt({ slug, previewUrl, label, className = "" }: { slug: string; previewUrl?: string; label?: string; className?: string }) {
  const [failed, setFailed] = useState(false);
  const src = staticUrl(previewUrl);
  useEffect(() => { setFailed(false); }, [src]);
  if (src && !failed) {
    return (
      <div className={`cat-art cat-art-img ${className}`}>
        <img src={src} alt={label || slug} loading="lazy" onError={() => setFailed(true)} />
      </div>
    );
  }
  return (
    <div className={`cat-art cat-art-fallback cat-${slug} ${className}`}>
      <span className="cat-art-grid" />
      <span className="cat-art-icon"><Icon name={CATEGORY_ICON[slug] || "cube"} size={46} strokeWidth={1.4} /></span>
    </div>
  );
}

export function Modal({ open, onClose, title, children, wide = false }: { open: boolean; onClose: () => void; title?: ReactNode; children: ReactNode; wide?: boolean }) {
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    document.addEventListener("keydown", onKey);
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => { document.removeEventListener("keydown", onKey); document.body.style.overflow = prev; };
  }, [open, onClose]);
  if (!open) return null;
  return createPortal(
    <div className="modal-backdrop" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <div className={`modal ${wide ? "modal-wide" : ""}`} role="dialog" aria-modal="true">
        <div className="modal-head">
          <div className="modal-title">{title}</div>
          <button className="icon-btn" onClick={onClose} aria-label="Close"><Icon name="close" size={19} /></button>
        </div>
        <div className="modal-body">{children}</div>
      </div>
    </div>,
    document.body,
  );
}

export function Toaster() {
  const { toasts, remove } = useToast();
  if (!toasts.length) return null;
  return createPortal(
    <div className="toaster" aria-live="polite">
      {toasts.map((t) => (
        <div key={t.id} className={`toast toast-${t.kind}`}>
          <Icon name={t.kind === "success" ? "check" : t.kind === "error" ? "alert" : "info"} size={18} />
          <span>{t.message}</span>
          <button className="icon-btn tiny" onClick={() => remove(t.id)} aria-label="Dismiss"><Icon name="close" size={14} /></button>
        </div>
      ))}
    </div>,
    document.body,
  );
}

interface EBProps { children: ReactNode; fallback?: (reset: () => void) => ReactNode; }
interface EBState { error: Error | null; }
export class ErrorBoundary extends Component<EBProps, EBState> {
  state: EBState = { error: null };
  static getDerivedStateFromError(error: Error): EBState { return { error }; }
  componentDidCatch(error: Error, info: ErrorInfo) { console.error("UI error", error, info); }
  render() {
    if (this.state.error) {
      if (this.props.fallback) return this.props.fallback(() => this.setState({ error: null }));
      return <ErrorBox message={this.state.error.message} onRetry={() => this.setState({ error: null })} />;
    }
    return this.props.children;
  }
}
