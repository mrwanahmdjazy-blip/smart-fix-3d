import { useCallback, useEffect, useState, type FormEvent } from "react";
import { useLocation } from "react-router-dom";
import { api, errorMessage } from "../api";
import { Icon } from "../components/Icons";
import { Spinner } from "../components/UI";
import { useI18n } from "../i18n";
import { useToast } from "../store";

interface BugReportOut {
  id: number;
  kind: "bug" | "suggestion" | "other";
  title: string;
  description: string;
  page: string;
  status: "open" | "in_review" | "resolved" | "closed";
  admin_note: string;
  created_at: string;
  updated_at: string;
  resolved_at: string | null;
}

const KIND_LABEL: Record<BugReportOut["kind"], { en: string; ar: string }> = {
  bug: { en: "Bug / problem", ar: "خطأ / مشكلة" },
  suggestion: { en: "Suggestion", ar: "اقتراح" },
  other: { en: "Other", ar: "أخرى" },
};

const STATUS_LABEL: Record<BugReportOut["status"], { en: string; ar: string; tone: string }> = {
  open: { en: "Open", ar: "مفتوح", tone: "outline-amber" },
  in_review: { en: "In review", ar: "قيد المراجعة", tone: "outline-cyan" },
  resolved: { en: "Resolved", ar: "تم الحل", tone: "status-green" },
  closed: { en: "Closed", ar: "مغلق", tone: "status-slate" },
};

export default function ReportProblemPage() {
  const { t, tl, date } = useI18n();
  const location = useLocation();
  const toast = useToast((s) => s.push);
  const [kind, setKind] = useState<BugReportOut["kind"]>("bug");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [sending, setSending] = useState(false);
  const [formError, setFormError] = useState("");
  const [reports, setReports] = useState<BugReportOut[]>([]);
  const [loading, setLoading] = useState(true);
  const page = `${location.pathname}${location.search}`;

  const loadReports = useCallback(async () => {
    try {
      const res = await api.get<{ reports: BugReportOut[] }>("/feedback/bug-reports");
      setReports(res.reports);
    } catch {
      /* keep the form usable even if the list fails */
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { loadReports(); }, [loadReports]);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setFormError("");
    const cleanTitle = title.trim();
    const cleanDescription = description.trim();
    if (cleanTitle.length < 3) { setFormError(t("Write a short title for the problem.", "اكتب عنواناً قصيراً للمشكلة.")); return; }
    if (cleanDescription.length < 10) { setFormError(t("Describe the problem in at least 10 characters.", "اشرح المشكلة في 10 أحرف على الأقل.")); return; }
    setSending(true);
    try {
      await api.post<BugReportOut>("/feedback/bug-reports", {
        kind, title: cleanTitle, description: cleanDescription, page: page.slice(0, 200),
      });
      toast(t("Report sent. The team can now review it.", "أُرسل البلاغ. يستطيع الفريق مراجعته الآن."), "success");
      setTitle("");
      setDescription("");
      setKind("bug");
      await loadReports();
    } catch (err) {
      setFormError(errorMessage(err).message);
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="page settings-page">
      <div className="page-head">
        <div>
          <span className="eyebrow">{t("HELP US IMPROVE", "ساعدنا في التحسين")}</span>
          <h1>{t("Report a Problem", "إبلاغ عن مشكلة")}</h1>
          <p>{t("Found a bug or have an idea? Send it to the team. Do not include passwords or personal secrets.", "وجدت خطأ أو لديك فكرة؟ أرسلها إلى الفريق. لا تضمّن كلمات مرور أو أسراراً شخصية.")}</p>
        </div>
      </div>

      <div className="settings-grid">
        <section className="settings-card glass">
          <span className="eyebrow">{t("NEW REPORT", "بلاغ جديد")}</span>
          <h2><Icon name="alert" size={19} /> {t("Describe the problem", "اشرح المشكلة")}</h2>
          <form className="form-col" onSubmit={submit} noValidate>
            <label className="field">
              <span>{t("Type", "النوع")}</span>
              <select value={kind} onChange={(e) => setKind(e.target.value as BugReportOut["kind"])}>
                <option value="bug">{tl(KIND_LABEL.bug.en, KIND_LABEL.bug.ar)}</option>
                <option value="suggestion">{tl(KIND_LABEL.suggestion.en, KIND_LABEL.suggestion.ar)}</option>
                <option value="other">{tl(KIND_LABEL.other.en, KIND_LABEL.other.ar)}</option>
              </select>
            </label>
            <label className="field">
              <span>{t("Title", "العنوان")}</span>
              <input value={title} onChange={(e) => setTitle(e.target.value)} required minLength={3} maxLength={200} placeholder={t("Short summary of the problem", "ملخص قصير للمشكلة")} />
            </label>
            <label className="field">
              <span>{t("Description", "الوصف")}</span>
              <textarea value={description} onChange={(e) => setDescription(e.target.value)} required minLength={10} maxLength={4000} rows={6} placeholder={t("What happened? What did you expect to happen? Which steps reproduce it?", "ماذا حدث؟ ماذا توقعت أن يحدث؟ وما الخطوات التي تعيد المشكلة؟")} />
            </label>
            <p className="tiny muted"><Icon name="info" size={12} /> {t("Attached page", "الصفحة المرفقة")}: <code dir="ltr">{page}</code></p>
            {formError && <p className="form-error-text" role="alert">{formError}</p>}
            <div className="row-end">
              <button className="btn primary" type="submit" disabled={sending || !title.trim() || !description.trim()}>
                {sending ? <Spinner size={16} /> : <Icon name="send" size={16} />} {t("Send report", "إرسال البلاغ")}
              </button>
            </div>
          </form>
        </section>

        <section className="settings-card glass">
          <span className="eyebrow">{t("MY REPORTS", "بلاغاتي")}</span>
          <h2><Icon name="history" size={19} /> {t("Your submitted reports", "البلاغات التي أرسلتها")}</h2>
          {loading ? <p className="muted small">{t("Loading…", "جارٍ التحميل…")}</p> : reports.length === 0 ? (
            <p className="muted small">{t("You have not sent any reports yet.", "لم ترسل أي بلاغ بعد.")}</p>
          ) : (
            <div className="form-col">
              {reports.map((r) => {
                const st = STATUS_LABEL[r.status] || STATUS_LABEL.open;
                return (
                  <div key={r.id} className="glass panel" style={{ padding: 14 }}>
                    <div className="row-wrap" style={{ justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                      <strong>{r.title}</strong>
                      <span className={`badge ${st.tone}`}>{tl(st.en, st.ar)}</span>
                    </div>
                    <p className="small" style={{ marginTop: 6, whiteSpace: "pre-wrap" }}>{r.description}</p>
                    <p className="tiny muted" style={{ marginTop: 8 }}>
                      {tl(KIND_LABEL[r.kind]?.en || r.kind, KIND_LABEL[r.kind]?.ar || r.kind)} · <code dir="ltr">{r.page || "—"}</code> · {date(r.created_at)}
                    </p>
                    {r.admin_note && <p className="small" style={{ marginTop: 6 }}><Icon name="check" size={13} /> {t("Team note", "ملاحظة الفريق")}: {r.admin_note}</p>}
                  </div>
                );
              })}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
