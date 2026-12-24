import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { api, errorMessage, saveBlob } from "../api";
import { Icon, type IconName } from "../components/Icons";
import ReportView from "../components/ReportView";
import { CategoryArt, EmptyState, ErrorBox, LoadingBlock, SafetyBanner, Skeleton, SkeletonRegion, Spinner } from "../components/UI";
import { useI18n } from "../i18n";
import { useAuth, useToast } from "../store";
import type { CategoryInfo, ClarifyResponse, DeviceModelInfo, DiagnosticOut } from "../types";

const SYMPTOMS: Record<string, { en: string; ar: string }[]> = {
  smartphone: [
    { en: "Will not charge", ar: "لا يشحن" }, { en: "Battery drains fast", ar: "البطارية تنفد بسرعة" },
    { en: "Screen flickers or has lines", ar: "الشاشة تومض أو بها خطوط" }, { en: "No sound from speaker", ar: "لا صوت من السماعة" },
    { en: "Gets very hot", ar: "يسخن بشدة" }, { en: "Camera is blurry", ar: "الكاميرا ضبابية" },
    { en: "Slow performance", ar: "أداء بطيء" }, { en: "Battery looks swollen", ar: "البطارية تبدو منتفخة" },
  ],
  laptop: [
    { en: "Overheating", ar: "سخونة زائدة" }, { en: "Fan is loud", ar: "المروحة صاخبة" },
    { en: "Battery will not charge", ar: "البطارية لا تشحن" }, { en: "Battery drains fast", ar: "البطارية تنفد بسرعة" },
    { en: "Crashes or blue screen", ar: "انهيار أو شاشة زرقاء" }, { en: "Slow performance", ar: "أداء بطيء" },
    { en: "No display", ar: "لا توجد صورة على الشاشة" }, { en: "No sound", ar: "لا يوجد صوت" },
  ],
  car: [
    { en: "Engine overheats", ar: "المحرك يسخن" }, { en: "Coolant leak", ar: "تسرب سائل التبريد" },
    { en: "Warning light on", ar: "ضوء تحذير مضاء" }, { en: "Brake noise or grinding", ar: "ضجيج أو احتكاك الفرامل" },
    { en: "Steering vibration or play", ar: "اهتزاز أو لعب في التوجيه" }, { en: "Battery drains or slow start", ar: "البطارية تنفد أو البدء بطيء" },
    { en: "Rough idle", ar: "اهتزاز عند التوقف" }, { en: "Strange exhaust noise or smell", ar: "ضجيج أو رائحة عادم غريبة" },
  ],
  refrigerator: [
    { en: "Not cooling enough", ar: "لا يبرد بما يكفي" }, { en: "Freezer too warm", ar: "المجمد دافئ جداً" },
    { en: "Water leaking", ar: "تسرب ماء" }, { en: "Frost or ice build-up", ar: "تراكم الصقيع أو الجليد" },
    { en: "Loud compressor or fan noise", ar: "ضجيج عالٍ من الضاغط أو المروحة" }, { en: "Runs constantly", ar: "يعمل باستمرار" },
    { en: "Door does not seal", ar: "الباب لا يغلق بإحكام" }, { en: "Condensation inside", ar: "تكاثف من الداخل" },
  ],
};

const STEPS: { en: string; ar: string }[] = [
  { en: "Select device", ar: "اختر الجهاز" }, { en: "Describe problem", ar: "صف المشكلة" },
  { en: "AI questions", ar: "أسئلة الذكاء الاصطناعي" },
  { en: "AI analysis", ar: "تحليل الذكاء الاصطناعي" }, { en: "Results", ar: "النتائج" },
];

const PREP_PHASES: { en: string; ar: string }[] = [
  { en: "Reading your description carefully…", ar: "نقرأ وصفك بتمعّن…" },
  { en: "Looking closely at your photos…", ar: "نقلّب في صورك بدقة…" },
  { en: "Checking the parts of this device…", ar: "نستعرض أجزاء هذا الجهاز…" },
  { en: "Picking the smartest questions for you…", ar: "نختار أذكى الأسئلة لك…" },
  { en: "Almost ready…", ar: "اقتربنا…" },
];

