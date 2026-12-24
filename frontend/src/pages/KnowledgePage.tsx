import { useCallback, useEffect, useRef, useState } from "react";
import { api, errorMessage, safeHttpUrl } from "../api";
import { Icon } from "../components/Icons";
import { EmptyState, ErrorBox, Skeleton, SkeletonRegion, Spinner } from "../components/UI";
import { useI18n } from "../i18n";
import type { KnowledgeSummary } from "../types";

const CATS: { id: string; en: string; ar: string }[] = [
  { id: "all", en: "All topics", ar: "كل المواضيع" },
  { id: "smartphone", en: "Smartphones", ar: "الهواتف" },
  { id: "laptop", en: "Computers", ar: "الحواسيب" },
  { id: "car", en: "Cars", ar: "السيارات" },
  { id: "refrigerator", en: "Appliances", ar: "الأجهزة المنزلية" },
  { id: "general", en: "Safety", ar: "السلامة" },
];

export default function KnowledgePage() {
  const { t, tl, date } = useI18n();
  const [articles, setArticles] = useState<KnowledgeSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selected, setSelected] = useState<KnowledgeSummary | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const timer = useRef<number | null>(null);

  const load = useCallback(async (q: string, cat: string) => {
    setLoading(true); setError("");
    try {
      const p = new URLSearchParams();
      if (q.trim()) p.set("q", q.trim());
      if (cat !== "all") p.set("category", cat);
      const res = await api.get<{ articles: KnowledgeSummary[]; total: number }>(`/knowledge?${p.toString()}`);
      setArticles(res.articles); setTotal(res.total);
    } catch (e) { setError(errorMessage(e).message); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { load("", "all"); }, [load]);

  function onQuery(value: string) {
    setQuery(value);
    if (timer.current) window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => load(value, category), 320);
  }
  function onCategory(cat: string) { setCategory(cat); load(query, cat); }

  async function openArticle(item: KnowledgeSummary) {
    setDetailLoading(true);
    setSelected(item);
    try {
      const full = await api.get<KnowledgeSummary>(`/knowledge/${item.slug}`);
      setSelected(full);
    } catch (e) { setError(errorMessage(e).message); setSelected(null); }
    finally { setDetailLoading(false); }
  }

  return (
    <div className="page knowledge-page">
      <div className="page-head">
        <div><span className="eyebrow">{t("KNOWLEDGE CENTER", "مركز المعرفة")}</span><h1>{t("Technical knowledge library", "مكتبة المعرفة الفنية")}</h1><p>{t("Bilingual educational articles about components, common problems and safety. Each claim keeps its source references.", "مقالات تعليمية ثنائية اللغة عن المكونات والمشكلات الشائعة والسلامة. يحتفظ كل ادعاء بمراجعه.")}</p></div>
      </div>

      <div className="library-toolbar glass">
        <div className="library-search"><Icon name="search" size={18} /><input value={query} onChange={(e) => onQuery(e.target.value)} placeholder={t("Search articles, components or symptoms…", "ابحث في المقالات أو المكونات أو الأعراض…")} /></div>
        <div className="filter-chips">
          {CATS.map((c) => <button key={c.id} className={`chip-select ${category === c.id ? "selected" : ""}`} onClick={() => onCategory(c.id)}>{tl(c.en, c.ar)}</button>)}
        </div>
      </div>

      {loading ? (
        <SkeletonRegion className="knowledge-layout" label={t("Searching the knowledge base…", "جارٍ البحث في قاعدة المعرفة…")}>
          <div className="knowledge-list-col">
            <Skeleton w={90} h={12} />
            <div className="knowledge-list">
              {Array.from({ length: 4 }).map((_, i) => (
                <div key={i} className="skeleton-k-card">
                  <Skeleton className="skeleton-k-ico" />
                  <div className="skeleton-k-body">
                    <Skeleton w={64} h={8} />
                    <Skeleton className="skeleton-line lg" w="78%" />
                    <Skeleton className="skeleton-line" w="100%" />
                    <Skeleton className="skeleton-line" w="66%" />
                    <Skeleton w={104} h={9} />
                  </div>
                </div>
              ))}
            </div>
          </div>
          <aside className="knowledge-reader-col">
            <div className="glass skeleton-k-reader">
              <Skeleton w={90} h={9} />
              <Skeleton className="skeleton-line lg" w="74%" h={24} />
              <Skeleton className="skeleton-line" w="92%" />
              <div className="skeleton-cols">
                {Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="skeleton-line" w={i === 3 ? "58%" : "100%"} />)}
              </div>
            </div>
          </aside>
        </SkeletonRegion>
      ) : error && !articles.length ? <ErrorBox message={error} onRetry={() => load(query, category)} /> : (
        <div className="knowledge-layout">
          <div className="knowledge-list-col">
            <p className="muted small">{t(`${total} articles`, `${total} مقالة`)}</p>
            {articles.length === 0 ? (
              <div className="glass"><EmptyState icon="book" title={t("No articles found", "لا توجد مقالات")} text={t("Try a different search or category.", "جرّب بحثاً أو فئة مختلفة.")} /></div>
            ) : (
              <div className="knowledge-list">
                {articles.map((a) => (
                  <button key={a.slug} className={`knowledge-card glass ${selected?.slug === a.slug ? "active" : ""}`} onClick={() => openArticle(a)}>
                    <span className="knowledge-ico"><Icon name={a.category === "general" ? "shield" : a.category === "smartphone" ? "phone" : a.category === "laptop" ? "laptop" : a.category === "car" ? "car" : "fridge"} size={20} /></span>
                    <span className="knowledge-card-body">
                      <span className="eyebrow">{tl(CATS.find((c) => c.id === a.category)?.en, CATS.find((c) => c.id === a.category)?.ar, a.category)}</span>
                      <strong>{tl(a.title_en, a.title_ar)}</strong>
                      <p>{tl(a.summary_en, a.summary_ar)}</p>
                      <small><Icon name="book" size={12} /> {a.references.length} {t("source references", "مراجع")}</small>
                    </span>
                    <Icon name="arrow" size={16} />
                  </button>
                ))}
              </div>
            )}
          </div>

          <aside className="knowledge-reader-col">
            {!selected ? (
              <div className="glass panel knowledge-empty"><EmptyState icon="book" title={t("Select an article to read", "اختر مقالة للقراءة")} text={t("Articles include explanations, practical checks and source links in English and Arabic.", "تتضمن المقالات شروحات وفحوصاً عملية وروابط مصادر بالعربية والإنجليزية.")} /></div>
            ) : detailLoading ? (
              <SkeletonRegion className="glass panel skeleton-k-reader" label={t("Opening article…", "جارٍ فتح المقالة…")}>
                <Skeleton w={90} h={9} />
                <Skeleton className="skeleton-line lg" w="72%" h={24} />
                <Skeleton className="skeleton-line" w="94%" />
                <div className="skeleton-cols">
                  {Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="skeleton-line" w={i === 3 ? "58%" : "100%"} />)}
                </div>
              </SkeletonRegion>
            ) : (
              <article className="glass panel knowledge-reader">
                <div className="knowledge-reader-head">
                  <span className="eyebrow">{tl(CATS.find((c) => c.id === selected.category)?.en, CATS.find((c) => c.id === selected.category)?.ar, selected.category)}</span>
                  <button className="icon-btn" onClick={() => setSelected(null)} aria-label={t("Close article", "إغلاق المقالة")}><Icon name="close" size={18} /></button>
                </div>
                <h2>{tl(selected.title_en, selected.title_ar)}</h2>
                <p className="lead">{tl(selected.summary_en, selected.summary_ar)}</p>
                <div className="knowledge-body">
                  <p>{tl(selected.body_en, selected.body_ar)}</p>
                </div>
                {selected.tags.length > 0 && <div className="chip-row wrap">{selected.tags.slice(0, 12).map((tag) => <span key={tag} className="tag">{tag}</span>)}</div>}
                <div className="knowledge-refs">
                  <h3><Icon name="file" size={16} /> {t("Source references", "مراجع المصدر")}</h3>
                  {selected.references.map((r, i) => (
                    <a key={i} href={safeHttpUrl(r.url) || undefined} target="_blank" rel="noreferrer" className="ref-card">
                      <span><strong>{r.title}</strong><small>{r.publisher} · {t("Accessed", "تاريخ الاطلاع")}: {r.accessed_at}</small></span>
                      <Icon name="arrow" size={14} />
                    </a>
                  ))}
                </div>
                <p className="tiny muted"><Icon name="info" size={12} /> {t("Educational content only. Always consult the official service documentation for your exact model.", "محتوى تعليمي فقط. راجع دائماً وثائق الخدمة الرسمية لطرازك تحديداً.")} · {t("Updated", "آخر تحديث")}: {date(selected.updated_at, { dateStyle: "medium" })}</p>
              </article>
            )}
          </aside>
        </div>
      )}
    </div>
  );
}
