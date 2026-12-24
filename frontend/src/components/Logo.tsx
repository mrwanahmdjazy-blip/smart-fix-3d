import { useId } from "react";
import { useI18n } from "../i18n";

/**
 * SMART FIX 3D brand mark: a faceted isometric cube inside a hexagonal shield,
 * crossed by a diagnostic pulse line and a spark. Emerald brand palette.
 */
export function Logo({ compact = false, size = 42 }: { compact?: boolean; size?: number }) {
  const { t } = useI18n();
  const uid = useId().replace(/:/g, "");
  const id = (name: string) => `sf3d-${uid}-${name}`;
  return (
    <div className={`logo ${compact ? "logo-compact" : ""}`} aria-label="SMART FIX 3D">
      <span className="logo-mark" style={{ width: size, height: size }}>
        <svg viewBox="0 0 64 64" width={size} height={size} aria-hidden="true" focusable="false">
          <defs>
            <linearGradient id={id("bg")} x1="0" y1="0" x2="1" y2="1">
              <stop offset="0" stopColor="#17271f" />
              <stop offset="0.55" stopColor="#0f1a15" />
              <stop offset="1" stopColor="#08110d" />
            </linearGradient>
            <linearGradient id={id("rim")} x1="0" y1="0" x2="1" y2="1">
              <stop offset="0" stopColor="#e8fdf5" />
              <stop offset="0.45" stopColor="#3cc495" />
              <stop offset="1" stopColor="#157a5a" />
            </linearGradient>
            <linearGradient id={id("top")} x1="0" y1="0" x2="1" y2="1">
              <stop offset="0" stopColor="#f2fffa" />
              <stop offset="0.5" stopColor="#a5efd4" />
              <stop offset="1" stopColor="#56d3a6" />
            </linearGradient>
            <linearGradient id={id("left")} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor="#49c99b" />
              <stop offset="1" stopColor="#1d8b66" />
            </linearGradient>
            <linearGradient id={id("right")} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor="#227e60" />
              <stop offset="1" stopColor="#0b3a2b" />
            </linearGradient>
            <linearGradient id={id("pulse")} x1="0" y1="0" x2="1" y2="0">
              <stop offset="0" stopColor="#f2fffb" />
              <stop offset="0.5" stopColor="#9ff5da" />
              <stop offset="1" stopColor="#3cc495" />
            </linearGradient>
            <radialGradient id={id("glow")} cx="0.5" cy="0.46" r="0.62">
              <stop offset="0" stopColor="#3cc495" stopOpacity="0.42" />
              <stop offset="1" stopColor="#3cc495" stopOpacity="0" />
            </radialGradient>
            <linearGradient id={id("shine")} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor="#ffffff" stopOpacity="0.5" />
              <stop offset="1" stopColor="#ffffff" stopOpacity="0" />
            </linearGradient>
          </defs>

          {/* Hexagonal shield */}
          <path d="M32 2.4 58.2 17.4v29.2L32 61.6 5.8 46.6V17.4z" fill={`url(#${id("bg")})`} stroke={`url(#${id("rim")})`} strokeWidth="2.4" strokeLinejoin="round" />
          <path d="M32 7 54 19.6v24.8L32 57 10 44.4V19.6z" fill="none" stroke="#b9ecd8" strokeOpacity="0.2" strokeWidth="1" />
          <circle cx="32" cy="31" r="24" fill={`url(#${id("glow")})`} />

          {/* Isometric cube */}
          <path d="M32 15 46.6 23.5 32 32 17.4 23.5z" fill={`url(#${id("top")})`} />
          <path d="M32 17.6 42.8 23.8 32 30 21.2 23.8z" fill={`url(#${id("shine")})`} />
          <path d="M17.4 24.7 32 33.2v17.4L17.4 42.2z" fill={`url(#${id("left")})`} />
          <path d="M46.6 24.7 32 33.2v17.4l14.6-8.4z" fill={`url(#${id("right")})`} />
          <path d="M32 33.2 17.4 24.7M32 33.2l14.6-8.5M32 33.2v17.4" fill="none" stroke="#eafff8" strokeOpacity="0.55" strokeWidth="0.9" strokeLinejoin="round" />

          {/* Diagnostic pulse */}
          <path className="logo-pulse-shadow" d="M14.5 37.2h9l3.5-8 5.6 15 4.4-10.4 2.4 3.4h10.1" fill="none" stroke="#07140f" strokeOpacity="0.7" strokeWidth="5.2" strokeLinecap="round" strokeLinejoin="round" />
          <path className="logo-pulse" d="M14.5 37.2h9l3.5-8 5.6 15 4.4-10.4 2.4 3.4h10.1" fill="none" stroke={`url(#${id("pulse")})`} strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" />

          {/* Spark */}
          <path className="logo-spark" d="M50.5 8.6l1.5 4.3 4.3 1.5-4.3 1.5-1.5 4.3-1.5-4.3-4.3-1.5 4.3-1.5z" fill="#f2fffb" />
        </svg>
      </span>
      {!compact && (
        <span className="logo-text">
          <strong>SMART FIX <em>3D</em></strong>
          <small>{t("Diagnostic Laboratory", "مختبر التشخيص")}</small>
        </span>
      )}
    </div>
  );
}