export default function DiagnosePage() {
  const { t, tl, lang, n } = useI18n();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const { user, refresh } = useAuth();
  const toast = useToast((s) => s.push);
  const [categories, setCategories] = useState<CategoryInfo[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [step, setStep] = useState(1);
  const [categorySlug, setCategorySlug] = useState("");
  const [model, setModel] = useState<DeviceModelInfo | null>(null);
  const [description, setDescription] = useState("");
  const [symptomIdx, setSymptomIdx] = useState<number[]>([]);
  const [onset, setOnset] = useState("just_started");
  const [pattern, setPattern] = useState("always");
  const [reliableTest, setReliableTest] = useState("not_sure");
  const [files, setFiles] = useState<File[]>([]);
  const [previews, setPreviews] = useState<string[]>([]);
  const [dragging, setDragging] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<{ code: string; message: string } | null>(null);
  const [diagnostic, setDiagnostic] = useState<DiagnosticOut | null>(null);
  const [clarify, setClarify] = useState<ClarifyResponse | null>(null);
  const [clarifyLoading, setClarifyLoading] = useState(false);
  const [clarifyAnswers, setClarifyAnswers] = useState<string[]>([]);
  const [prepIdx, setPrepIdx] = useState(0);
  const [sharing, setSharing] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [phase, setPhase] = useState(0);
  const fileInput = useRef<HTMLInputElement>(null);
  const cameraInput = useRef<HTMLInputElement>(null);
  const topRef = useRef<HTMLDivElement>(null);

  const load = useCallback(async () => {
    setLoading(true); setLoadError("");
    try {
      const res = await api.get<{ categories: CategoryInfo[] }>("/catalog/categories");
      setCategories(res.categories);
      const wanted = params.get("model");
      if (wanted) {
        for (const c of res.categories) {
          const found = c.models.find((m) => m.id === Number(wanted));
          if (found) { setCategorySlug(c.slug); setModel(found); }
        }
      }
    } catch (e) { setLoadError(errorMessage(e).message); }
    finally { setLoading(false); }
  }, [params]);

  useEffect(() => { load(); }, [load]);
  useEffect(() => () => { previews.forEach((p) => URL.revokeObjectURL(p)); }, [previews]);
  useEffect(() => { topRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }); }, [step]);
  useEffect(() => {
    if (!clarifyLoading) return;
    setPrepIdx(0);
    const timer = window.setInterval(() => setPrepIdx((i) => i + 1), 1700);
    return () => window.clearInterval(timer);
  }, [clarifyLoading]);

  const category = useMemo(() => categories.find((c) => c.slug === categorySlug) || null, [categories, categorySlug]);
  const symptoms = SYMPTOMS[categorySlug] || [];

  function chooseCategory(slug: string) { setCategorySlug(slug); setModel(null); setSymptomIdx([]); }
  function chooseModel(m: DeviceModelInfo) { setModel(m); }

  function addFiles(list: FileList | null) {
    if (!list) return;
    const next: File[] = [...files];
    const nextPreviews = [...previews];
    for (const f of Array.from(list)) {
      if (next.length >= 4) { toast(t("You can add up to 4 images.", "يمكنك إضافة 4 صور كحد أقصى."), "info"); break; }
      if (!f.type.startsWith("image/")) { toast(t("Only image files are accepted.", "تُقبل ملفات الصور فقط."), "error"); continue; }
      if (f.size > 5 * 1024 * 1024) { toast(t("Each image must be 5 MB or smaller.", "يجب ألا يتجاوز حجم كل صورة 5 ميغابايت."), "error"); continue; }
      next.push(f); nextPreviews.push(URL.createObjectURL(f));
    }
    setFiles(next); setPreviews(nextPreviews);
    if (fileInput.current) fileInput.current.value = "";
    if (cameraInput.current) cameraInput.current.value = "";
  }
  function removeFile(i: number) {
    URL.revokeObjectURL(previews[i]);
    setFiles(files.filter((_, idx) => idx !== i));
    setPreviews(previews.filter((_, idx) => idx !== i));
  }
  function toggleSymptom(i: number) { setSymptomIdx((prev) => prev.includes(i) ? prev.filter((x) => x !== i) : [...prev, i]); }

  function buildCaseForm(clarificationList?: { question: string; answer: string }[]) {
    if (!model) return null;
    const fd = new FormData();
    fd.append("device_model_id", String(model.id));
    fd.append("problem_description", description.trim());
    fd.append("symptoms", JSON.stringify(symptomIdx.map((i) => tl(symptoms[i]?.en, symptoms[i]?.ar)).filter(Boolean)));
    fd.append("answers", JSON.stringify({ onset, pattern, reliable_test: reliableTest }));
    if (clarificationList) fd.append("clarifications", JSON.stringify(Object.fromEntries(clarificationList.map((c) => [c.question, c.answer]))));
    fd.append("language", lang);
    files.forEach((f) => fd.append("images", f, f.name));
    return fd;
  }

  async function runAnalyze(clarificationList: { question: string; answer: string }[]) {
    if (!model) return;
    setError(null); setBusy(true); setStep(4); setPhase(0);
    const phases = [window.setTimeout(() => setPhase(1), 1400), window.setTimeout(() => setPhase(2), 3200), window.setTimeout(() => setPhase(3), 5200)];
    try {
      const fd = buildCaseForm(clarificationList);
      if (!fd) return;
      const res = await api.post<DiagnosticOut>("/diagnostics/analyze", fd);
      setDiagnostic(res);
      setStep(5);
      toast(t("Diagnosis complete and saved to your history.", "اكتمل التشخيص وحُفظ في سجلك."), "success");
    } catch (e) {
      const info = errorMessage(e);
      setError(info);
      setStep(clarify ? 3 : 2);
    } finally {
      phases.forEach((p) => window.clearTimeout(p));
      setBusy(false);
    }
  }

  async function startAnalysis() {
    if (!model || busy) return;
    setError(null); setClarify(null); setClarifyLoading(true); setBusy(true); setStep(3);
    try {
      const fd = buildCaseForm();
      if (!fd) { setClarifyLoading(false); setBusy(false); return; }
      const res = await api.post<ClarifyResponse>("/diagnostics/clarify", fd);
      const questions = res.questions || [];
      if (questions.length > 0) {
        setClarify({ ...res, questions });
        setClarifyAnswers(questions.map(() => ""));
        setClarifyLoading(false);
        setBusy(false);
        return;
      }
    } catch (e) {
      setClarifyLoading(false);
      const info = errorMessage(e);
      if (["AI_NOT_CONFIGURED", "MODEL_NOT_FOUND", "INVALID_IMAGE", "INVALID_LANGUAGE", "TOO_MANY_IMAGES", "INVALID_INPUT"].includes(info.code) || info.status === 413 || info.status === 422) {
        setError(info);
        setBusy(false);
        setStep(2);
        return;
      }
      // The clarifying step is best-effort: if it fails, continue straight to the diagnosis.
    }
    setClarifyLoading(false);
    await runAnalyze([]);
  }

  function submitClarified() {
    const list = clarify
      ? clarify.questions.map((q, i) => ({ question: q.question, answer: (clarifyAnswers[i] || "").trim() })).filter((c) => c.answer)
      : [];
    runAnalyze(list);
  }

  function setClarifyAnswer(index: number, value: string) {
    setClarifyAnswers((prev) => prev.map((v, i) => (i === index ? value : v)));
  }

  async function downloadPdf() {
    if (!diagnostic) return;
    setDownloading(true);
    try {
      const blob = await api.blob(`/diagnostics/${diagnostic.id}/report.pdf?lang=${lang}`);
      saveBlob(blob, `SMART-FIX-3D-report-${diagnostic.report_number}-${lang}.pdf`);
      toast(t("PDF report downloaded.", "تم تنزيل تقرير PDF."), "success");
    } catch (e) { toast(errorMessage(e).message, "error"); }
    finally { setDownloading(false); }
  }

  async function share() {
    if (!diagnostic) return;
    setSharing(true);
    try {
      const res = await api.post<{ share_token: string; share_path: string }>(`/diagnostics/${diagnostic.id}/share`);
      const url = `${window.location.origin}/shared/${res.share_token}`;
      try { await navigator.clipboard.writeText(url); toast(t("Read-only link copied to clipboard.", "تم نسخ الرابط للقراءة فقط."), "success"); }
      catch { window.prompt(t("Copy this read-only link:", "انسخ رابط القراءة فقط:"), url); }
    } catch (e) { toast(errorMessage(e).message, "error"); }
    finally { setSharing(false); }
  }

  function reset() {
    setDiagnostic(null); setDescription(""); setSymptomIdx([]); setFiles([]); setPreviews([]); setOnset("just_started"); setPattern("always"); setReliableTest("not_sure"); setError(null); setClarify(null); setClarifyLoading(false); setClarifyAnswers([]); setPrepIdx(0); setStep(1);
    refresh();
  }

  if (loading) return (
    <div className="page">
      <SkeletonRegion className="cat-select-grid" label={t("Loading supported devices…", "جارٍ تحميل الأجهزة المدعومة…")}>
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} className="skeleton-cat-card">
            <Skeleton className="skeleton-card-art" />
            <div className="skeleton-cat-body">
              <Skeleton className="skeleton-line lg" w="64%" />
              <Skeleton className="skeleton-line sm" w="46%" />
            </div>
          </div>
        ))}
      </SkeletonRegion>
    </div>
  );
  if (loadError) return <div className="page"><ErrorBox message={loadError} onRetry={load} /></div>;

  return (
    <div className="page diagnose-page" ref={topRef}>
      <div className="page-head">
        <div><span className="eyebrow">{t("AI DIAGNOSTIC WORKFLOW", "مسار التشخيص الذكي")}</span><h1>{t("Diagnose a device", "شخّص جهازاً")}</h1><p>{t("A guided four-step assessment. Results are educational estimates, never physical test results.", "تقييم موجه من أربع خطوات. النتائج تقديرات تعليمية وليست نتائج فحص فعلي.")}</p></div>
        {step === 5 && <div className="page-head-actions"><button className="btn ghost" onClick={reset}><Icon name="plus" size={16} /> {t("New diagnosis", "تشخيص جديد")}</button></div>}
      </div>

      <ol className="stepper" aria-label={t("Diagnostic steps", "خطوات التشخيص")}>
        {STEPS.map((s, i) => {
          const idx = i + 1;
          const state = step === idx ? "current" : step > idx ? "done" : "todo";
          return (
            <li key={idx} className={`step ${state}`}>
              <span className="step-num">{state === "done" ? <Icon name="check" size={15} /> : n(idx)}</span>
              <span className="step-label">{t(s.en, s.ar)}</span>
              {i < STEPS.length - 1 && <span className="step-line" />}
            </li>
          );
        })}
      </ol>

      {step === 1 && (
        <div className="diagnose-step">
          <section className="glass panel">
            <div className="panel-head"><span className="sec-num">1</span><div><h2>{t("Choose the device category", "اختر فئة الجهاز")}</h2><p>{t("Only listed catalog models are supported. Other devices are not claimed as supported.", "طرازات الكتالوج المذكورة فقط مدعومة. لا ندّعي دعم أجهزة أخرى.")}</p></div></div>
            <div className="cat-select-grid">
              {categories.map((c) => (
                <button key={c.slug} className={`cat-select ${categorySlug === c.slug ? "selected" : ""}`} onClick={() => chooseCategory(c.slug)}>
                  <CategoryArt slug={c.slug} previewUrl={c.models[0]?.asset?.preview_url} />
                  <span className="cat-select-body"><strong>{tl(c.name_en, c.name_ar)}</strong><small>{n(c.models.length)} {t("supported models", "طرازات مدعومة")}</small></span>
                  {categorySlug === c.slug && <span className="select-check"><Icon name="check" size={15} /></span>}
                </button>
              ))}
            </div>
          </section>

          {category && (
            <section className="glass panel">
              <div className="panel-head"><span className="sec-num">2</span><div><h2>{t("Select manufacturer and model", "اختر الشركة المصنعة والطراز")}</h2><p>{tl(category.description_en, category.description_ar)}</p></div></div>
              <div className="model-select-grid">
                {category.models.map((m) => (
                  <button key={m.id} className={`model-select ${model?.id === m.id ? "selected" : ""}`} onClick={() => chooseModel(m)}>
                    <div className="model-select-top"><strong>{m.manufacturer_name} {m.name}</strong>{model?.id === m.id && <span className="select-check"><Icon name="check" size={15} /></span>}</div>
                    <span className="model-version">{t("Version", "الإصدار")}: {m.version || "—"} {m.release_year ? `· ${m.release_year}` : ""}</span>
                    <p>{tl(m.notes_en, m.notes_ar)}</p>
                    <span className="badge outline-cyan"><Icon name="cube" size={12} /> {t("Representative 3D model", "نموذج ثلاثي الأبعاد تمثيلي")}</span>
                  </button>
                ))}
              </div>
              <div className="panel-actions">
                <span className="muted small">{model ? `${t("Selected", "المحدد")}: ${model.manufacturer_name} ${model.name}` : t("Select a model to continue.", "اختر طرازاً للمتابعة.")}</span>
                <button className="btn primary" disabled={!model} onClick={() => setStep(2)}>{t("Continue", "متابعة")} <Icon name="arrow" size={16} /></button>
              </div>
            </section>
          )}
        </div>
      )}

      {step === 2 && model && (
        <div className="diagnose-step two-col">
          <section className="glass panel">
            <div className="panel-head"><span className="sec-num">3</span><div><h2>{t("Describe the problem", "صف المشكلة")}</h2><p>{t("Explain what you see or hear. More specific details give better evidence.", "اشرح ما تراه أو تسمعه. التفاصيل الأدق تعطي أدلة أفضل.")}</p></div></div>
            <div className="selected-device-bar">
              <CategoryArt slug={model.category_slug} previewUrl={model.asset?.preview_url} />
              <div><strong>{model.manufacturer_name} {model.name}</strong><small>{model.version} · {t("Representative educational 3D model", "نموذج ثلاثي الأبعاد تعليمي تمثيلي")}</small></div>
              <button className="btn ghost small" onClick={() => setStep(1)}>{t("Change", "تغيير")}</button>
            </div>

            <label className="field">
              <span>{t("Problem description", "وصف المشكلة")} <em>*</em></span>
              <textarea value={description} onChange={(e) => setDescription(e.target.value)} rows={5} maxLength={4000} placeholder={t("Example: My phone charges only when I hold the cable at an angle. It started three days ago after the charger fell. No heat or swelling.", "مثال: هاتفي لا يشحن إلا عندما أمسك الكابل بزاوية. بدأت المشكلة قبل ثلاثة أيام بعد سقوط الشاحن. لا توجد حرارة أو انتفاخ.")} />
              <small className="muted">{n(description.length)} / {n(4000)} · {t("Minimum 10 characters", "10 أحرف على الأقل")}</small>
            </label>

            <div className="field">
              <span>{t("Symptoms (select all that apply)", "الأعراض (اختر كل ما ينطبق)")}</span>
              <div className="chip-row wrap">
                {symptoms.map((s, i) => (
                  <button type="button" key={s.en} className={`chip-select ${symptomIdx.includes(i) ? "selected" : ""}`} onClick={() => toggleSymptom(i)}>
                    {symptomIdx.includes(i) && <Icon name="check" size={13} />} {tl(s.en, s.ar)}
                  </button>
                ))}
              </div>
            </div>

            <div className="field">
              <span>{t("Photos of the device (optional, up to 4)", "صور الجهاز (اختياري، حتى 4)")}</span>
              <div className={`upload-zone ${dragging ? "drag" : ""}`} onDragOver={(e) => { e.preventDefault(); setDragging(true); }} onDragLeave={() => setDragging(false)} onDrop={(e) => { e.preventDefault(); setDragging(false); addFiles(e.dataTransfer.files); }}>
                <div className="upload-head">
                  <span className="upload-count">{n(files.length)} / {n(4)}</span>
                  <div>
                    <strong>{t("Add clear photos of the device", "أضف صوراً واضحة للجهاز")}</strong>
                    <small>{t("Take a photo now or choose one from your device. JPG, PNG or WebP, max 5 MB each. Images stay private.", "التقط صورة الآن أو اخترها من جهازك. JPG أو PNG أو WebP، الحد 5 ميغابايت للصورة. الصور تبقى خاصة.")}</small>
                  </div>
                </div>
                <div className="pick-row">
                  <button type="button" className="pick-btn cam-btn" disabled={files.length >= 4} onClick={() => cameraInput.current?.click()}>
                    <span className="pick-ico"><Icon name="camera" size={22} /></span>
                    <span className="pick-text">
                      <strong>{t("Take a photo", "التقط صورة")}</strong>
                      <small>{t("Opens the camera directly", "يفتح الكاميرا مباشرة")}</small>
                    </span>
                  </button>
                  <button type="button" className="pick-btn gal-btn" disabled={files.length >= 4} onClick={() => fileInput.current?.click()}>
                    <span className="pick-ico"><Icon name="image" size={21} /></span>
                    <span className="pick-text">
                      <strong>{t("Choose photos", "اختر صوراً")}</strong>
                      <small>{t("From your gallery or files", "من المعرض أو الملفات")}</small>
                    </span>
                  </button>
                </div>
                <small className="upload-drop-hint">{t("On a computer you can also drag and drop photos here.", "على الكمبيوتر يمكنك أيضاً إفلات الصور هنا.")}</small>
                <input ref={cameraInput} type="file" accept="image/*" capture="environment" hidden onChange={(e) => addFiles(e.target.files)} />
                <input ref={fileInput} type="file" accept="image/*" multiple hidden onChange={(e) => addFiles(e.target.files)} />
              </div>
              {previews.length > 0 && (
                <div className="upload-previews">
                  {previews.map((p, i) => (
                    <div className="upload-preview" key={p}>
                      <img src={p} alt={`${t("Upload", "صورة")} ${i + 1}`} />
                      <button type="button" onClick={() => removeFile(i)} aria-label={t("Remove image", "إزالة الصورة")}><Icon name="close" size={14} /></button>
                    </div>
                  ))}
                </div>
              )}
              <small className="muted">{t("A photo can show visible signs only. It cannot prove a hidden internal fault.", "تعرض الصورة العلامات الظاهرة فقط ولا تثبت عطلاً داخلياً خفياً.")}</small>
            </div>
          </section>

          <aside className="glass panel side-panel">
            <div className="panel-head"><span className="sec-num">4</span><div><h2>{t("Diagnostic questions", "أسئلة التشخيص")}</h2><p>{t("These answers help compare possible causes.", "تساعد هذه الإجابات على مقارنة الأسباب المحتملة.")}</p></div></div>
            <div className="field">
              <span>{t("When did the problem start?", "متى بدأت المشكلة؟")}</span>
              <div className="radio-col">
                {[{ v: "just_started", en: "Just started (today)", ar: "بدأت للتو (اليوم)" }, { v: "days", en: "A few days ago", ar: "قبل بضعة أيام" }, { v: "weeks", en: "Weeks or months ago", ar: "قبل أسابيع أو أشهر" }].map((o) => (
                  <label key={o.v} className={`radio-card ${onset === o.v ? "selected" : ""}`}><input type="radio" name="onset" checked={onset === o.v} onChange={() => setOnset(o.v)} /><span>{tl(o.en, o.ar)}</span></label>
                ))}
              </div>
            </div>
            <div className="field">
              <span>{t("When does it happen?", "متى تحدث المشكلة؟")}</span>
              <div className="radio-col">
                {[{ v: "always", en: "All the time", ar: "طوال الوقت" }, { v: "intermittent", en: "Intermittent / random", ar: "متقطعة / عشوائية" }, { v: "load", en: "Under heavy use or load", ar: "عند الاستخدام أو الحمل الثقيل" }, { v: "recent_change", en: "After a drop, spill or change", ar: "بعد سقوط أو سائل أو تغيير" }].map((o) => (
                  <label key={o.v} className={`radio-card ${pattern === o.v ? "selected" : ""}`}><input type="radio" name="pattern" checked={pattern === o.v} onChange={() => setPattern(o.v)} /><span>{tl(o.en, o.ar)}</span></label>
                ))}
              </div>
            </div>
            <div className="field">
              <span>{t("Did a reliable test or inspection already confirm the cause?", "هل أكد اختبار أو فحص موثوق السبب مسبقاً؟")}</span>
              <div className="radio-col">
                {[{ v: "yes", en: "Yes, a technician or reliable test confirmed it", ar: "نعم، أكده فني أو اختبار موثوق" }, { v: "no", en: "No, only my own observation", ar: "لا، مجرد ملاحظتي الشخصية" }, { v: "not_sure", en: "Not sure", ar: "غير متأكد" }].map((o) => (
                  <label key={o.v} className={`radio-card ${reliableTest === o.v ? "selected" : ""}`}><input type="radio" name="reliable" checked={reliableTest === o.v} onChange={() => setReliableTest(o.v)} /><span>{tl(o.en, o.ar)}</span></label>
                ))}
              </div>
              <small className="muted">{t("Without a reliable test, the result will not be marked confirmed.", "بدون اختبار موثوق لن تُعلَّم النتيجة كمؤكدة.")}</small>
            </div>

            {error && (
              <div className="form-error" role="alert">
                <Icon name="alert" size={18} />
                <div>
                  <strong>{error.code === "AI_NOT_CONFIGURED" ? t("AI provider is not configured", "مزوّد الذكاء الاصطناعي غير مهيأ") : error.code === "AI_PROVIDER_ERROR" ? t("AI provider error", "خطأ من مزوّد الذكاء الاصطناعي") : t("Could not analyze", "تعذر التحليل")}</strong>
                  <p>{error.message}</p>
                  {error.code === "AI_NOT_CONFIGURED" && <p className="tiny">{t("No diagnosis was generated or saved. Ask the project administrator to set GEMINI_API_KEY in the backend environment and restart the API.", "لم يُنشأ تشخيص أو يُحفظ. اطلب من مسؤول المشروع تعيين GEMINI_API_KEY في بيئة الخادم وإعادة تشغيل الواجهة البرمجية.")}</p>}
                </div>
              </div>
            )}

            <button className="btn primary big wide" disabled={busy || description.trim().length < 10} onClick={startAnalysis}>
              {busy ? <Spinner size={18} /> : <Icon name="sparkles" size={18} />}
              {t("Analyze with AI", "حلّل بالذكاء الاصطناعي")}
            </button>
            <p className="tiny muted center">{t("The AI first asks a few short questions to make the diagnosis more accurate. You can skip them.", "يسأل الذكاء الاصطناعي أولاً بضعة أسئلة قصيرة لزيادة دقة التشخيص. يمكنك تخطيها.")}</p>
            <p className="tiny muted center"><Icon name="shield" size={12} /> {t("Your description and images are sent to the configured AI provider only for this analysis.", "يُرسل وصفك وصورك إلى مزوّد الذكاء الاصطناعي المهيأ لهذا التحليل فقط.")}</p>
          </aside>
        </div>
      )}

      {step === 3 && clarifyLoading && !clarify && (
        <div className="analyzing glass prep-screen">
          <div className="ai-radar"><span className="radar-ring r1" /><span className="radar-ring r2" /><span className="radar-ring r3" /><span className="radar-core"><Icon name="sparkles" size={34} /></span></div>
          <h2>{t("Preparing a few short questions…", "نجهّز لك بعض الأسئلة القصيرة…")}</h2>
          <p className="prep-line" key={prepIdx} dir={lang === "ar" ? "rtl" : "ltr"}>{tl(PREP_PHASES[prepIdx % PREP_PHASES.length].en, PREP_PHASES[prepIdx % PREP_PHASES.length].ar)}</p>
          <div className="prep-dots" aria-hidden="true"><span /><span /><span /></div>
          <p className="muted small">{t("This takes only a few seconds. Good answers make the diagnosis sharper.", "يستغرق هذا ثوانٍ قليلة. الإجابات الجيدة تجعل التشخيص أدق.")}</p>
        </div>
      )}

      {step === 3 && !clarifyLoading && clarify && (
        <div className="diagnose-step">
          <section className="glass panel clarify-panel">
            <div className="panel-head">
              <span className="sec-num"><Icon name="sparkles" size={15} /></span>
              <div>
                <h2>{t("A few questions before the diagnosis", "بضعة أسئلة قبل التشخيص")}</h2>
                <p>{t("Your answers help the AI compare causes and read the photos more accurately. Answer what you can; you can also skip and analyze now.", "تساعد إجاباتك الذكاء الاصطناعي على مقارنة الأسباب وقراءة الصور بدقة أكبر. أجب عمّا تعرفه، ويمكنك أيضاً التخطي والتحليل الآن.")}</p>
              </div>
            </div>
            {clarify.safety_level !== "normal" && <SafetyBanner level={clarify.safety_level} notices={clarify.safety?.notices} professional={clarify.professional_help_required} />}
            {clarify.summary && <p className="small muted clarify-intro">{clarify.summary}</p>}
            <div className="clarify-list">
              {clarify.questions.map((q, i) => (
                <div className="clarify-card" key={i}>
                  <div className="clarify-card-head"><span className="clarify-num">{n(i + 1)}</span><strong>{q.question}</strong></div>
                  {q.why_it_matters && <p className="clarify-why" dir={lang === "ar" ? "rtl" : "ltr"}>{q.why_it_matters}</p>}
                  {q.options.length > 0 && (
                    <div className="clarify-options">
                      {q.options.map((opt) => (
                        <button type="button" key={opt} className={`chip-select ${clarifyAnswers[i] === opt ? "selected" : ""}`} onClick={() => setClarifyAnswer(i, clarifyAnswers[i] === opt ? "" : opt)}>
                          {clarifyAnswers[i] === opt && <Icon name="check" size={13} />} {opt}
                        </button>
                      ))}
                    </div>
                  )}
                  <textarea rows={2} maxLength={600} value={clarifyAnswers[i] || ""} onChange={(e) => setClarifyAnswer(i, e.target.value)} placeholder={t("Type your answer (optional)…", "اكتب إجابتك (اختياري)…")} aria-label={q.question} />
                </div>
              ))}
            </div>
            {error && (
              <div className="form-error" role="alert">
                <Icon name="alert" size={18} />
                <div>
                  <strong>{error.code === "AI_NOT_CONFIGURED" ? t("AI provider is not configured", "مزوّد الذكاء الاصطناعي غير مهيأ") : error.code === "AI_PROVIDER_ERROR" ? t("AI provider error", "خطأ من مزوّد الذكاء الاصطناعي") : t("Could not analyze", "تعذر التحليل")}</strong>
                  <p>{error.message}</p>
                </div>
              </div>
            )}
            <div className="clarify-actions">
              <button className="btn ghost" onClick={() => { setError(null); setStep(2); }} disabled={busy}>{t("Back", "رجوع")}</button>
              <button className="btn ghost" onClick={() => runAnalyze([])} disabled={busy}>{t("Skip and analyze now", "تخطَّ وحلّل الآن")}</button>
              <button className="btn primary" onClick={submitClarified} disabled={busy}>{busy ? <Spinner size={16} /> : <Icon name="sparkles" size={16} />} {t("Continue to analysis", "المتابعة إلى التحليل")}</button>
            </div>
          </section>
        </div>
      )}

      {step === 4 && (
        <div className="analyzing glass">
          <div className="ai-radar"><span className="radar-ring r1" /><span className="radar-ring r2" /><span className="radar-ring r3" /><span className="radar-core"><Icon name="sparkles" size={34} /></span></div>
          <h2>{t("Analyzing your case…", "جارٍ تحليل حالتك…")}</h2>
          <p className="muted">{t("This usually takes 5–25 seconds. Keep this page open.", "يستغرق هذا عادةً 5–25 ثانية. أبقِ هذه الصفحة مفتوحة.")}</p>
          <div className="analysis-phases">
            {[
              { en: "Reading symptoms and photos", ar: "قراءة الأعراض والصور" },
              { en: "Retrieving stored technical knowledge", ar: "استرجاع المعرفة الفنية المخزنة" },
              { en: "Comparing possible causes", ar: "مقارنة الأسباب المحتملة" },
              { en: "Checking safety rules and validating output", ar: "فحص قواعد السلامة والتحقق من الناتج" },
            ].map((p, i) => (
              <div key={i} className={`phase ${phase > i ? "done" : phase === i ? "active" : ""}`}>
                <span className="phase-ico">{phase > i ? <Icon name="check" size={14} /> : phase === i ? <Spinner size={14} /> : n(i + 1)}</span>
                {tl(p.en, p.ar)}
              </div>
            ))}
          </div>
          <p className="tiny muted">{t("No result is shown until the AI provider returns a validated structured response. If the provider is not configured, a clear setup message appears instead.", "لا تظهر أي نتيجة حتى يعيد مزوّد الذكاء الاصطناعي استجابة منظمة ومتحققاً منها. إذا لم يكن المزوّد مهيأً فستظهر رسالة إعداد واضحة بدلاً منها.")}</p>
        </div>
      )}

      {step === 5 && diagnostic && (
        <div className="diagnose-result">
          <div className="result-actions glass">
            <div className="result-actions-info"><Icon name="check" size={18} /><span>{t("Diagnosis saved automatically to your private history.", "حُفظ التشخيص تلقائياً في سجلك الخاص.")}</span></div>
            <div className="result-actions-btns">
              <button className="btn primary" onClick={() => navigate(`/lab?model=${diagnostic.device_model_id}&diag=${diagnostic.id}`)}><Icon name="cube" size={16} /> {t("Inspect in 3D Lab", "افحص في المختبر ثلاثي الأبعاد")}</button>
              <button className="btn ghost" onClick={downloadPdf} disabled={downloading}>{downloading ? <Spinner size={15} /> : <Icon name="download" size={16} />} {t("Export PDF", "تصدير PDF")}</button>
              <button className="btn ghost" onClick={share} disabled={sharing}>{sharing ? <Spinner size={15} /> : <Icon name="share" size={16} />} {t("Share link", "رابط المشاركة")}</button>
              <button className="btn ghost" onClick={() => navigate("/history")}><Icon name="history" size={16} /> {t("History", "السجل")}</button>
            </div>
          </div>
          <ReportView data={diagnostic} onOpenLab={() => navigate(`/lab?model=${diagnostic.device_model_id}&diag=${diagnostic.id}`)} />
        </div>
      )}
    </div>
  );
}
