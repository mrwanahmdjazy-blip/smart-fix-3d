import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { api, errorMessage } from "../api";
import { Icon } from "../components/Icons";
import { CategoryArt, EmptyState, ErrorBox, Modal, Skeleton, SkeletonRegion, Spinner } from "../components/UI";
import { useI18n } from "../i18n";
import { useAuth, useToast } from "../store";
import type { CategoryInfo, DeviceModelInfo, OverviewOut } from "../types";

export default function LibraryPage() {
  const { t, tl, n } = useI18n();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const { user } = useAuth();
  const toast = useToast((s) => s.push);
  const [categories, setCategories] = useState<CategoryInfo[]>([]);
  const [favorites, setFavorites] = useState<number[]>([]);
  const [savedIds, setSavedIds] = useState<number[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [query, setQuery] = useState(params.get("q") || "");
  const [detail, setDetail] = useState<DeviceModelInfo | null>(null);
  const [saveTarget, setSaveTarget] = useState<DeviceModelInfo | null>(null);
  const [nickname, setNickname] = useState("");
  const [serialNote, setSerialNote] = useState("");
  const [saving, setSaving] = useState(false);
  const [favBusy, setFavBusy] = useState<number | null>(null);
  const category = params.get("category") || "all";

  const load = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const [cat, ov] = await Promise.all([
        api.get<{ categories: CategoryInfo[] }>("/catalog/categories"),
        api.get<OverviewOut>("/account/overview"),
      ]);
      setCategories(cat.categories);
      setFavorites(ov.favorites.map((f) => f.id));
      setSavedIds(ov.saved_devices.map((s) => s.model?.id).filter((x): x is number => Boolean(x)));
    } catch (e) { setError(errorMessage(e).message); }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { load(); }, [load]);

  const allModels = useMemo(() => {
    const seen = new Set<number>();
    const list: DeviceModelInfo[] = [];
    categories.forEach((c) => c.models.forEach((m) => { if (!seen.has(m.id)) { seen.add(m.id); list.push(m); } }));
    return list;
  }, [categories]);

  const filtered = useMemo(() => {
    const term = query.trim().toLowerCase();
    return allModels.filter((m) => {
      if (category !== "all" && m.category_slug !== category) return false;
      if (!term) return true;
      const hay = `${m.manufacturer_name} ${m.name} ${m.version} ${m.category_slug} ${m.components.map((c) => `${c.name_en} ${c.name_ar} ${c.slug}`).join(" ")}`.toLowerCase();
      return term.split(/\s+/).every((w) => hay.includes(w));
    });
  }, [allModels, category, query]);

  function setCategory(slug: string) {
    const next: Record<string, string> = {};
    if (slug !== "all") next.category = slug;
    if (query.trim()) next.q = query.trim();
    setParams(next);
  }

  async function toggleFavorite(m: DeviceModelInfo) {
    setFavBusy(m.id);
    const isFav = favorites.includes(m.id);
    try {
      if (isFav) { await api.delete(`/account/favorites/${m.id}`); setFavorites((prev) => prev.filter((x) => x !== m.id)); toast(t("Removed from favorites.", "أُزيل من المفضلة."), "info"); }
      else { await api.post(`/account/favorites/${m.id}`); setFavorites((prev) => [...prev, m.id]); toast(t("Added to favorites.", "أُضيف إلى المفضلة."), "success"); }
    } catch (e) { toast(errorMessage(e).message, "error"); }
    finally { setFavBusy(null); }
  }

  async function saveDevice() {
    if (!saveTarget) return;
    setSaving(true);
    try {
      await api.post("/account/saved-devices", { device_model_id: saveTarget.id, nickname: nickname.trim(), serial_note: serialNote.trim() });
      setSavedIds((prev) => prev.includes(saveTarget.id) ? prev : [...prev, saveTarget.id]);
      toast(t("Device saved to your profile.", "حُفظ الجهاز في ملفك الشخصي."), "success");
      setSaveTarget(null); setNickname(""); setSerialNote("");
    } catch (e) { toast(errorMessage(e).message, "error"); }
    finally { setSaving(false); }
  }

  const activeCat = categories.find((c) => c.slug === category);

  return (
    <div className="page library-page">
      <div className="page-head">
        <div><span className="eyebrow">{t("DEVICE LIBRARY", "مكتبة الأجهزة")}</span><h1>{t("Supported devices", "الأجهزة المدعومة")}</h1><p>{t("Only the models listed here are supported. Each model maps to a representative educational 3D asset and its inspectable components.", "الطرازات المذكورة هنا فقط مدعومة. يرتبط كل طراز بأصل ثلاثي الأبعاد تعليمي تمثيلي ومكوناته القابلة للفحص.")}</p></div>
        <div className="library-count"><strong>{n(allModels.length)}</strong><span>{t("supported models", "طرازاً مدعوماً")}</span></div>
      </div>

      <div className="library-toolbar glass">
        <div className="library-search"><Icon name="search" size={18} /><input value={query} onChange={(e) => { setQuery(e.target.value); }} onKeyDown={(e) => { if (e.key === "Enter") setCategory(category); }} placeholder={t("Search by brand, model, category or component (e.g. battery, radiator)…", "ابحث بالعلامة أو الطراز أو الفئة أو المكون (مثل البطارية، الرادياتير)…")} /></div>
        <div className="filter-chips">
          <button className={`chip-select ${category === "all" ? "selected" : ""}`} onClick={() => setCategory("all")}>{t("All", "الكل")} <small>{n(allModels.length)}</small></button>
          {categories.map((c) => (
            <button key={c.slug} className={`chip-select ${category === c.slug ? "selected" : ""}`} onClick={() => setCategory(c.slug)}>{tl(c.name_en, c.name_ar)} <small>{n(c.models.length)}</small></button>
          ))}
        </div>
      </div>

      {activeCat && <p className="category-desc"><Icon name="info" size={15} /> {tl(activeCat.description_en, activeCat.description_ar)}</p>}

      {loading ? (
        <SkeletonRegion className="device-grid" label={t("Loading device catalog…", "جارٍ تحميل كتالوج الأجهزة…")}>
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="device-card glass">
              <div className="device-card-art"><Skeleton className="skeleton-card-art" /></div>
              <div className="skeleton-device-body">
                <Skeleton w={72} h={9} />
                <Skeleton className="skeleton-line lg" w="62%" />
                <Skeleton className="skeleton-line" w="44%" />
                <div className="skeleton-tags"><Skeleton className="skeleton-chip" /><Skeleton className="skeleton-chip" /></div>
                <div className="skeleton-actions"><Skeleton className="skeleton-btn" /><Skeleton className="skeleton-btn" /></div>
              </div>
            </div>
          ))}
        </SkeletonRegion>
      ) : error ? <ErrorBox message={error} onRetry={load} /> : filtered.length === 0 ? (
        <div className="glass"><EmptyState icon="search" title={t("No supported model matches your search", "لا يوجد طراز مدعوم يطابق بحثك")} text={t("Try another term or clear the filters. Unsupported devices are not listed.", "جرّب كلمة أخرى أو امسح عوامل التصفية. الأجهزة غير المدعومة غير مدرجة.")} action={<button className="btn ghost" onClick={() => { setQuery(""); setCategory("all"); }}>{t("Clear filters", "مسح عوامل التصفية")}</button>} /></div>
      ) : (
        <div className="device-grid">
          {filtered.map((m) => {
            const isFav = favorites.includes(m.id);
            const isSaved = savedIds.includes(m.id);
            const cat = categories.find((c) => c.slug === m.category_slug);
            return (
              <article key={m.id} className="device-card glass">
                <div className="device-card-art">
                  <CategoryArt slug={m.category_slug} previewUrl={m.asset?.preview_url} label={m.name} />
                  <button className={`fav-btn ${isFav ? "active" : ""}`} onClick={() => toggleFavorite(m)} disabled={favBusy === m.id} aria-label={isFav ? t("Remove favorite", "إزالة من المفضلة") : t("Add favorite", "إضافة للمفضلة")} title={isFav ? t("Remove favorite", "إزالة من المفضلة") : t("Add favorite", "إضافة للمفضلة")}>
                    {favBusy === m.id ? <Spinner size={15} /> : <Icon name="star" size={17} />}
                  </button>
                  <span className="device-cat-tag">{tl(cat?.name_en, cat?.name_ar, m.category_slug)}</span>
                </div>
                <div className="device-card-body">
                  <span className="eyebrow">{m.manufacturer_name}</span>
                  <h3>{m.name}</h3>
                  <p className="device-version">{t("Version", "الإصدار")}: {m.version || "—"} {m.release_year ? `· ${m.release_year}` : ""}</p>
                  <div className="device-tags">
                    <span className="badge outline-cyan"><Icon name="cube" size={12} /> {t("Representative 3D", "3D تمثيلي")}</span>
                    <span className="badge outline-slate">{n(m.components.length)} {t("components", "مكوناً")}</span>
                    {isSaved && <span className="badge outline-green"><Icon name="check" size={12} /> {t("Saved", "محفوظ")}</span>}
                  </div>
                  <div className="device-actions">
                    <button className="btn primary small" onClick={() => navigate(`/lab?model=${m.id}`)}><Icon name="cube" size={15} /> {t("Open 3D", "افتح 3D")}</button>
                    <button className="btn ghost small" onClick={() => navigate(`/diagnose?model=${m.id}`)}><Icon name="diagnose" size={15} /> {t("Diagnose", "شخّص")}</button>
                    <button className="btn ghost small icon-only" onClick={() => setDetail(m)} title={t("Model details", "تفاصيل الطراز")} aria-label={t("Model details", "تفاصيل الطراز")}><Icon name="info" size={16} /></button>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      )}

      <Modal open={Boolean(detail)} onClose={() => setDetail(null)} title={detail ? `${detail.manufacturer_name} ${detail.name}` : ""} wide>
        {detail && (
          <div className="model-detail">
            <div className="model-detail-top">
              <CategoryArt slug={detail.category_slug} previewUrl={detail.asset?.preview_url} label={detail.name} />
              <div>
                <span className="eyebrow">{t("SUPPORTED CATALOG MODEL", "طراز مدعوم في الكتالوج")}</span>
                <h3>{detail.manufacturer_name} {detail.name} <small>{detail.version}</small></h3>
                <p>{tl(detail.notes_en, detail.notes_ar)}</p>
                <div className="device-tags">
                  <span className="badge outline-cyan">{t("Representative 3D asset v", "أصل 3D تمثيلي v")}{detail.asset?.version}</span>
                  <span className="badge outline-slate">{detail.asset?.license}</span>
                </div>
              </div>
            </div>
            <div className="detail-actions">
              <button className="btn primary small" onClick={() => { const id = detail.id; setDetail(null); navigate(`/lab?model=${id}`); }}><Icon name="cube" size={15} /> {t("Open in 3D Lab", "افتح في المختبر")}</button>
              <button className="btn ghost small" onClick={() => { const id = detail.id; setDetail(null); navigate(`/diagnose?model=${id}`); }}><Icon name="diagnose" size={15} /> {t("Diagnose this model", "شخّص هذا الطراز")}</button>
              <button className="btn ghost small" onClick={() => { setSaveTarget(detail); setDetail(null); }}><Icon name="plus" size={15} /> {t("Save to my devices", "احفظ في أجهزتي")}</button>
              <button className="btn ghost small" onClick={() => toggleFavorite(detail)}><Icon name="star" size={15} /> {favorites.includes(detail.id) ? t("Remove favorite", "إزالة من المفضلة") : t("Add favorite", "إضافة للمفضلة")}</button>
            </div>
            <div className="component-preview-list">
              {detail.components.map((c) => (
                <div className="component-preview-row" key={c.slug}>
                  <span className={`pick-dot ${(c.specs?.role || "internal") === "shell" ? "shell" : "inner"}`} />
                  <div><strong>{tl(c.name_en, c.name_ar)}</strong><p>{tl(c.description_en, c.description_ar)}</p></div>
                  {c.safety_tags.length > 0 && <span className="badge outline-amber"><Icon name="alert" size={11} /> {t("Safety tag", "تصنيف سلامة")}</span>}
                </div>
              ))}
            </div>
          </div>
        )}
      </Modal>

      <Modal open={Boolean(saveTarget)} onClose={() => setSaveTarget(null)} title={t("Save device to your profile", "احفظ الجهاز في ملفك")}>
        {saveTarget && (
          <div className="form-col">
            <p className="muted">{saveTarget.manufacturer_name} {saveTarget.name} · {saveTarget.version}</p>
            <label className="field"><span>{t("Nickname (optional)", "اسم مستعار (اختياري)")}</span><input value={nickname} onChange={(e) => setNickname(e.target.value)} maxLength={120} placeholder={t("e.g. My work phone", "مثال: هاتف العمل")} /></label>
            <label className="field"><span>{t("Serial or note (optional)", "الرقم التسلسلي أو ملاحظة (اختياري)")}</span><input value={serialNote} onChange={(e) => setSerialNote(e.target.value)} maxLength={200} placeholder={t("Keep this short. Do not store sensitive data.", "اجعلها قصيرة. لا تخزن بيانات حساسة.")} /></label>
            <div className="row-end"><button className="btn ghost" onClick={() => setSaveTarget(null)}>{t("Cancel", "إلغاء")}</button><button className="btn primary" onClick={saveDevice} disabled={saving}>{saving ? <Spinner size={16} /> : <Icon name="check" size={16} />} {t("Save device", "احفظ الجهاز")}</button></div>
          </div>
        )}
      </Modal>
    </div>
  );
}
