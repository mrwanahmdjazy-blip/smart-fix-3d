import { useState } from "react";
import { api, errorMessage } from "../api";
import { CatalogTab, KnowledgeTab } from "../components/AdminContent";
import { Icon, type IconName } from "../components/Icons";
import { EmptyState, ErrorBox, LoadingBlock, Modal, Spinner, StatusBadge } from "../components/UI";
import { useLoad } from "../hooks";
import { useI18n } from "../i18n";
import { useAuth, useToast } from "../store";

type Tab = "overview" | "users" | "diagnostics" | "ai" | "knowledge" | "catalog" | "reports";
const TABS: { id: Tab; icon: IconName; en: string; ar: string }[] = [
  { id: "overview", icon: "activity", en: "Overview", ar: "نظرة عامة" },
  { id: "users", icon: "users", en: "Users", ar: "المستخدمون" },
  { id: "diagnostics", icon: "diagnose", en: "Diagnostics", ar: "التشخيصات" },
  { id: "ai", icon: "sparkles", en: "AI usage", ar: "استخدام الذكاء" },
  { id: "knowledge", icon: "book", en: "Knowledge", ar: "المعرفة" },
  { id: "catalog", icon: "cube", en: "3D assets", ar: "أصول 3D" },
  { id: "reports", icon: "alert", en: "Bug reports", ar: "البلاغات" },
];

interface AdminOverview {
  users_total: number; users_active: number; users_new_7d: number; diagnostics_total: number; diagnostics_7d: number;
  models_total: number; knowledge_total: number; assets_total: number;
  ai_calls_30d: number; ai_errors_30d: number; bug_reports_open: number;
  ai_configured: boolean; server_time: string;
  recent_errors: { id: number; action: string; entity: string; entity_id: string; detail: Record<string, unknown>; created_at: string }[];
}

