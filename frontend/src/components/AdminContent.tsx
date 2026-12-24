import { useState } from "react";
import { api, errorMessage } from "../api";
import { useLoad } from "../hooks";
import { useI18n } from "../i18n";
import { useToast } from "../store";
import { Icon } from "./Icons";
import { EmptyState, ErrorBox, LoadingBlock, Modal, Spinner } from "./UI";

interface AdminArticle {
  id: number; slug: string; category: string; title_en: string; title_ar: string;
  summary_en: string; summary_ar: string; body_en?: string; body_ar?: string;
  tags: string[]; published: boolean; reference_count: number; updated_at: string;
}
interface AdminAsset {
  id: number; asset_uid: string; name: string; category_id: number; file_url: string; preview_url: string; version: string;
  license: string; is_representative: boolean;
  asset_metadata: { nodes?: string[]; polygons?: number }; versions: { id: number; version: string; polygon_count: number; created_at: string }[];
}
interface CatOption { id: number; slug: string; name_en: string; name_ar: string }

const EMPTY_ARTICLE = { slug: "", category: "general", title_en: "", title_ar: "", summary_en: "", summary_ar: "", body_en: "", body_ar: "", tags: "", published: true };

export function KnowledgeTab() {
  const { t, tl, date } = useI18n();
  const toast = useToast((s) => s.push);
  const { data, loading, error, reload } = useLoad<{ articles: AdminArticle[] }>("/admin/knowledge");
  const [form, setForm] = useState<typeof EMPTY_ARTICLE | null>(null);
  const [editingSlug, setEditingSlug] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  function openCreate() { setEditingSlug(null); setForm({ ...EMPTY_ARTICLE }); }
  async function openEdit(slug: string) {
    try {
      const a = await api.get<{ articles: AdminArticle[] }>(`/admin/knowledge`);
      const found = a.articles.find((x) => x.slug === slug);
      if (found) { setEditingSlug(slug); setForm({ slug: found.slug, category: found.category, title_en: found.title_en, title_ar: found.title_ar, summary_en: found.summary_en, summary_ar: found.summary_ar, body_en: found.body_en || "", body_ar: found.body_ar || "", tags: (found.tags || []).join(", "), published: found.published }); }
    } catch (e) { toast(errorMessage(e).message, "error"); }
  }
  async function save() {
    if (!form) return;
    setSaving(true);
    try {
      const payload = { ...form, tags: form.tags.split(",").map((x) => x.trim()).filter(Boolean) };
      if (editingSlug) await api.put(`/admin/knowledge/${editingSlug}`, payload);
      else await api.post("/admin/knowledge", payload);
      toast(editingSlug ? t("Article updated.", "حُدّثت المقالة.") : t("Article created.", "أُنشئت المقالة."), "success");
      setForm(null); setEditingSlug(null); await reload(true);
    } catch (e) { toast(errorMessage(e).message, "error"); }
    finally { setSaving(false); }
  }

  if (loading && !data) return <LoadingBlock label={t("Loading knowledge articles…", "جارٍ تحميل المقالات…")} />;
  if (error && !data) return <ErrorBox message={error} onRetry={() => reload()} />;
  return (
    <div className="admin-tab">
      <div className="section-head compact">
        <div><h2>{t("Knowledge articles", "مقالات المعرفة")}</h2><p className="muted small">{t("Create, edit and publish bilingual technical articles. Existing source references are kept on edits.", "أنشئ وحرّر وانشر مقالات فنية ثنائية اللغة. تُحفظ مراجع المصدر الحالية عند التحرير.")}</p></div>
        <button className="btn primary small" onClick={openCreate}><Icon name="plus" size={15} /> {t("New article", "مقالة جديدة")}</button>
      </div>
      <div className="table-wrap glass">
        <table className="data-table">
          <thead><tr><th>Slug</th><th>{t("Title", "العنوان")}</th><th>{t("Category", "الفئة")}</th><th>{t("Status", "الحالة")}</th><th>{t("Refs", "المراجع")}</th><th>{t("Updated", "التحديث")}</th><th /></tr></thead>
          <tbody>
            {(data?.articles || []).map((a) => (
              <tr key={a.id}>
                <td><code>{a.slug}</code></td>
                <td><strong>{a.title_en}</strong><br /><small className="muted" dir="rtl">{a.title_ar}</small></td>
                <td><span className="badge outline-slate">{a.category}</span></td>
                <td>{a.published ? <span className="badge status-green"><i />{t("Published", "منشور")}</span> : <span className="badge status-slate">{t("Draft", "مسودة")}</span>}</td>
                <td>{a.reference_count}</td>
                <td>{date(a.updated_at, { dateStyle: "medium" })}</td>
                <td><button className="btn ghost small" onClick={() => openEdit(a.slug)}><Icon name="settings" size={14} /> {t("Edit", "تحرير")}</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Modal open={Boolean(form)} onClose={() => setForm(null)} title={editingSlug ? t("Edit article", "تحرير المقالة") : t("New knowledge article", "مقالة معرفة جديدة")} wide>
        {form && (
          <div className="form-col admin-form">
            <div className="form-row-2">
              <label className="field"><span>Slug</span><input value={form.slug} onChange={(e) => setForm({ ...form, slug: e.target.value })} placeholder="lowercase-with-hyphens" dir="ltr" disabled={Boolean(editingSlug)} /></label>
              <label className="field"><span>{t("Category", "الفئة")}</span><select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>{["general", "smartphone", "laptop", "car", "refrigerator"].map((c) => <option key={c} value={c}>{c}</option>)}</select></label>
            </div>
            <div className="form-row-2">
              <label className="field"><span>Title (English)</span><input value={form.title_en} onChange={(e) => setForm({ ...form, title_en: e.target.value })} dir="ltr" /></label>
              <label className="field"><span>العنوان (العربية)</span><input value={form.title_ar} onChange={(e) => setForm({ ...form, title_ar: e.target.value })} dir="rtl" /></label>
            </div>
            <div className="form-row-2">
              <label className="field"><span>Summary (English)</span><textarea rows={2} value={form.summary_en} onChange={(e) => setForm({ ...form, summary_en: e.target.value })} dir="ltr" /></label>
              <label className="field"><span>الملخص (العربية)</span><textarea rows={2} value={form.summary_ar} onChange={(e) => setForm({ ...form, summary_ar: e.target.value })} dir="rtl" /></label>
            </div>
            <div className="form-row-2">
              <label className="field"><span>Body (English)</span><textarea rows={6} value={form.body_en} onChange={(e) => setForm({ ...form, body_en: e.target.value })} dir="ltr" /></label>
              <label className="field"><span>النص (العربية)</span><textarea rows={6} value={form.body_ar} onChange={(e) => setForm({ ...form, body_ar: e.target.value })} dir="rtl" /></label>
            </div>
            <div className="form-row-2">
              <label className="field"><span>{t("Tags (comma separated)", "الوسوم (مفصولة بفواصل)")}</span><input value={form.tags} onChange={(e) => setForm({ ...form, tags: e.target.value })} /></label>
              <label className="check-row compact"><input type="checkbox" checked={form.published} onChange={(e) => setForm({ ...form, published: e.target.checked })} /><span>{t("Published (visible in Knowledge Center and used for AI retrieval)", "منشور (يظهر في مركز المعرفة ويُستخدم لاسترجاع المعرفة)")}</span></label>
            </div>
            <p className="tiny muted">{t("Do not paste copyrighted text or invented specifications. Reference external sources instead.", "لا تلصق نصوصاً محمية بحقوق النشر أو مواصفات مختلقة. استشهد بالمصادر الخارجية بدلاً من ذلك.")}</p>
            <div className="row-end"><button className="btn ghost" onClick={() => setForm(null)}>{t("Cancel", "إلغاء")}</button><button className="btn primary" onClick={save} disabled={saving || !form.slug || !form.title_en || !form.title_ar || form.body_en.length < 10 || form.body_ar.length < 10}>{saving ? <Spinner size={16} /> : <Icon name="check" size={16} />} {t("Save article", "حفظ المقالة")}</button></div>
          </div>
        )}
      </Modal>
    </div>
  );
}

const EMPTY_MODEL = { category_id: 0, manufacturer_name: "", name: "", slug: "", version: "", release_year: "", asset_id: 0, notes_en: "", notes_ar: "" };

export function CatalogTab() {
  const { t, n } = useI18n();
  const toast = useToast((s) => s.push);
  const assets = useLoad<{ assets: AdminAsset[] }>("/admin/assets");
  const cats = useLoad<{ categories: CatOption[] }>("/catalog/categories");
  const [checks, setChecks] = useState<Record<number, { ok: boolean; checks: { check: string; ok: boolean; detail: string }[] }>>({});
  const [validating, setValidating] = useState<number | null>(null);
  const [modelForm, setModelForm] = useState<typeof EMPTY_MODEL | null>(null);
  const [savingModel, setSavingModel] = useState(false);

  async function validate(id: number) {
    setValidating(id);
    try {
      const res = await api.post<{ asset_id: number; ok: boolean; checks: { check: string; ok: boolean; detail: string }[] }>(`/admin/assets/${id}/validate`);
      setChecks((prev) => ({ ...prev, [id]: res }));
      toast(res.ok ? t("Asset passed all validation checks.", "اجتاز الأصل جميع فحوص التحقق.") : t("Asset validation found problems.", "وجد التحقق من الأصل مشكلات."), res.ok ? "success" : "error");
    } catch (e) { toast(errorMessage(e).message, "error"); }
    finally { setValidating(null); }
  }
  async function saveModel() {
    if (!modelForm) return;
    setSavingModel(true);
    try {
      await api.post("/admin/models", { ...modelForm, release_year: modelForm.release_year ? Number(modelForm.release_year) : null });
      toast(t("Device model added to the supported catalog.", "أُضيف طراز الجهاز إلى الكتالوج المدعوم."), "success");
      setModelForm(null);
    } catch (e) { toast(errorMessage(e).message, "error"); }
    finally { setSavingModel(false); }
  }
  function openModel() {
    const firstCat = cats.data?.categories[0]?.id || 0;
    const firstAsset = assets.data?.assets.find((a) => a.category_id === firstCat)?.id || assets.data?.assets[0]?.id || 0;
    setModelForm({ ...EMPTY_MODEL, category_id: firstCat, asset_id: firstAsset });
  }
  function onCategoryChange(id: number) {
    if (!modelForm) return;
    const asset = assets.data?.assets.find((a) => a.category_id === id) || assets.data?.assets.find((a) => a.category_id === modelForm.category_id);
    setModelForm({ ...modelForm, category_id: id, asset_id: asset?.id || modelForm.asset_id });
  }

  if ((assets.loading && !assets.data) || (cats.loading && !cats.data)) return <LoadingBlock label={t("Loading 3D assets…", "جارٍ تحميل الأصول ثلاثية الأبعاد…")} />;
  if (assets.error && !assets.data) return <ErrorBox message={assets.error} onRetry={() => assets.reload()} />;

  return (
    <div className="admin-tab">
      <div className="section-head compact">
        <div><h2>{t("3D assets & catalog", "الأصول ثلاثية الأبعاد والكتالوج")}</h2><p className="muted small">{t("Validate GLB integrity, polygon budget, materials and component node names. New GLB versions are checked before they are accepted.", "تحقق من سلامة GLB وميزانية المضلعات والمواد وأسماء عقد المكونات. تُفحص إصدارات GLB الجديدة قبل قبولها.")}</p></div>
        <button className="btn primary small" onClick={openModel}><Icon name="plus" size={15} /> {t("Add device model", "أضف طراز جهاز")}</button>
      </div>
      <div className="asset-admin-grid">
        {(assets.data?.assets || []).map((a) => {
          const res = checks[a.id];
          const cat = cats.data?.categories.find((c) => c.id === a.category_id);
          return (
            <section key={a.id} className="asset-admin-card glass">
              <div className="asset-admin-head">
                <div><code>{a.asset_uid}</code><h3>{a.name}</h3><span className="muted small">{cat ? `${cat.name_en} / ${cat.name_ar}` : a.category_id} · v{a.version}</span></div>
                <button className="btn ghost small" onClick={() => validate(a.id)} disabled={validating === a.id}>{validating === a.id ? <Spinner size={14} /> : <Icon name="shield" size={15} />} {t("Validate", "تحقق")}</button>
              </div>
              <div className="asset-facts">
                <span><small>{t("File", "الملف")}</small><code>{a.file_url}</code></span>
                <span><small>{t("Polygons", "المضلعات")}</small><strong>{n(a.asset_metadata?.polygons || 0)}</strong></span>
                <span><small>{t("Nodes", "العقد")}</small><strong>{n(a.asset_metadata?.nodes?.length || 0)}</strong></span>
                <span><small>{t("Representative", "تمثيلي")}</small><strong>{a.is_representative ? t("Yes", "نعم") : t("No", "لا")}</strong></span>
                <span className="wide"><small>{t("License", "الترخيص")}</small><strong>{a.license}</strong></span>
              </div>
              {res && (
                <div className={`validation-result ${res.ok ? "ok" : "fail"}`}>
                  <strong><Icon name={res.ok ? "check" : "alert"} size={15} /> {res.ok ? t("All checks passed", "اجتازت جميع الفحوص") : t("Validation failed", "فشل التحقق")}</strong>
                  <ul>{res.checks.map((c, i) => <li key={i} className={c.ok ? "ok" : "fail"}><Icon name={c.ok ? "check" : "close"} size={12} /><span><code>{c.check}</code> — {c.detail}</span></li>)}</ul>
                </div>
              )}
              <div className="asset-versions"><small>{t("Recorded versions", "الإصدارات المسجلة")}: {a.versions.map((v) => `v${v.version} (${n(v.polygon_count)} tris)`).join(" · ") || "—"}</small></div>
            </section>
          );
        })}
        {!assets.data?.assets.length && <div className="glass"><EmptyState icon="cube" title={t("No 3D assets yet", "لا توجد أصول ثلاثية الأبعاد بعد")} /></div>}
      </div>

      <Modal open={Boolean(modelForm)} onClose={() => setModelForm(null)} title={t("Add a supported device model", "أضف طراز جهاز مدعوماً")} wide>
        {modelForm && (
          <div className="form-col admin-form">
            <p className="muted small">{t("The new model reuses the component structure of its category and the selected GLB asset. Only add models that the asset really represents.", "يعيد الطراز الجديد استخدام بنية مكونات فئته وأصل GLB المحدد. أضف فقط الطرازات التي يمثلها الأصل فعلاً.")}</p>
            <div className="form-row-2">
              <label className="field"><span>{t("Category", "الفئة")}</span><select value={modelForm.category_id} onChange={(e) => onCategoryChange(Number(e.target.value))}>{(cats.data?.categories || []).map((c) => <option key={c.id} value={c.id}>{c.name_en}</option>)}</select></label>
              <label className="field"><span>{t("3D asset", "الأصل ثلاثي الأبعاد")}</span><select value={modelForm.asset_id} onChange={(e) => setModelForm({ ...modelForm, asset_id: Number(e.target.value) })}>{(assets.data?.assets || []).map((a) => <option key={a.id} value={a.id}>{a.name} (v{a.version})</option>)}</select></label>
            </div>
            <div className="form-row-2">
              <label className="field"><span>{t("Manufacturer", "الشركة المصنعة")}</span><input value={modelForm.manufacturer_name} onChange={(e) => setModelForm({ ...modelForm, manufacturer_name: e.target.value })} placeholder="e.g. Apple" /></label>
              <label className="field"><span>{t("Model name", "اسم الطراز")}</span><input value={modelForm.name} onChange={(e) => setModelForm({ ...modelForm, name: e.target.value, slug: e.target.value.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") })} placeholder="e.g. iPhone 14" /></label>
            </div>
            <div className="form-row-2">
              <label className="field"><span>Slug</span><input value={modelForm.slug} onChange={(e) => setModelForm({ ...modelForm, slug: e.target.value })} dir="ltr" /></label>
              <label className="field"><span>{t("Version / variant", "الإصدار / النسخة")}</span><input value={modelForm.version} onChange={(e) => setModelForm({ ...modelForm, version: e.target.value })} /></label>
            </div>
            <div className="form-row-2">
              <label className="field"><span>{t("Release year", "سنة الإصدار")}</span><input type="number" value={modelForm.release_year} onChange={(e) => setModelForm({ ...modelForm, release_year: e.target.value })} placeholder="2024" /></label>
              <label className="field"><span>{t("Notes (English, optional)", "ملاحظات (إنجليزي، اختياري)")}</span><input value={modelForm.notes_en} onChange={(e) => setModelForm({ ...modelForm, notes_en: e.target.value })} /></label>
            </div>
            <label className="field"><span>{t("Notes (Arabic, optional)", "ملاحظات (عربي، اختياري)")}</span><input value={modelForm.notes_ar} onChange={(e) => setModelForm({ ...modelForm, notes_ar: e.target.value })} dir="rtl" /></label>
            <div className="row-end"><button className="btn ghost" onClick={() => setModelForm(null)}>{t("Cancel", "إلغاء")}</button><button className="btn primary" onClick={saveModel} disabled={savingModel || !modelForm.name || !modelForm.slug || !modelForm.manufacturer_name || !modelForm.category_id || !modelForm.asset_id}>{savingModel ? <Spinner size={16} /> : <Icon name="check" size={16} />} {t("Add supported model", "أضف الطراز المدعوم")}</button></div>
          </div>
        )}
      </Modal>
    </div>
  );
}
