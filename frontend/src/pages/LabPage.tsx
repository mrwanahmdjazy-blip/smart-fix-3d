import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api, errorMessage, saveBlob } from "../api";
import { Icon, type IconName } from "../components/Icons";
import { CategoryArt, ConfidenceBar, ErrorBox, ErrorBoundary, LoadingBlock, Skeleton, SkeletonRegion, Spinner } from "../components/UI";
import { useI18n } from "../i18n";
import { pushRecentModel, useAuth, useToast } from "../store";
import type { CategoryInfo, ComponentInfo, DeviceModelInfo, DiagnosticOut } from "../types";
import Viewer3D, { type CameraPreset, type SuspectMarker, type ViewMode } from "../viewer/Viewer3D";

const MODES: { id: ViewMode; icon: IconName; en: string; ar: string }[] = [
  { id: "normal", icon: "cube", en: "Normal", ar: "عادي" },
  { id: "exploded", icon: "layers", en: "Exploded", ar: "مفكك" },
  { id: "cutaway", icon: "cut", en: "Cutaway", ar: "مقطوع" },
  { id: "xray", icon: "scan", en: "X-Ray", ar: "أشعة سينية" },
  { id: "internal", icon: "eye", en: "Internal", ar: "داخلي" },
  { id: "isolated", icon: "focus", en: "Isolate", ar: "عزل" },
];

const PRESETS: { id: CameraPreset; en: string; ar: string }[] = [
  { id: "iso", en: "3/4 view", ar: "زاوية 3/4" },
  { id: "front", en: "Front", ar: "أمامي" },
  { id: "side", en: "Side", ar: "جانبي" },
  { id: "top", en: "Top", ar: "علوي" },
];

const MODE_HINT: Record<ViewMode, { en: string; ar: string }> = {
  normal: { en: "Exterior view. Internal parts are hidden.", ar: "العرض الخارجي. المكونات الداخلية مخفية." },
  exploded: { en: "Parts separate along the device axis so every part is visible. Shell parts stay solid.", ar: "تنفصل القطع على طول محور الجهاز لتظهر كل قطعة بوضوح. تبقى الأجزاء الخارجية صلبة." },
  cutaway: { en: "A clipping plane removes part of the model to reveal the inside. Rotate to see the cut.", ar: "يزيل مستوى القطع جزءاً من النموذج لكشف الداخل. أدر النموذج لرؤية القطع." },
  xray: { en: "Translucent lime style with visible edges.", ar: "نمط أخضر شفاف مع إظهار الحواف." },
  internal: { en: "Internal parts are solid and the outer shell is ghosted.", ar: "المكونات الداخلية صلبة والغلاف الخارجي شبه شفاف." },
  isolated: { en: "Only the selected component is solid. Other parts are ghosted.", ar: "المكون المحدد فقط صلب وبقية الأجزاء شبه شفافة." },
};

function dataUrlToBlob(dataUrl: string): Blob {
  const [head, body] = dataUrl.split(",");
  const mime = /data:([^;]+)/.exec(head)?.[1] || "image/png";
  const bin = atob(body);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return new Blob([bytes], { type: mime });
}