function OverviewTab() {
  const { t, n, date } = useI18n();
  const { data, loading, error, reload } = useLoad<AdminOverview>("/admin/overview");
  if (loading && !data) return <LoadingBlock label={t("Loading platform metrics…", "جارٍ تحميل مؤشرات المنصة…")} />;
  if (error && !data) return <ErrorBox message={error} onRetry={() => reload()} />;
  if (!data) return null;
  const cards: { label_en: string; label_ar: string; value: string; sub: string; icon: IconName; tone: string }[] = [
    { label_en: "Total users", label_ar: "إجمالي المستخدمين", value: n(data.users_total), sub: `${n(data.users_active)} ${t("active", "نشط")} · +${n(data.users_new_7d)} ${t("in 7 days", "خلال 7 أيام")}`, icon: "users", tone: "cyan" },
    { label_en: "Diagnostics", label_ar: "التشخيصات", value: n(data.diagnostics_total), sub: `+${n(data.diagnostics_7d)} ${t("in 7 days", "خلال 7 أيام")}`, icon: "diagnose", tone: "blue" },
    { label_en: "AI calls (30 days)", label_ar: "نداءات الذكاء (30 يوماً)", value: n(data.ai_calls_30d), sub: `${n(data.ai_errors_30d)} ${t("errors", "أخطاء")}`, icon: "sparkles", tone: "violet" },
    { label_en: "Supported models", label_ar: "طرازات مدعومة", value: n(data.models_total), sub: `${n(data.assets_total)} ${t("3D assets", "أصول 3D")} · ${n(data.knowledge_total)} ${t("articles", "مقالة")}`, icon: "library", tone: "amber" },
    { label_en: "Open bug reports", label_ar: "بلاغات مفتوحة", value: n(data.bug_reports_open ?? 0), sub: t("New and in-review user reports", "بلاغات المستخدمين الجديدة وقيد المراجعة"), icon: "alert", tone: (data.bug_reports_open ?? 0) ? "amber" : "slate" },
  ];
  return (
    <div className="admin-tab">
      <div className="admin-metrics">
        {cards.map((c) => (
          <div key={c.label_en} className="stat-card glass admin-stat"><span className={`stat-ico ${c.tone}`}><Icon name={c.icon} size={20} /></span><div><small>{t(c.label_en, c.label_ar)}</small><strong>{c.value}</strong><span>{c.sub}</span></div></div>
        ))}
      </div>
      <div className="admin-overview-grid">
        <section className="glass panel">
          <span className="eyebrow">{t("SERVICE CONFIGURATION", "إعداد الخدمة")}</span>
          <h3>{t("External providers", "المزوّدون الخارجيون")}</h3>
          <div className="admin-config-list">
            <div className={`config-row ${data.ai_configured ? "ok" : "warn"}`}><span className="health-dot" /><div><strong>{t("AI provider", "مزوّد الذكاء الاصطناعي")}</strong><small>{data.ai_configured ? t("Configured — real requests are logged", "مهيأ — تُسجل الطلبات الفعلية") : t("Not configured — diagnosis returns 503 setup message, never fake output", "غير مهيأ — يرجع التشخيص رسالة إعداد 503 ولا ناتجاً وهمياً")}</small></div></div>
          </div>
          <p className="tiny muted">{t("Server time", "توقيت الخادم")}: {date(data.server_time)}</p>
        </section>
        <section className="glass panel span-2">
          <span className="eyebrow">{t("ERROR MONITOR", "مراقب الأخطاء")}</span>
          <h3>{t("Recent application errors", "أحدث أخطاء التطبيق")}</h3>
          {data.recent_errors.length === 0 ? <p className="muted small">{t("No unhandled application errors have been logged.", "لم تُسجل أخطاء تطبيق غير معالجة.")}</p> : (
            <div className="error-log-list">
              {data.recent_errors.map((e) => <div key={e.id} className="error-log-row"><span className="badge outline-red">{e.action}</span><div><strong>{e.entity} · {e.entity_id}</strong><code>{JSON.stringify(e.detail)}</code></div><small>{date(e.created_at)}</small></div>)}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}

interface AdminUser {
  id: string; email: string; role: "user" | "admin"; is_active: boolean; email_verified: boolean; full_name: string; language: string;
  created_at: string; diagnostic_count: number;
}

function UsersTab() {
  const { t, date, n } = useI18n();
  const { user: me } = useAuth();
  const toast = useToast((s) => s.push);
  const [search, setSearch] = useState("");
  const [committed, setCommitted] = useState("");
  const { data, loading, error, reload } = useLoad<{ users: AdminUser[]; total: number }>(`/admin/users?q=${encodeURIComponent(committed)}`);
  const [busy, setBusy] = useState<string>("");

  async function patch(id: string, body: Record<string, unknown>) {
    setBusy(id);
    try { await api.patch(`/admin/users/${id}`, body); toast(t("User updated.", "حُدّث المستخدم."), "success"); await reload(true); }
    catch (e) { toast(errorMessage(e).message, "error"); }
    finally { setBusy(""); }
  }

  return (
    <div className="admin-tab">
      <div className="section-head compact">
        <div><h2>{t("User accounts", "حسابات المستخدمين")}</h2><p className="muted small">{n(data?.total || 0)} {t("accounts. Role and active changes are written to the audit log.", "حساباً. تُسجل تغييرات الدور والتفعيل في سجل التدقيق.")}</p></div>
        <form className="admin-search" onSubmit={(e) => { e.preventDefault(); setCommitted(search.trim()); }}><Icon name="search" size={16} /><input value={search} onChange={(e) => setSearch(e.target.value)} placeholder={t("Search email or name", "ابحث بالبريد أو الاسم")} /><button className="btn ghost small" type="submit">{t("Search", "بحث")}</button></form>
      </div>
      {loading && !data ? <LoadingBlock /> : error && !data ? <ErrorBox message={error} onRetry={() => reload()} /> : (
        <div className="table-wrap glass">
          <table className="data-table">
            <thead><tr><th>{t("User", "المستخدم")}</th><th>{t("Role", "الدور")}</th><th>{t("Diagnoses", "التشخيصات")}</th><th>{t("Joined", "الانضمام")}</th><th>{t("Active", "نشط")}</th></tr></thead>
            <tbody>
              {(data?.users || []).map((u) => (
                <tr key={u.id} className={!u.is_active ? "row-dim" : ""}>
                  <td><strong>{u.full_name || "—"}</strong><br /><small className="muted" dir="ltr">{u.email}</small>{u.id === me?.id && <span className="badge outline-cyan" style={{ marginInlineStart: 6 }}>{t("You", "أنت")}</span>}</td>
                  <td><select value={u.role} disabled={busy === u.id || u.id === me?.id} onChange={(e) => patch(u.id, { role: e.target.value })} aria-label={t("Role", "الدور")}><option value="user">{t("User", "مستخدم")}</option><option value="admin">{t("Admin", "مسؤول")}</option></select></td>
                  <td>{n(u.diagnostic_count)}</td>
                  <td>{date(u.created_at, { dateStyle: "medium" })}</td>
                  <td><label className="switch-row inline"><input type="checkbox" checked={u.is_active} disabled={busy === u.id || u.id === me?.id} onChange={(e) => patch(u.id, { is_active: e.target.checked })} aria-label={t("Account active", "الحساب نشط")} /><span className="switch-ui" /></label></td>
                </tr>
              ))}
            </tbody>
          </table>
          {data && data.users.length === 0 && <div className="pad"><EmptyState icon="users" title={t("No users match this search", "لا يوجد مستخدمون يطابقون البحث")} /></div>}
        </div>
      )}
    </div>
  );
}

interface AdminDiag { id: number; report_number: string; user_email: string; model_name: string; problem_description: string; status: string; confidence: number; safety_level: string; language: string; review: { quality: string; note: string; reviewed_at: string } | null; created_at: string }

function DiagnosticsTab() {
  const { t, date, percent } = useI18n();
  const toast = useToast((s) => s.push);
  const { data, loading, error, reload } = useLoad<{ diagnostics: AdminDiag[]; total: number }>("/admin/diagnostics");
  const [review, setReview] = useState<AdminDiag | null>(null);
  const [quality, setQuality] = useState("acceptable");
  const [note, setNote] = useState("");
  const [saving, setSaving] = useState(false);

  async function submitReview() {
    if (!review) return;
    setSaving(true);
    try { await api.post(`/admin/diagnostics/${review.id}/review`, { quality, note }); toast(t("Review recorded.", "سُجلت المراجعة."), "success"); setReview(null); await reload(true); }
    catch (e) { toast(errorMessage(e).message, "error"); }
    finally { setSaving(false); }
  }

  if (loading && !data) return <LoadingBlock label={t("Loading diagnostics…", "جارٍ تحميل التشخيصات…")} />;
  if (error && !data) return <ErrorBox message={error} onRetry={() => reload()} />;
  return (
    <div className="admin-tab">
      <div className="section-head compact"><div><h2>{t("Diagnostic quality review", "مراجعة جودة التشخيصات")}</h2><p className="muted small">{t("Review real AI-assisted outputs. Reviews are internal and never change the user's report.", "راجع نواتج الذكاء الاصطناعي الفعلية. المراجعات داخلية ولا تغير تقرير المستخدم.")}</p></div></div>
      <div className="table-wrap glass">
        <table className="data-table">
          <thead><tr><th>{t("Report", "التقرير")}</th><th>{t("User", "المستخدم")}</th><th>{t("Model / problem", "الطراز / المشكلة")}</th><th>{t("Result", "النتيجة")}</th><th>{t("Safety", "السلامة")}</th><th>{t("Review", "المراجعة")}</th></tr></thead>
          <tbody>
            {(data?.diagnostics || []).map((d) => (
              <tr key={d.id}>
                <td><strong>{d.report_number}</strong><br /><small className="muted">{date(d.created_at, { dateStyle: "medium" })}</small></td>
                <td dir="ltr">{d.user_email}</td>
                <td><strong>{d.model_name}</strong><br /><small className="muted">{d.problem_description}</small></td>
                <td><StatusBadge status={d.status} /><br /><small className="muted">{percent(d.confidence)}</small></td>
                <td><span className={`badge ${d.safety_level === "danger" ? "status-red" : d.safety_level === "caution" ? "status-amber" : "status-slate"}`}>{d.safety_level}</span></td>
                <td>{d.review ? <div className="sub-cell"><span className={`badge outline-${d.review.quality === "good" ? "green" : d.review.quality === "incorrect" || d.review.quality === "needs_review" ? "red" : "cyan"}`}>{d.review.quality}</span><small>{d.review.note || "—"}</small></div> : <span className="muted small">{t("Not reviewed", "لم تُراجع")}</span>}
                  <button className="btn ghost small" style={{ marginTop: 4 }} onClick={() => { setReview(d); setQuality(d.review?.quality || "acceptable"); setNote(d.review?.note || ""); }}><Icon name="file" size={14} /> {t("Review", "مراجعة")}</button></td>
              </tr>
            ))}
          </tbody>
        </table>
        {data && data.diagnostics.length === 0 && <div className="pad"><EmptyState icon="diagnose" title={t("No diagnostics yet", "لا توجد تشخيصات بعد")} text={t("Diagnostics appear here after users complete an AI analysis.", "تظهر التشخيصات هنا بعد إكمال المستخدمين تحليل الذكاء الاصطناعي.")} /></div>}
      </div>
      <Modal open={Boolean(review)} onClose={() => setReview(null)} title={review ? `${t("Review", "مراجعة")} ${review.report_number}` : ""}>
        {review && (
          <div className="form-col">
            <div className="review-summary"><strong>{review.model_name}</strong><p>{review.problem_description}</p><StatusBadge status={review.status} /></div>
            <label className="field"><span>{t("Quality rating", "تقييم الجودة")}</span>
              <select value={quality} onChange={(e) => setQuality(e.target.value)}>
                <option value="good">{t("Good — accurate and safe", "جيد — دقيق وآمن")}</option><option value="acceptable">{t("Acceptable", "مقبول")}</option><option value="needs_review">{t("Needs review", "يحتاج مراجعة")}</option><option value="incorrect">{t("Incorrect or unsafe", "خاطئ أو غير آمن")}</option>
              </select>
            </label>
            <label className="field"><span>{t("Internal note", "ملاحظة داخلية")}</span><textarea rows={4} value={note} onChange={(e) => setNote(e.target.value)} maxLength={1000} /></label>
            <div className="row-end"><button className="btn ghost" onClick={() => setReview(null)}>{t("Cancel", "إلغاء")}</button><button className="btn primary" onClick={submitReview} disabled={saving}>{saving ? <Spinner size={16} /> : <Icon name="check" size={16} />} {t("Save review", "احفظ المراجعة")}</button></div>
          </div>
        )}
      </Modal>
    </div>
  );
}

function AiTab() {
  const { t, date, n } = useI18n();
  const { data, loading, error, reload } = useLoad<{ summary: Record<string, { calls: number; errors: number; input_tokens: number; output_tokens: number }>; recent: { id: number; endpoint: string; model: string; status: string; input_tokens: number; output_tokens: number; latency_ms: number; error: string; created_at: string }[]; provider_configured: boolean; provider_model: string }>("/admin/ai-usage");
  if (loading && !data) return <LoadingBlock />;
  if (error && !data) return <ErrorBox message={error} onRetry={() => reload()} />;
  return (
    <div className="admin-tab">
      <div className="section-head compact"><div><h2>{t("AI usage monitoring", "مراقبة استخدام الذكاء الاصطناعي")}</h2><p className="muted small">{t("Model", "الطراز")}: <code>{data?.provider_model || "—"}</code> · {data?.provider_configured ? t("Provider configured", "المزوّد مهيأ") : t("Provider not configured — no calls can succeed", "المزوّد غير مهيأ — لا يمكن نجاح أي نداء")}</p></div></div>
      <div className="admin-metrics three">
        {Object.entries(data?.summary || {}).map(([endpoint, s]) => (
          <div key={endpoint} className="stat-card glass admin-stat"><span className="stat-ico cyan"><Icon name="sparkles" size={20} /></span><div><small>{endpoint}</small><strong>{n(s.calls)} {t("calls", "نداء")}</strong><span>{n(s.errors)} {t("errors", "أخطاء")} · {n(s.input_tokens + s.output_tokens)} {t("tokens", "رمز")}</span></div></div>
        ))}
        {Object.keys(data?.summary || {}).length === 0 && <p className="muted small">{t("No AI calls logged yet.", "لم تُسجل نداءات ذكاء اصطناعي بعد.")}</p>}
      </div>
      <div className="table-wrap glass">
        <table className="data-table">
          <thead><tr><th>{t("Time", "الوقت")}</th><th>{t("Endpoint", "النقطة")}</th><th>{t("Model", "الطراز")}</th><th>{t("Status", "الحالة")}</th><th>{t("Tokens in / out", "الرموز داخل / خارج")}</th><th>{t("Latency", "زمن الاستجابة")}</th><th>{t("Error", "الخطأ")}</th></tr></thead>
          <tbody>
            {(data?.recent || []).map((l) => (
              <tr key={l.id}>
                <td>{date(l.created_at)}</td><td><code>{l.endpoint}</code></td><td>{l.model}</td>
                <td><span className={`badge ${l.status === "ok" ? "status-green" : "status-red"}`}>{l.status}</span></td>
                <td>{n(l.input_tokens)} / {n(l.output_tokens)}</td><td>{n(l.latency_ms)} ms</td><td><small className="muted">{l.error || "—"}</small></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

interface AdminBugReport {
  id: number; user_email: string; kind: string; title: string; description: string; page: string;
  status: string; admin_note: string; created_at: string; updated_at: string; resolved_at: string | null;
}

function BugReportsTab() {
  const { t, tl, date, n } = useI18n();
  const toast = useToast((s) => s.push);
  const { data, loading, error, reload } = useLoad<{ reports: AdminBugReport[]; total: number }>("/admin/bug-reports");
  const [drafts, setDrafts] = useState<Record<number, { status: string; admin_note: string }>>({});
  const [busy, setBusy] = useState<number | null>(null);

  function draftOf(r: AdminBugReport) {
    return drafts[r.id] || { status: r.status, admin_note: r.admin_note || "" };
  }

  async function save(r: AdminBugReport) {
    const draft = draftOf(r);
    setBusy(r.id);
    try {
      await api.patch(`/admin/bug-reports/${r.id}`, draft);
      toast(t("Bug report updated.", "حُدّث البلاغ."), "success");
      setDrafts((prev) => { const next = { ...prev }; delete next[r.id]; return next; });
      await reload(true);
    } catch (e) { toast(errorMessage(e).message, "error"); }
    finally { setBusy(null); }
  }

  if (loading && !data) return <LoadingBlock label={t("Loading bug reports…", "جارٍ تحميل البلاغات…")} />;
  if (error && !data) return <ErrorBox message={error} onRetry={() => reload()} />;
  return (
    <div className="admin-tab">
      <div className="section-head compact"><div><h2>{t("Bug reports & suggestions", "البلاغات والاقتراحات")}</h2><p className="muted small">{n(data?.total || 0)} {t("reports from users. Change the status and add an internal note visible to the reporter.", "بلاغاً من المستخدمين. غيّر الحالة وأضف ملاحظة تظهر لصاحب البلاغ.")}</p></div></div>
      <div className="table-wrap glass">
        <table className="data-table">
          <thead><tr><th>{t("Report", "البلاغ")}</th><th>{t("User", "المستخدم")}</th><th>{t("Type", "النوع")}</th><th>{t("Status & note", "الحالة والملاحظة")}</th><th>{t("Action", "الإجراء")}</th></tr></thead>
          <tbody>
            {(data?.reports || []).map((r) => {
              const d = draftOf(r);
              return (
                <tr key={r.id}>
                  <td><strong>{r.title}</strong><br /><small className="muted" style={{ whiteSpace: "pre-wrap" }}>{r.description}</small><br /><small className="muted">{date(r.created_at)} · <code dir="ltr">{r.page || "—"}</code></small></td>
                  <td dir="ltr"><small>{r.user_email}</small></td>
                  <td><span className="badge outline-cyan">{r.kind}</span></td>
                  <td>
                    <select value={d.status} onChange={(e) => setDrafts((prev) => ({ ...prev, [r.id]: { ...d, status: e.target.value } }))} aria-label={t("Status", "الحالة")}>
                      <option value="open">{t("Open", "مفتوح")}</option>
                      <option value="in_review">{t("In review", "قيد المراجعة")}</option>
                      <option value="resolved">{t("Resolved", "تم الحل")}</option>
                      <option value="closed">{t("Closed", "مغلق")}</option>
                    </select>
                    <input value={d.admin_note} onChange={(e) => setDrafts((prev) => ({ ...prev, [r.id]: { ...d, admin_note: e.target.value } }))} placeholder={t("Note to the user", "ملاحظة للمستخدم")} maxLength={2000} style={{ marginTop: 6 }} />
                  </td>
                  <td><button className="btn primary small" onClick={() => save(r)} disabled={busy === r.id}>{busy === r.id ? <Spinner size={14} /> : <Icon name="check" size={14} />} {t("Save", "حفظ")}</button></td>
                </tr>
              );
            })}
          </tbody>
        </table>
        {data && data.reports.length === 0 && <div className="pad"><EmptyState icon="alert" title={t("No bug reports yet", "لا توجد بلاغات بعد")} text={t("Reports sent from the Report a Problem page appear here.", "تظهر هنا البلاغات المرسلة من صفحة إبلاغ عن مشكلة.")} /></div>}
      </div>
    </div>
  );
}

export default function AdminPage() {
  const { t, tl } = useI18n();
  const [tab, setTab] = useState<Tab>("overview");
  return (
    <div className="page admin-page">
      <div className="page-head">
        <div><span className="eyebrow"><Icon name="shield" size={13} /> {t("ADMINISTRATOR CONSOLE", "لوحة المسؤول")}</span><h1>{t("Platform administration", "إدارة المنصة")}</h1><p>{t("Role-protected tools for users, diagnostics, AI usage, knowledge and 3D assets. Every admin route checks the admin role on the backend.", "أدوات محمية بالأدوار للمستخدمين والتشخيصات واستخدام الذكاء والمعرفة وأصول 3D. كل مسار إداري يتحقق من دور المسؤول في الخادم.")}</p></div>
      </div>
      <div className="admin-tabs glass" role="tablist">
        {TABS.map((x) => <button key={x.id} role="tab" aria-selected={tab === x.id} className={`admin-tab-btn ${tab === x.id ? "active" : ""}`} onClick={() => setTab(x.id)}><Icon name={x.icon} size={16} /> {tl(x.en, x.ar)}</button>)}
      </div>
      {tab === "overview" && <OverviewTab />}
      {tab === "users" && <UsersTab />}
      {tab === "diagnostics" && <DiagnosticsTab />}
      {tab === "ai" && <AiTab />}
      {tab === "knowledge" && <KnowledgeTab />}
      {tab === "catalog" && <CatalogTab />}
      {tab === "reports" && <BugReportsTab />}
    </div>
  );
}
