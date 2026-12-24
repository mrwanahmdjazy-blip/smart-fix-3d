import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import type { Lang } from "./types";

const LANG_KEY = "sf3d_lang";

interface I18nValue {
  lang: Lang;
  dir: "rtl" | "ltr";
  locale: string;
  setLang: (lang: Lang) => void;
  t: (en: string, ar: string) => string;
  tl: (en: string | undefined, ar: string | undefined, fallback?: string) => string;
  n: (value: number, options?: Intl.NumberFormatOptions) => string;
  currency: (usd: number) => string;
  date: (iso: string | null | undefined, options?: Intl.DateTimeFormatOptions) => string;
  percent: (value: number) => string;
}

const Ctx = createContext<I18nValue | null>(null);

function initialLang(): Lang {
  try {
    const saved = localStorage.getItem(LANG_KEY);
    if (saved === "ar" || saved === "en") return saved;
  } catch { /* ignore */ }
  if (typeof navigator !== "undefined" && navigator.language.toLowerCase().startsWith("ar")) return "ar";
  return "en";
}

export function I18nProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>(initialLang);
  const dir = lang === "ar" ? "rtl" : "ltr";
  const locale = lang === "ar" ? "ar-EG" : "en-US";

  useEffect(() => {
    document.documentElement.lang = lang;
    document.documentElement.dir = dir;
    try { localStorage.setItem(LANG_KEY, lang); } catch { /* ignore */ }
  }, [lang, dir]);

  const setLang = useCallback((next: Lang) => setLangState(next), []);
  const t = useCallback((en: string, ar: string) => (lang === "ar" ? ar : en), [lang]);
  const tl = useCallback((en: string | undefined, ar: string | undefined, fallback = "") => (lang === "ar" ? (ar || en || fallback) : (en || ar || fallback)), [lang]);
  const n = useCallback((value: number, options?: Intl.NumberFormatOptions) => new Intl.NumberFormat(locale, options).format(value), [locale]);
  const currency = useCallback((usd: number) => new Intl.NumberFormat(locale, { style: "currency", currency: "USD", minimumFractionDigits: 2 }).format(usd), [locale]);
  const date = useCallback((iso: string | null | undefined, options?: Intl.DateTimeFormatOptions) => {
    if (!iso) return "—";
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return "—";
    return new Intl.DateTimeFormat(locale, options || { dateStyle: "medium", timeStyle: "short" }).format(d);
  }, [locale]);
  const percent = useCallback((value: number) => new Intl.NumberFormat(locale, { style: "percent", maximumFractionDigits: 0 }).format(value), [locale]);

  const value = useMemo<I18nValue>(() => ({ lang, dir, locale, setLang, t, tl, n, currency, date, percent }), [lang, dir, locale, setLang, t, tl, n, currency, date, percent]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useI18n(): I18nValue {
  const value = useContext(Ctx);
  if (!value) throw new Error("useI18n must be used inside I18nProvider");
  return value;
}
