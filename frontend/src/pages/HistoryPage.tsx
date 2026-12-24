import { useCallback, useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { api, errorMessage, saveBlob } from "../api";
import { Icon } from "../components/Icons";
import ReportView from "../components/ReportView";
import { ConfidenceBar, EmptyState, ErrorBox, LoadingBlock, Modal, Skeleton, SkeletonRegion, Spinner, StatusBadge } from "../components/UI";
import { useI18n } from "../i18n";
import { useToast } from "../store";
import type { DiagnosticOut, DiagnosticSummary } from "../types";

export default function HistoryPage() {
  const { t, n, date, percent } = useI18n();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const toast = useToast((s) => s.push);
  const [items, setItems] = useState<DiagnosticSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [detail, setDetail] = useState<DiagnosticOut | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [statusFilter, setStatusFilter] = useState("all");
  const [deleteTarget, setDeleteTarget] = useState<DiagnosticSummary | DiagnosticOut | null>(null);
  const [deleting, setDeleting] = useState(false);
  const [busyAction, setBusyAction] = useState("");
  const [compareIds, setCompareIds] = useState<number[]>([]);
  const [compare, setCompare] = useState<DiagnosticOut[] | null>(null);
  const [comparing, setComparing] = useState(false);
  const openId = Number(params.get("open") || 0);

  const loadList = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const res = await api.get<{ diagnostics: DiagnosticSummary[]; total: number }>("/diagnostics?limit=100");
      setItems(res.diagnostics); setTotal(res.total);
    } catch (e) { setError(errorMessage(e).message); }
    finally { setLoading(false); }
  }, []);

  const openDetail = useCallback(async (id: number) => {
    if (!id) { setDetail(null); return; }
    setDetailLoading(true);
    try {
      const d = await api.get<DiagnosticOut>(`/diagnostics/${id}`);
      setDetail(d);
    } catch (e) { toast(errorMessage(e).message, "error"); setDetail(null); }
    finally { setDetailLoading(false); }
  }, [toast]);

  useEffect(() => { loadList(); }, [loadList]);
  useEffect(() => { if (openId) openDetail(openId); else if (!compare && !detailLoading) setDetail(null); }, [openId]); // eslint-disable-line react-hooks/exhaustive-deps

  function showDetail(id: number) { setCompare(null); setParams({ open: String(id) }); }
  function closeDetail() { setDetail(null); setCompare(null); setParams({}); }

  async function deleteDiagnostic() {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await api.delete(`/diagnostics/${deleteTarget.id}`);
      setItems((prev) => prev.filter((x) => x.id !== deleteTarget.id));
      setTotal((x) => Math.max(0, x - 1));
      toast(t("Diagnostic and its report were deleted.", "حُذف التشخيص وتقريره."), "success");
      if (openId === deleteTarget.id) closeDetail();
      setDeleteTarget(null);
    } catch (e) { toast(errorMessage(e).message, "error"); }
    finally { setDeleting(false); }
  }

  async function downloadPdf() {
    if (!detail) return;
    setBusyAction("pdf");
    try {
      const blob = await api.blob(`/diagnostics/${detail.id}/report.pdf?lang=${detail.language}`);
      saveBlob(blob, `SMART-FIX-3D-report-${detail.report_number}-${detail.language}.pdf`);
      toast(t("PDF report downloaded.", "تم تنزيل تقرير PDF."), "success");
    } catch (e) { toast(errorMessage(e).message, "error"); }
    finally { setBusyAction(""); }
  }

  async function share() {
    if (!detail) return;
    setBusyAction("share");
    try {
      const res = await api.post<{ share_token: string }>(`/diagnostics/${detail.id}/share`);
      const url = `${window.location.origin}/shared/${res.share_token}`;
      setDetail({ ...detail, share_token: res.share_token });
      try { await navigator.clipboard.writeText(url); toast(t("Read-only link copied to clipboard.", "نُسخ رابط القراءة فقط."), "success"); }
      catch { window.prompt(t("Copy this read-only link:", "انسخ رابط القراءة فقط:"), url); }
    } catch (e) { toast(errorMessage(e).message, "error"); }
    finally { setBusyAction(""); }
  }

  async function revokeShare() {
    if (!detail) return;
    setBusyAction("unshare");
    try {
      await api.delete(`/diagnostics/${detail.id}/share`);
      setDetail({ ...detail, share_token: null });
      toast(t("Sharing disabled. The old link no longer works.", "أُوقف المشاركة. الرابط القديم لم يعد يعمل."), "success");
    } catch (e) { toast(errorMessage(e).message, "error"); }
    finally { setBusyAction(""); }
  }

  function toggleCompare(id: number) {
    setCompare(null);
    setCompareIds((prev) => prev.includes(id) ? prev.filter((x) => x !== id) : prev.length >= 2 ? [prev[1], id] : [...prev, id]);
  }

  async function runCompare() {
    if (compareIds.length !== 2) return;
    setComparing(true); setDetail(null); setParams({});
    try {
      const [a, b] = await Promise.all(compareIds.map((id) => api.get<DiagnosticOut>(`/diagnostics/${id}`)));
      setCompare(a.created_at <= b.created_at ? [a, b] : [b, a]);
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (e) { toast(errorMessage(e).message, "error"); }
    finally { setComparing(false); }
  }

  const filtered = statusFilter === "all" ? items : items.filter((i) => i.status === statusFilter);

  return (
    <div className="page history-page">
      <div className="page-head">
        <div><span className="eyebrow">{t("DIAGNOSTIC HISTORY", "سجل التشخيص")}</span><h1>{t("Your saved reports", "تقاريرك المحفوظة")}</h1><p>{t("Compare previous diagnoses to track changes.", "قارن التشخيصات السابقة لتتبع التغيرات.")}</p></div>
        <div className="page-head-actions">
          <button className="btn primary" onClick={() => navigate("/diagnose")}><Icon name="diagnose" size={17} /> {t("New diagnosis", "تشخيص جديد")}</button>
        </div>
      </div>


      {detailLoading ? <LoadingBlock label={t("Opening report…", "جارٍ فتح التقرير…")} /> : (
        <>
          {!detail && !compare && (
            <>
              <div className="history-toolbar glass">
                <div className="filter-chips">
                  {[{ id: "all", en: "All", ar: "الكل" }, { id: "confirmed", en: "Confirmed", ar: "مؤكد" }, { id: "likely", en: "Likely", ar: "مرجح" }, { id: "uncertain", en: "Uncertain", ar: "غير مؤكد" }].map((f) => (
                    <button key={f.id} className={`chip-select ${statusFilter === f.id ? "selected" : ""}`} onClick={() => setStatusFilter(f.id)}>{t(f.en, f.ar)}</button>
                  ))}
                </div>
                <div className="history-compare-bar">
                  <span className="muted small">{t("Select two reports to compare", "اختر تقريرين للمقارنة")} · {n(compareIds.length)}/2</span>
                  <button className="btn ghost small" onClick={runCompare} disabled={compareIds.length !== 2 || comparing}>{comparing ? <Spinner size={14} /> : <Icon name="compare" size={15} />} {t("Compare selected", "قارن المحدد")}</button>
                </div>
              </div>

              {loading ? (
                <SkeletonRegion className="history-list" label={t("Loading history…", "جارٍ تحميل السجل…")}>
                  {Array.from({ length: 4 }).map((_, i) => (
                    <div key={i} className="history-row glass skeleton-h-row">
                      <Skeleton className="skeleton-h-ico" />
                      <div className="skeleton-h-body">
                        <Skeleton className="skeleton-line lg" w="48%" />
                        <Skeleton className="skeleton-line" w="82%" />
                        <div className="skeleton-tags" style={{ display: "flex", gap: 6 }}>
                          <Skeleton w={70} h={20} />
                          <Skeleton w={96} h={20} />
                          <Skeleton w={54} h={20} />
                        </div>
                      </div>
                      <div className="skeleton-h-side">
                        <Skeleton className="skeleton-line" w="100%" h={7} />
                        <Skeleton className="skeleton-line sm" w={72} />
                        <Skeleton className="skeleton-btn" w="100%" h={28} />
                      </div>
                    </div>
                  ))}
                </SkeletonRegion>
              ) : error ? <ErrorBox message={error} onRetry={loadList} /> : filtered.length === 0 ? (
                <div className="glass"><EmptyState icon="history" title={items.length ? t("No reports match this filter", "لا توجد تقارير تطابق التصفية") : t("No saved diagnoses yet", "لا توجد تشخيصات محفوظة بعد")} text={t("Every completed AI diagnosis is saved here automatically with its report and 3D captures.", "يُحفظ كل تشخيص مكتمل بالذكاء الاصطناعي هنا تلقائياً مع تقريره ولقطاته ثلاثية الأبعاد.")} action={<button className="btn primary" onClick={() => navigate("/diagnose")}><Icon name="diagnose" size={16} /> {t("Start Diagnosis", "ابدأ التشخيص")}</button>} /></div>
              ) : (
                <div className="history-list">
                  {filtered.map((d) => {
                    const checked = compareIds.includes(d.id);
                    return (
                      <article key={d.id} className={`history-row glass ${checked ? "checked" : ""}`}>
                        <button className={`compare-check ${checked ? "on" : ""}`} onClick={() => toggleCompare(d.id)} aria-label={t("Select for comparison", "اختر للمقارنة")} title={t("Select for comparison", "اختر للمقارنة")}>{checked && <Icon name="check" size={14} />}</button>
                        <button className="history-main" onClick={() => showDetail(d.id)}>
                          <span className="recent-ico"><Icon name="file" size={19} /></span>
                          <span className="history-text">
                            <span className="history-title"><strong>{d.manufacturer} {d.model_name}</strong><small>{d.report_number}</small></span>
                            <p>{d.problem_description}</p>
                            <span className="history-meta"><StatusBadge status={d.status} /><span><Icon name="clock" size={13} /> {date(d.created_at)}</span><span><Icon name="camera" size={13} /> {n(d.screenshot_count)}</span></span>
                          </span>
                          <span className="history-conf"><ConfidenceBar value={d.confidence} /><small>{t("confidence estimate", "تقدير الثقة")}</small></span>
                        </button>
                        <div className="history-actions">
                          <button className="btn ghost small" onClick={() => showDetail(d.id)}><Icon name="eye" size={15} /> {t("View", "عرض")}</button>
                          <button className="icon-btn danger" onClick={() => setDeleteTarget(d)} aria-label={t("Delete diagnostic", "حذف التشخيص")} title={t("Delete diagnostic", "حذف التشخيص")}><Icon name="trash" size={16} /></button>
                        </div>
                      </article>
                    );
                  })}
                </div>
              )}
            </>
          )}

          {detail && (
            <div className="history-detail">
              <div className="detail-topbar glass">
                <button className="btn ghost small" onClick={closeDetail}><Icon name="arrow" size={15} className="flip-rtl" /> {t("Back to history", "العودة إلى السجل")}</button>
                <div className="detail-topbar-actions">
                  <button className="btn primary small" onClick={() => navigate(`/lab?model=${detail.device_model_id}&diag=${detail.id}`)}><Icon name="cube" size={15} /> {t("Inspect in 3D Lab", "افحص في المختبر")}</button>
                  <button className="btn ghost small" onClick={downloadPdf} disabled={busyAction === "pdf"}><Icon name="download" size={15} /> {busyAction === "pdf" ? t("Preparing…", "جارٍ التجهيز…") : t("Export PDF", "تصدير PDF")}</button>
                  {detail.share_token ? (
                    <>
                      <button className="btn ghost small" onClick={() => { const url = `${window.location.origin}/shared/${detail.share_token}`; navigator.clipboard?.writeText(url).then(() => toast(t("Link copied.", "نُسخ الرابط."), "success")).catch(() => window.prompt(t("Copy link", "انسخ الرابط"), url)); }}><Icon name="share" size={15} /> {t("Copy share link", "انسخ رابط المشاركة")}</button>
                      <button className="btn ghost small danger-text" onClick={revokeShare} disabled={busyAction === "unshare"}><Icon name="close" size={15} /> {t("Stop sharing", "إيقاف المشاركة")}</button>
                    </>
                  ) : (
                    <button className="btn ghost small" onClick={share} disabled={busyAction === "share"}><Icon name="share" size={15} /> {t("Create share link", "أنشئ رابط مشاركة")}</button>
                  )}
                  <button className="btn ghost small danger-text" onClick={() => setDeleteTarget(detail)}><Icon name="trash" size={15} /> {t("Delete", "حذف")}</button>
                </div>
              </div>
              <ReportView data={detail} onOpenComponent={(slug) => navigate(`/lab?model=${detail.device_model_id}&diag=${detail.id}&component=${slug}`)} />
            </div>
          )}

          {compare && (
            <div className="compare-view">
              <div className="detail-topbar glass">
                <button className="btn ghost small" onClick={closeDetail}><Icon name="arrow" size={15} className="flip-rtl" /> {t("Back to history", "العودة إلى السجل")}</button>
                <strong><Icon name="compare" size={16} /> {t("Diagnosis comparison", "مقارنة التشخيصات")}</strong>
                <button className="btn ghost small" onClick={() => { setCompareIds([]); setCompare(null); }}>{t("Clear comparison", "مسح المقارنة")}</button>
              </div>
              <p className="muted small"><Icon name="info" size={14} /> {t("Earlier diagnosis is on the left, later diagnosis on the right. Compare confidence estimates and recommendations; they are not calibrated measurements.", "التشخيص الأقدم على اليسار والأحدث على اليمين. قارن تقديرات الثقة والتوصيات؛ فهي ليست قياسات معايرة.")}</p>
              <div className="compare-grid">
                {compare.map((d, idx) => (
                  <section key={d.id} className="compare-col glass">
                    <div className="compare-col-head">
                      <span className="eyebrow">{idx === 0 ? t("EARLIER", "الأقدم") : t("LATER", "الأحدث")} · {d.report_number}</span>
                      <h3>{d.manufacturer} {d.model_name}</h3>
                      <small>{date(d.created_at)}</small>
                      <div className="compare-badges"><StatusBadge status={d.status} /><ConfidenceBar value={d.confidence} /></div>
                    </div>
                    <div className="compare-block"><h4>{t("Problem", "المشكلة")}</h4><p>{d.problem_description}</p></div>
                    <div className="compare-block"><h4>{t("Summary", "الملخص")}</h4><p dir={d.language === "ar" ? "rtl" : "ltr"}>{d.result.summary}</p></div>
                    <div className="compare-block"><h4>{t("Possible causes", "الأسباب المحتملة")}</h4><ul>{d.result.possible_causes.map((c, i) => <li key={i}><strong>{c.title}</strong> <span className={`badge outline-${c.likelihood === "high" ? "amber" : "cyan"}`}>{c.likelihood}</span></li>)}</ul></div>
                    <div className="compare-block"><h4>{t("Affected components", "المكونات المتأثرة")}</h4><ul>{d.result.affected_components.map((c, i) => <li key={i}><strong>{c.name}</strong> · {percent(c.confidence)}</li>)}</ul></div>
                    <div className="compare-block"><h4>{t("Recommended actions", "الإجراءات الموصى بها")}</h4><ul>{d.result.recommended_actions.map((a, i) => <li key={i}>{a.action}</li>)}</ul></div>
                    <div className="compare-block"><h4>{t("Safety", "السلامة")}</h4><p>{t("Safety level", "مستوى السلامة")}: <strong>{d.result.safety_level}</strong> · {t("Professional help", "مساعدة احترافية")}: <strong>{d.result.professional_help_required ? t("recommended", "موصى بها") : t("not required by the estimate", "غير مطلوبة وفق التقدير")}</strong></p></div>
                    <button className="btn ghost small wide" onClick={() => showDetail(d.id)}><Icon name="eye" size={15} /> {t("Open full report", "افتح التقرير الكامل")}</button>
                  </section>
                ))}
              </div>
            </div>
          )}
        </>
      )}

      <Modal open={Boolean(deleteTarget)} onClose={() => setDeleteTarget(null)} title={t("Delete this diagnostic?", "حذف هذا التشخيص؟")}>
        {deleteTarget && (
          <div className="form-col">
            <p>{t("This permanently deletes the diagnostic, its observations, its report and its 3D screenshots. This cannot be undone.", "سيُحذف التشخيص وملاحظاته وتقريره ولقطاته ثلاثية الأبعاد نهائياً. لا يمكن التراجع عن هذا الإجراء.")}</p>
            {deleteTarget.has_report && <p className="muted small">{deleteTarget.report_number} · {deleteTarget.manufacturer} {deleteTarget.model_name}</p>}
            <div className="row-end"><button className="btn ghost" onClick={() => setDeleteTarget(null)}>{t("Cancel", "إلغاء")}</button><button className="btn danger" onClick={deleteDiagnostic} disabled={deleting}>{deleting ? <Spinner size={16} /> : <Icon name="trash" size={16} />} {t("Delete permanently", "احذف نهائياً")}</button></div>
          </div>
        )}
      </Modal>
    </div>
  );
}
