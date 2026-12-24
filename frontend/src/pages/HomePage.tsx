import { useCallback, useEffect, useId, useMemo, useRef, useState, type KeyboardEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, errorMessage, staticUrl } from "../api";
import { Icon } from "../components/Icons";
import { CategoryArt, EmptyState, ErrorBox, Skeleton, SkeletonRegion, StatusBadge } from "../components/UI";
import { useI18n } from "../i18n";
import { getRecentModels, useAuth, type RecentModel } from "../store";
import type { CategoryInfo, OverviewOut } from "../types";

interface SearchResult { id: number; name: string; manufacturer: string; category_slug: string; category_name_en: string; category_name_ar: string; version: string; preview_url: string }

export default function HomePage() {
  const { t, tl, n, date } = useI18n();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [overview, setOverview] = useState<OverviewOut | null>(null);
  const [categories, setCategories] = useState<CategoryInfo[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [recentModels, setRecentModels] = useState<RecentModel[]>([]);
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResult[]>([]);
  const [searchOpen, setSearchOpen] = useState(false);
  const [searching, setSearching] = useState(false);
  const [activeIndex, setActiveIndex] = useState(-1);
  const searchTimer = useRef<number | null>(null);
  const searchWrap = useRef<HTMLDivElement>(null);
  const searchInput = useRef<HTMLInputElement>(null);
  const listboxId = useId();
  const listboxOpen = searchOpen && query.trim().length > 0;
  const activeOptionId = listboxOpen && activeIndex >= 0 && results[activeIndex] ? `${listboxId}-option-${results[activeIndex].id}` : undefined;

  const load = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const [ov, cat] = await Promise.all([
        api.get<OverviewOut>("/account/overview"),
        api.get<{ categories: CategoryInfo[] }>("/catalog/categories"),
      ]);
      setOverview(ov);
      setCategories(cat.categories);
    } catch (e) { setError(errorMessage(e).message); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { load(); setRecentModels(getRecentModels()); }, [load]);

  useEffect(() => {
    const onDocClick = (e: MouseEvent) => { if (searchWrap.current && !searchWrap.current.contains(e.target as Node)) { setSearchOpen(false); setActiveIndex(-1); } };
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, []);

  useEffect(() => {
    if (!listboxOpen || activeIndex < 0) return;
    const el = document.getElementById(`${listboxId}-option-${results[activeIndex]?.id}`);
    el?.scrollIntoView({ block: "nearest" });
  }, [activeIndex, listboxOpen, listboxId, results]);

  function closeSearch() { setSearchOpen(false); setActiveIndex(-1); }

  function selectResult(r: SearchResult) {
    setQuery(`${r.manufacturer} ${r.name}`.trim());
    closeSearch();
    go(`/lab?model=${r.id}`);
  }

  function onQueryChange(value: string) {
    setQuery(value);
    setActiveIndex(-1);
    if (searchTimer.current) window.clearTimeout(searchTimer.current);
    if (!value.trim()) { setResults([]); setSearchOpen(false); return; }
    searchTimer.current = window.setTimeout(async () => {
      setSearching(true);
      try {
        const res = await api.get<{ results: SearchResult[] }>(`/catalog/search?q=${encodeURIComponent(value.trim())}`);
        setResults(res.results);
        setActiveIndex(-1);
        setSearchOpen(true);
      } catch { setResults([]); setSearchOpen(false); }
      finally { setSearching(false); }
    }, 280);
  }

  function onSearchKeyDown(e: KeyboardEvent<HTMLInputElement>) {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      if (!listboxOpen) { if (results.length > 0) { setSearchOpen(true); setActiveIndex(0); } return; }
      if (results.length === 0) return;
      setActiveIndex((i) => (i + 1) % results.length);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      if (!listboxOpen) return;
      if (results.length === 0) return;
      setActiveIndex((i) => (i <= 0 ? results.length - 1 : i - 1));
    } else if (e.key === "Home" && listboxOpen && results.length > 0) {
      e.preventDefault(); setActiveIndex(0);
    } else if (e.key === "End" && listboxOpen && results.length > 0) {
      e.preventDefault(); setActiveIndex(results.length - 1);
    } else if (e.key === "Enter") {
      if (listboxOpen && activeIndex >= 0 && results[activeIndex]) {
        e.preventDefault();
        selectResult(results[activeIndex]);
      }
    } else if (e.key === "Escape") {
      if (listboxOpen) { e.preventDefault(); closeSearch(); }
    }
  }

  const fullName = overview?.user.profile.full_name || user?.profile.full_name || "";
  const totalModels = useMemo(() => categories.reduce((sum, c) => sum + c.models.length, 0), [categories]);
  const go = (to: string) => navigate(to);

  if (loading && !overview) return (
    <div className="page">
      <SkeletonRegion label={t("Preparing your dashboard…", "جارٍ تجهيز لوحتك…")}>
        <Skeleton className="skeleton-home-hero" />
        <div className="skeleton-home-stats">
          {Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="skeleton-home-stat" />)}
        </div>
        <div className="skeleton-home-cols">
          <div>
            <Skeleton className="skeleton-home-block" w="100%" h={230} />
            <Skeleton className="skeleton-home-block" w="100%" h={180} />
            <Skeleton className="skeleton-home-block" w="100%" h={150} />
          </div>
          <div>
            <Skeleton className="skeleton-home-side" w="100%" h={280} />
            <Skeleton className="skeleton-home-side" w="100%" h={170} />
            <Skeleton className="skeleton-home-side" w="100%" h={130} />
          </div>
        </div>
      </SkeletonRegion>
    </div>
  );
  if (error && !overview) return <div className="page"><ErrorBox message={error} onRetry={load} /></div>;

  return (
    <div className="page home-page">
      <section className="home-hero glass">
        <div className="hero-grid-bg" aria-hidden="true" />
        <div className="home-hero-copy">
          <span className="eyebrow"><span className="live-dot" /> {t("SMART DIAGNOSTIC WORKSPACE", "مساحة العمل التشخيصية الذكية")}</span>
          <h1>{t("Welcome back", "مرحباً بعودتك")}{fullName ? `, ${fullName.split(" ")[0]}` : ""}.</h1>
          <p>{t("Describe the problem, let AI map the evidence, then inspect the suspected parts in 3D.", "صف المشكلة ودع الذكاء الاصطناعي يربط الأدلة، ثم افحص الأجزاء المشتبه بها بتقنية ثلاثية الأبعاد.")}</p>
          <div className="home-hero-actions">
            <button className="btn primary big" onClick={() => go("/diagnose")}><Icon name="diagnose" size={19} /> {t("Start Diagnosis", "ابدأ التشخيص")}</button>
            <button className="btn ghost big" onClick={() => go("/lab")}><Icon name="cube" size={19} /> {t("Open 3D Lab", "افتح المختبر ثلاثي الأبعاد")}</button>
          </div>
          <div className="home-search" ref={searchWrap}>
            <div className="home-search-box">
              <Icon name="search" size={19} />
              <input
                ref={searchInput}
                type="text"
                value={query}
                onChange={(e) => onQueryChange(e.target.value)}
                onKeyDown={onSearchKeyDown}
                onFocus={() => results.length > 0 && setSearchOpen(true)}
                placeholder={t("Search supported devices, e.g. iPhone 13, XPS 13, Corolla…", "ابحث في الأجهزة المدعومة، مثل iPhone 13 أو XPS 13 أو Corolla…")}
                aria-label={t("Search supported devices", "ابحث في الأجهزة المدعومة")}
                role="combobox"
                aria-expanded={listboxOpen}
                aria-controls={listboxOpen ? listboxId : undefined}
                aria-haspopup="listbox"
                aria-autocomplete="list"
                aria-activedescendant={activeOptionId}
                autoComplete="off"
              />
              {searching && <span className="spinner small" role="status" aria-label={t("Searching supported devices…", "جارٍ البحث في الأجهزة المدعومة…")} />}
            </div>
            {listboxOpen && (
              <div className="search-results glass-strong" id={listboxId} role="listbox" aria-label={t("Supported device results", "نتائج الأجهزة المدعومة")}>
                {results.length === 0 && <p className="muted small pad" role="presentation">{t("No supported model matches. Only catalog models are supported.", "لا يوجد طراز مدعوم مطابق. الطرازات الموجودة في الكتالوج فقط هي المدعومة.")}</p>}
                {results.map((r, i) => (
                  <div
                    key={r.id}
                    id={`${listboxId}-option-${r.id}`}
                    role="option"
                    aria-selected={i === activeIndex}
                    className={`search-result ${i === activeIndex ? "active" : ""}`}
                    onMouseDown={(e) => e.preventDefault()}
                    onMouseEnter={() => setActiveIndex(i)}
                    onClick={() => selectResult(r)}
                  >
                    <span className="search-thumb"><CategoryArt slug={r.category_slug} previewUrl={r.preview_url} /></span>
                    <span><strong>{r.manufacturer} {r.name}</strong><small>{tl(r.category_name_en, r.category_name_ar)} · {r.version}</small></span>
                    <Icon name="arrow" size={15} />
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
        <div className="home-hero-visual" aria-hidden="true">
          <div className="hero-orbit orbit-1" /><div className="hero-orbit orbit-2" /><div className="hero-orbit orbit-3" />
          <div className="hero-core"><Icon name="cube" size={64} strokeWidth={1.2} /></div>
          <span className="orbit-tag tag-a"><Icon name="sparkles" size={14} /> AI</span>
          <span className="orbit-tag tag-b"><Icon name="layers" size={14} /> 3D</span>
          <span className="orbit-tag tag-c"><Icon name="shield" size={14} /> SAFE</span>
        </div>
      </section>

      <section className="home-stats">
        <div className="stat-card glass"><span className="stat-ico cyan"><Icon name="library" size={20} /></span><div><strong>{n(totalModels)}</strong><span>{t("Supported models", "طرازات مدعومة")}</span></div></div>
        <div className="stat-card glass"><span className="stat-ico blue"><Icon name="cube" size={20} /></span><div><strong>{n(categories.length)}</strong><span>{t("Device categories", "فئات أجهزة")}</span></div></div>
        <div className="stat-card glass"><span className="stat-ico violet"><Icon name="history" size={20} /></span><div><strong>{n(overview?.diagnostic_count || 0)}</strong><span>{t("Saved diagnoses", "تشخيصات محفوظة")}</span></div></div>
        <div className="stat-card glass"><span className="stat-ico amber"><Icon name="activity" size={20} /></span><div><strong>{n(overview?.unread_notifications || 0)}</strong><span>{t("Unread alerts", "تنبيهات غير مقروءة")}</span></div></div>
      </section>

      <div className="home-columns">
        <div className="home-main-col">
          <section className="home-section">
            <div className="section-head">
              <div><span className="eyebrow">{t("SUPPORTED SCOPE", "النطاق المدعوم")}</span><h2>{t("Device categories", "فئات الأجهزة")}</h2></div>
              <Link to="/library" className="text-link">{t("Open device library", "افتح مكتبة الأجهزة")} <Icon name="arrow" size={15} /></Link>
            </div>
            <div className="category-grid">
              {categories.map((cat) => (
                <button key={cat.slug} className="category-card glass" onClick={() => go(`/library?category=${cat.slug}`)}>
                  <CategoryArt slug={cat.slug} previewUrl={cat.models[0]?.asset?.preview_url} label={tl(cat.name_en, cat.name_ar)} />
                  <div className="category-card-body">
                    <div className="category-card-top"><h3>{tl(cat.name_en, cat.name_ar)}</h3><span className="count-pill">{n(cat.models.length)}</span></div>
                    <p>{tl(cat.description_en, cat.description_ar)}</p>
                    <span className="category-card-link">{t("Explore models", "استكشف الطرازات")} <Icon name="arrow" size={14} /></span>
                  </div>
                </button>
              ))}
            </div>
          </section>

          <section className="home-section">
            <div className="section-head">
              <div><span className="eyebrow">{t("YOUR WORK", "أعمالك")}</span><h2>{t("Recent diagnoses", "أحدث التشخيصات")}</h2></div>
              <Link to="/history" className="text-link">{t("View all history", "عرض كل السجل")} <Icon name="arrow" size={15} /></Link>
            </div>
            {!overview?.recent_diagnostics.length ? (
              <div className="glass"><EmptyState icon="diagnose" title={t("No diagnoses yet", "لا توجد تشخيصات بعد")} text={t("Start a diagnosis and your saved reports will appear here.", "ابدأ تشخيصاً وستظهر تقاريرك المحفوظة هنا.")} action={<button className="btn primary" onClick={() => go("/diagnose")}><Icon name="diagnose" size={16} /> {t("Start Diagnosis", "ابدأ التشخيص")}</button>} /></div>
            ) : (
              <div className="recent-list">
                {overview.recent_diagnostics.map((d) => (
                  <button key={d.id} className="recent-row glass" onClick={() => go(`/history?open=${d.id}`)}>
                    <span className="recent-ico"><Icon name="file" size={19} /></span>
                    <span className="recent-main">
                      <strong>{d.manufacturer} {d.model_name} <small>· {d.report_number}</small></strong>
                      <span>{d.problem_description}</span>
                    </span>
                    <span className="recent-side"><StatusBadge status={d.status} /><small>{date(d.created_at, { dateStyle: "medium" })}</small></span>
                  </button>
                ))}
              </div>
            )}
          </section>

          <section className="home-section">
            <div className="section-head">
              <div><span className="eyebrow">{t("QUICK ACCESS", "وصول سريع")}</span><h2>{t("Recently viewed 3D models", "نماذج ثلاثية الأبعاد شوهدت مؤخراً")}</h2></div>
            </div>
            {recentModels.length === 0 ? (
              <div className="glass"><EmptyState icon="cube" title={t("No 3D models viewed yet", "لم تُشاهد نماذج ثلاثية الأبعاد بعد")} text={t("Open any supported model in the 3D Laboratory to see it here.", "افتح أي طراز مدعوم في المختبر ثلاثي الأبعاد ليظهر هنا.")} action={<button className="btn ghost" onClick={() => go("/library")}><Icon name="library" size={16} /> {t("Browse library", "تصفح المكتبة")}</button>} /></div>
            ) : (
              <div className="model-mini-grid">
                {recentModels.slice(0, 4).map((m) => (
                  <button key={m.id} className="model-mini glass" onClick={() => go(`/lab?model=${m.id}`)}>
                    <CategoryArt slug={m.category_slug} previewUrl={m.preview_url} />
                    <div><strong>{m.manufacturer} {m.name}</strong><small>{m.version}</small></div>
                    <Icon name="arrow" size={15} />
                  </button>
                ))}
              </div>
            )}
          </section>
        </div>

        <aside className="home-side-col">

          <section className="ai-shortcut glass">
            <div className="ai-shortcut-ico"><Icon name="bot" size={28} /></div>
            <span className="eyebrow">{t("AI ASSISTANT", "المساعد الذكي")}</span>
            <h3>{t("Have a technical question?", "لديك سؤال فني؟")}</h3>
            <p>{t("Ask about symptoms, components, or safe next steps. Answers include uncertainty and sources.", "اسأل عن الأعراض أو المكونات أو الخطوات الآمنة. تتضمن الإجابات عدم اليقين والمصادر.")}</p>
            <button className="btn ghost wide" onClick={() => go("/assistant")}><Icon name="sparkles" size={16} /> {t("Open AI Assistant", "افتح المساعد الذكي")}</button>
          </section>

          <section className="notif-home glass">
            <div className="section-head compact"><h3>{t("Notifications", "الإشعارات")}</h3></div>
            {!overview?.notifications.length && <p className="muted small">{t("No notifications yet.", "لا توجد إشعارات بعد.")}</p>}
            {overview?.notifications.slice(0, 4).map((note) => (
              <div key={note.id} className={`home-note ${note.read ? "" : "unread"}`}>
                <span className="home-note-dot" />
                <div><strong>{tl(note.title_en, note.title_ar)}</strong><p>{tl(note.body_en, note.body_ar)}</p><small>{date(note.created_at, { dateStyle: "medium" })}</small></div>
              </div>
            ))}
          </section>

          {overview && overview.favorites.length > 0 && (
            <section className="fav-home glass">
              <div className="section-head compact"><h3>{t("Favorite models", "الطرازات المفضلة")}</h3><Link to="/library" className="text-link tiny">{t("Library", "المكتبة")}</Link></div>
              {overview.favorites.map((f) => (
                <button className="fav-row" key={f.id} onClick={() => go(`/library?category=${f.category_slug}`)}>
                  <span className="fav-thumb"><CategoryArt slug={f.category_slug} previewUrl={f.preview_url} /></span>
                  <span><strong>{f.manufacturer} {f.name}</strong><small>{f.version}</small></span>
                  <Icon name="star" size={14} />
                </button>
              ))}
            </section>
          )}
        </aside>
      </div>
    </div>
  );
}