export default function LabPage() {
  const { t, tl, lang, n, date } = useI18n();
  const [params, setParams] = useSearchParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const toast = useToast((s) => s.push);
  const modelId = Number(params.get("model") || 0);
  const diagId = Number(params.get("diag") || 0);
  const [categories, setCategories] = useState<CategoryInfo[]>([]);
  const [model, setModel] = useState<DeviceModelInfo | null>(null);
  const [diag, setDiag] = useState<DiagnosticOut | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [mode, setMode] = useState<ViewMode>("normal");
  const [preset, setPreset] = useState<CameraPreset>("iso");
  const [resetSignal, setResetSignal] = useState(0);
  const [selectedSlug, setSelectedSlug] = useState<string | null>(null);
  const [savingShot, setSavingShot] = useState(false);
  const [viewerKey, setViewerKey] = useState(0);
  const captureRef = useRef<(() => string | null) | null>(null);
  const viewerWrapRef = useRef<HTMLDivElement>(null);

  const applyModel = useCallback((m: DeviceModelInfo, d: DiagnosticOut | null, preferredSlug?: string | null) => {
    setModel(m);
    setDiag(d);
    const affected = d?.result?.affected_components || [];
    const first = affected.find((c) => c.component_slug === preferredSlug)?.component_slug || affected[0]?.component_slug || null;
    setMode(affected.length ? "exploded" : "normal");
    setSelectedSlug(first);
    setPreset("iso");
    setResetSignal((x) => x + 1);
    setViewerKey((x) => x + 1);
    pushRecentModel({ id: m.id, name: m.name, manufacturer: m.manufacturer_name, category_slug: m.category_slug, version: m.version, preview_url: m.asset?.preview_url || "" });
  }, []);

  const load = useCallback(async () => {
    setLoading(true); setError("");
    try {
      if (!modelId) {
        const res = await api.get<{ categories: CategoryInfo[] }>("/catalog/categories");
        setCategories(res.categories);
        setModel(null);
        return;
      }
      const m = await api.get<DeviceModelInfo>(`/catalog/models/${modelId}`);
      let d: DiagnosticOut | null = null;
      if (diagId) {
        try {
          d = await api.get<DiagnosticOut>(`/diagnostics/${diagId}`);
          if (d.device_model_id !== m.id) d = null;
        } catch (e) {
          const info = errorMessage(e);
          toast(info.message, "error");
        }
      }
      applyModel(m, d, params.get("component"));
    } catch (e) { setError(errorMessage(e).message); }
    finally { setLoading(false); }
  }, [modelId, diagId, params, applyModel, navigate, toast]);

  useEffect(() => { load(); }, [load]);

  const selectedComp: ComponentInfo | null = useMemo(() => model?.components.find((c) => c.slug === selectedSlug) || null, [model, selectedSlug]);
  const suspects: SuspectMarker[] = useMemo(() => (diag?.result?.affected_components || []).filter((c) => model?.components.some((x) => x.slug === c.component_slug)).map((c) => ({ slug: c.component_slug, confidence: c.confidence })), [diag, model]);

  function handleSelect(slug: string | null) {
    if (!slug) {
      setSelectedSlug(null);
      if (mode === "isolated") setMode("internal");
      return;
    }
    setSelectedSlug(slug);
    const comp = model?.components.find((c) => c.slug === slug);
    const role = comp?.specs?.role || "internal";
    if ((mode === "normal" || mode === "isolated" || mode === "exploded") && role === "internal" && mode === "normal") setMode("exploded");
    if (mode === "isolated" && role === "shell") setMode("isolated");
  }

  function selectAndReveal(slug: string) {
    setSelectedSlug(slug);
    const comp = model?.components.find((c) => c.slug === slug);
    if (mode === "normal" && (comp?.specs?.role || "internal") === "internal") setMode("exploded");
    if (mode === "xray" || mode === "cutaway") setMode("exploded");
  }

  function chooseMode(next: ViewMode) {
    if (next === "isolated") {
      if (!selectedSlug) {
        const firstInternal = model?.components.find((c) => (c.specs?.role || "internal") === "internal");
        if (firstInternal) setSelectedSlug(firstInternal.slug);
        setMode("isolated");
        return;
      }
    }
    setMode(next);
  }

  async function screenshot() {
    const dataUrl = captureRef.current?.();
    if (!dataUrl) { toast(t("Could not capture the 3D view. Wait for the model to load.", "تعذر التقاط العرض ثلاثي الأبعاد. انتظر تحميل النموذج."), "error"); return; }
    if (diag) {
      if (diag.screenshots.length >= 4) { toast(t("This report already holds 4 screenshots.", "يحتوي هذا التقرير على 4 لقطات بالفعل."), "info"); return; }
      setSavingShot(true);
      try {
        const updated = await api.post<DiagnosticOut>(`/diagnostics/${diag.id}/screenshots`, { image_data: dataUrl, caption: `${mode} view` });
        setDiag(updated);
        toast(t("3D screenshot saved to the diagnostic report.", "حُفظت اللقطة ثلاثية الأبعاد في تقرير التشخيص."), "success");
      } catch (e) { toast(errorMessage(e).message, "error"); }
      finally { setSavingShot(false); }
    } else {
      saveBlob(dataUrlToBlob(dataUrl), `SMART-FIX-3D-${model?.slug || "model"}-${preset}.png`);
      toast(t("3D view downloaded as PNG.", "تم تنزيل العرض ثلاثي الأبعاد بصيغة PNG."), "success");
    }
  }

  async function toggleFullscreen() {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else await viewerWrapRef.current?.requestFullscreen();
    } catch { toast(t("Fullscreen is not available in this browser.", "ملء الشاشة غير متاح في هذا المتصفح."), "info"); }
  }

  function resetCamera() { setPreset("iso"); setResetSignal((x) => x + 1); }
  function resetAssembly() { setMode(diag?.result?.affected_components?.length ? "exploded" : "normal"); setSelectedSlug(null); resetCamera(); }

  if (loading) return modelId ? (
    <div className="page"><LoadingBlock label={t("Loading 3D laboratory…", "جارٍ تحميل المختبر ثلاثي الأبعاد…")} /></div>
  ) : (
    <div className="page lab-page">
      <SkeletonRegion className="lab-choose-grid" label={t("Loading 3D laboratory…", "جارٍ تحميل المختبر ثلاثي الأبعاد…")}>
        {Array.from({ length: 6 }).map((_, i) => (
          <div key={i} className="skeleton-lab-card">
            <Skeleton className="skeleton-lab-art" />
            <div className="skeleton-lab-body">
              <Skeleton w={60} h={8} />
              <Skeleton className="skeleton-line lg" w="72%" />
              <Skeleton className="skeleton-line sm" w="54%" />
            </div>
          </div>
        ))}
      </SkeletonRegion>
    </div>
  );
  if (error) return <div className="page"><ErrorBox message={error} onRetry={load} /></div>;

  if (!modelId) {
    return (
      <div className="page lab-page">
        <div className="page-head">
          <div><span className="eyebrow">{t("3D LABORATORY", "المختبر ثلاثي الأبعاد")}</span><h1>{t("Choose a model to inspect", "اختر طرازاً لفحصه")}</h1><p>{t("Every viewer loads one representative GLB asset with named, inspectable components. Models are educational, not manufacturer CAD.", "يحمّل كل عارض ملف GLB تمثيلياً واحداً بمكونات مسماة قابلة للفحص. النماذج تعليمية وليست رسومات هندسية من الشركات المصنعة.")}</p></div>
        </div>
        {categories.map((cat) => (
          <section key={cat.slug} className="lab-choose-section">
            <div className="section-head compact"><h2>{tl(cat.name_en, cat.name_ar)}</h2><span className="muted small">{n(cat.models.length)} {t("models", "طرازات")}</span></div>
            <div className="lab-choose-grid">
              {cat.models.map((m) => (
                <button key={m.id} className="lab-choose-card glass" onClick={() => setParams({ model: String(m.id) })}>
                  <CategoryArt slug={cat.slug} previewUrl={m.asset?.preview_url} label={m.name} />
                  <div><span className="eyebrow">{m.manufacturer_name}</span><strong>{m.name}</strong><small>{m.version} · {n(m.components.length)} {t("components", "مكوناً")}</small></div>
                  <span className="choose-arrow"><Icon name="arrow" size={18} /></span>
                </button>
              ))}
            </div>
          </section>
        ))}
      </div>
    );
  }

  if (!model) return <div className="page"><ErrorBox message={t("Model not found.", "الطراز غير موجود.")} onRetry={load} /></div>;

  const assetNote = t(
    "Representative educational 3D model, not manufacturer CAD. Internal layout may differ from the physical device.",
    "نموذج ثلاثي الأبعاد تعليمي تمثيلي وليس رسومات هندسية من الشركة المصنعة. قد يختلف الترتيب الداخلي عن الجهاز الفعلي.",
  );
  const shells = model.components.filter((c) => (c.specs?.role || "internal") === "shell");
  const internals = model.components.filter((c) => (c.specs?.role || "internal") !== "shell");

  return (
    <div className="page lab-page">
      <div className="page-head lab-head">
        <div>
          <Link to="/lab" className="back-link"><Icon name="arrow" size={14} /> {t("All 3D models", "كل النماذج ثلاثية الأبعاد")}</Link>
          <h1>{model.manufacturer_name} {model.name} <small>{model.version}</small></h1>
          <div className="lab-head-meta">
            <span className="badge outline-cyan"><Icon name="cube" size={12} /> {t("Representative 3D model", "نموذج تمثيلي ثلاثي الأبعاد")}</span>
            <span className="badge outline-slate">{t("Asset v", "الأصل v")}{model.asset?.version}</span>
            <span className="badge outline-slate">{n(model.asset?.asset_metadata?.polygons as number || 0)} {t("triangles", "مثلثاً")}</span>
          </div>
        </div>
        <div className="lab-head-actions">
          <button className="btn ghost small" onClick={resetAssembly}><Icon name="refresh" size={15} /> {t("Return to assembly", "العودة للتجميع")}</button>
          <button className="btn primary small" onClick={screenshot} disabled={savingShot}>
            {savingShot ? <Spinner size={15} /> : <Icon name="camera" size={16} />}
            {diag ? t("Save 3D screenshot to report", "احفظ لقطة ثلاثية الأبعاد في التقرير") : t("Download PNG", "تنزيل PNG")}
          </button>
        </div>
      </div>


      {diag && (
        <div className="lab-diag-banner glass">
          <span className="lab-diag-ico"><Icon name="sparkles" size={18} /></span>
          <div>
            <strong>{t("Diagnostic overlay", "طبقة التشخيص")} {diag.report_number} · {date(diag.created_at, { dateStyle: "medium" })}</strong>
            <p>{t("Suspected components are highlighted in amber and linked by an animated path. Confidence is an AI estimate, not a confirmed finding.", "المكونات المشتبه بها مميزة بالكهرماني وتربطها مسارات متحركة. الثقة تقدير من الذكاء الاصطناعي وليست نتيجة مؤكدة.")}</p>
          </div>
          <button className="btn ghost small" onClick={() => navigate(`/history?open=${diag.id}`)}><Icon name="file" size={15} /> {t("Open report", "افتح التقرير")}</button>
        </div>
      )}

      <div className="lab-grid">
        <section className="lab-viewer-col">
          <div className="lab-toolbar glass">
            <div className="mode-group" role="group" aria-label={t("Visualization modes", "أوضاع العرض")}>
              {MODES.map((m) => (
                <button key={m.id} className={`tool-btn ${mode === m.id ? "active" : ""}`} onClick={() => chooseMode(m.id)} title={tl(MODE_HINT[m.id].en, MODE_HINT[m.id].ar)}>
                  <Icon name={m.icon} size={16} /> <span>{tl(m.en, m.ar)}</span>
                </button>
              ))}
            </div>
            <div className="preset-group" role="group" aria-label={t("Camera presets", "إعدادات الكاميرا")}>
              {PRESETS.map((p) => (
                <button key={p.id} className={`tool-btn compact ${preset === p.id ? "active" : ""}`} onClick={() => { setPreset(p.id); setResetSignal((x) => x + 1); }}>{tl(p.en, p.ar)}</button>
              ))}
              <button className="tool-btn compact icon-only" onClick={resetCamera} title={t("Reset camera", "إعادة ضبط الكاميرا")} aria-label={t("Reset camera", "إعادة ضبط الكاميرا")}><Icon name="refresh" size={15} /></button>
              <button className="tool-btn compact icon-only" onClick={toggleFullscreen} title={t("Fullscreen", "ملء الشاشة")} aria-label={t("Fullscreen", "ملء الشاشة")}><Icon name="fullscreen" size={15} /></button>
            </div>
          </div>

          <div className="viewer-wrap glass" ref={viewerWrapRef}>
            <ErrorBoundary
              key={`${model.id}-${model.asset?.file_url}-${viewerKey}`}
              fallback={(retry) => (
                <div className="viewer-error">
                  <Icon name="alert" size={28} />
                  <h3>{t("The 3D model could not be displayed", "تعذر عرض النموذج ثلاثي الأبعاد")}</h3>
                  <p>{t("The GLB file may be missing or damaged. Retry or choose another supported model.", "قد يكون ملف GLB مفقوداً أو تالفاً. أعد المحاولة أو اختر طرازاً مدعوماً آخر.")}</p>
                  <button className="btn primary small" onClick={() => { retry(); setViewerKey((x) => x + 1); }}><Icon name="refresh" size={15} /> {t("Reload viewer", "إعادة تحميل العارض")}</button>
                </div>
              )}
            >
              <Viewer3D
                key={`${model.id}-${model.asset?.file_url}-${viewerKey}`}
                model={model} mode={mode} selectedSlug={selectedSlug} onSelect={handleSelect}
                suspects={suspects} preset={preset} resetSignal={resetSignal} captureRef={captureRef}
              />
            </ErrorBoundary>
            <div className="viewer-hint">
              <span><Icon name="refresh" size={13} /> {t("Drag to rotate", "اسحب للتدوير")}</span>
              <span><Icon name="zoomIn" size={13} /> {t("Scroll / pinch to zoom", "عجلة / قرص للتكبير")}</span>
              <span><Icon name="focus" size={13} /> {t("Two-finger / right-drag to pan", "إصبعان / سحب بالزر الأيمن للتحريك")}</span>
              <span><Icon name="cube" size={13} /> {t("Click a part to inspect", "انقر جزءاً لفحصه")}</span>
            </div>
            <div className="viewer-mode-badge"><Icon name={MODES.find((m) => m.id === mode)?.icon || "cube"} size={14} /> {tl(MODES.find((m) => m.id === mode)?.en, MODES.find((m) => m.id === mode)?.ar)}<small>{tl(MODE_HINT[mode].en, MODE_HINT[mode].ar)}</small></div>
          </div>
          <p className="asset-disclaimer"><Icon name="info" size={14} /> {assetNote}</p>
        </section>

        <aside className="lab-side">
          {selectedComp ? (
            <section className="glass panel comp-panel">
              <div className="comp-panel-head">
                <div>
                  <span className="eyebrow">{((selectedComp.specs?.role || "internal") === "shell" ? t("EXTERNAL COMPONENT", "مكون خارجي") : t("INTERNAL COMPONENT", "مكون داخلي"))}</span>
                  <h2>{tl(selectedComp.name_en, selectedComp.name_ar)}</h2>
                </div>
                <button className="icon-btn" onClick={() => handleSelect(null)} aria-label={t("Close component details", "إغلاق تفاصيل المكون")}><Icon name="close" size={18} /></button>
              </div>
              {suspects.find((s) => s.slug === selectedComp.slug) && (
                <div className="comp-suspect">
                  <span className="badge status-amber"><i /> {t("Suspected in this diagnosis", "مشتبه به في هذا التشخيص")}</span>
                  <ConfidenceBar value={suspects.find((s) => s.slug === selectedComp.slug)!.confidence} />
                </div>
              )}
              <p className="comp-desc">{tl(selectedComp.description_en, selectedComp.description_ar)}</p>

              {selectedComp.safety_tags.length > 0 && (
                <div className="comp-safety">
                  <strong><Icon name="alert" size={15} /> {t("Safety tags", "تصنيفات السلامة")}</strong>
                  <div className="chip-row wrap">{selectedComp.safety_tags.map((tag) => <span key={tag} className="tag warn">{tag.replace(/_/g, " ")}</span>)}</div>
                  <p className="tiny">{t("Components with safety tags need a qualified technician for hands-on work.", "المكونات ذات تصنيفات السلامة تحتاج فنياً مؤهلاً للعمل المباشر.")}</p>
                </div>
              )}

              <div className="spec-table">
                <h3>{t("Specifications & notes", "المواصفات والملاحظات")}</h3>
                {Object.entries((selectedComp.specs?.[lang] as Record<string, string> | undefined) || {}).map(([k, v]) => (
                  <div className="spec-row" key={k}><span>{k}</span><strong>{v}</strong></div>
                ))}
                <div className="spec-row"><span>{t("Asset node", "عقدة الأصل")}</span><code>{selectedComp.node_name}</code></div>
              </div>
              <p className="tiny muted">{t("Specifications are general educational notes. They are not manufacturer documentation for this exact unit.", "المواصفات ملاحظات تعليمية عامة وليست وثائق الشركة المصنعة لهذه الوحدة تحديداً.")}</p>

              {selectedComp.related_slugs.filter((s) => model.components.some((c) => c.slug === s)).length > 0 && (
                <div className="related-block">
                  <h3>{t("Related components", "مكونات ذات صلة")}</h3>
                  <div className="chip-row wrap">
                    {selectedComp.related_slugs.filter((s) => model.components.some((c) => c.slug === s)).map((s) => {
                      const c = model.components.find((x) => x.slug === s)!;
                      return <button key={s} className="chip-btn" onClick={() => selectAndReveal(s)}>{tl(c.name_en, c.name_ar)} <Icon name="arrow" size={12} /></button>;
                    })}
                  </div>
                </div>
              )}

              <div className="comp-actions">
                <button className={`btn ${mode === "isolated" ? "primary" : "ghost"} wide`} onClick={() => { setSelectedSlug(selectedComp.slug); setMode(mode === "isolated" ? "exploded" : "isolated"); }}>
                  <Icon name="focus" size={16} /> {mode === "isolated" ? t("Exit isolation", "إنهاء العزل") : t("Isolate this component", "اعزل هذا المكون")}
                </button>
                <button className="btn ghost wide" onClick={resetAssembly}><Icon name="refresh" size={16} /> {t("Return to complete assembly", "العودة للتجميع الكامل")}</button>
              </div>
            </section>
          ) : (
            <section className="glass panel comp-panel">
              <span className="eyebrow">{t("INSPECTION GUIDE", "دليل الفحص")}</span>
              <h2>{t("Select a component", "اختر مكوناً")}</h2>
              <p className="comp-desc">{t("Switch to Exploded, Internal, X-Ray or Cutaway, then click a part in the viewer. You can also pick a part from the list below.", "انتقل إلى مفكك أو داخلي أو الأشعة السينية أو مقطوع، ثم انقر جزءاً في العارض. يمكنك أيضاً اختيار جزء من القائمة أدناه.")}</p>
              <div className="comp-pick-list">
                {[...internals, ...shells].map((c) => (
                  <button key={c.slug} className="comp-pick" onClick={() => selectAndReveal(c.slug)}>
                    <span className={`pick-dot ${(c.specs?.role || "internal") === "shell" ? "shell" : "inner"}`} />
                    <span>{tl(c.name_en, c.name_ar)}</span>
                    {suspects.find((s) => s.slug === c.slug) && <span className="pick-suspect">{t("suspect", "مشتبه")}</span>}
                    <Icon name="arrow" size={13} />
                  </button>
                ))}
              </div>
            </section>
          )}

          {diag && suspects.length > 0 && (
            <section className="glass panel suspects-panel">
              <span className="eyebrow">{t("DIAGNOSTIC OVERLAY", "طبقة التشخيص")}</span>
              <h3>{t("Suspected components", "المكونات المشتبه بها")}</h3>
              <div className="suspect-list">
                {diag.result.affected_components.map((c, i) => {
                  const comp = model.components.find((x) => x.slug === c.component_slug);
                  if (!comp) return null;
                  return (
                    <button key={c.component_slug} className={`suspect-item ${selectedSlug === c.component_slug ? "active" : ""}`} onClick={() => selectAndReveal(c.component_slug)}>
                      <span className="suspect-num">{n(i + 1)}</span>
                      <span className="suspect-body">
                        <strong>{tl(comp.name_en, comp.name_ar)}</strong>
                        <ConfidenceBar value={c.confidence} showLabel={false} />
                      </span>
                      <span className="suspect-pct">{Math.round(c.confidence * 100)}%</span>
                    </button>
                  );
                })}
              </div>
              <p className="tiny muted">{t("Markers, amber highlights and the animated path show suspected parts only. They do not prove a fault.", "العلامات والتوهج الكهرماني والمسار المتحرك تعرض الأجزاء المشتبه بها فقط ولا تثبت العطل.")}</p>
              {diag.screenshots.length > 0 && <p className="tiny muted">{t("Screenshots saved in report", "لقطات محفوظة في التقرير")}: {n(diag.screenshots.length)} / {n(4)}</p>}
            </section>
          )}

          <section className="glass panel model-note-panel">
            <h3>{t("Supported model", "الطراز المدعوم")}</h3>
            <p className="small">{tl(model.notes_en, model.notes_ar)}</p>
            <p className="tiny muted">{model.asset?.license}</p>
          </section>
        </aside>
      </div>
    </div>
  );
}
