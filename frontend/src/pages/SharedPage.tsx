import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, errorMessage } from "../api";
import { Icon } from "../components/Icons";
import { Logo } from "../components/Logo";
import ReportView, { type SharedReport } from "../components/ReportView";
import { EmptyState, LoadingBlock } from "../components/UI";
import { useI18n } from "../i18n";

export default function SharedPage() {
  const { token } = useParams();
  const { t, lang, setLang } = useI18n();
  const [report, setReport] = useState<SharedReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true); setError("");
    api.get<SharedReport>(`/shared/reports/${encodeURIComponent(token || "")}`, { token: null })
      .then((res) => { if (active) setReport(res); })
      .catch((e) => { if (active) setError(errorMessage(e).message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [token]);

  return (
    <div className="shared-page">
      <header className="shared-header">
        <Link to="/login"><Logo size={40} /></Link>
        <div className="shared-header-actions">
          <span className="badge outline-cyan"><Icon name="eye" size={12} /> {t("Read-only shared report", "تقرير مشترك للقراءة فقط")}</span>
          <button className="lang-toggle" onClick={() => setLang(lang === "en" ? "ar" : "en")}><Icon name="globe" size={16} /> {lang === "en" ? "العربية" : "English"}</button>
          <Link to="/login" className="btn primary small"><Icon name="diagnose" size={15} /> {t("Diagnose your own device", "شخّص جهازك")}</Link>
        </div>
      </header>
      <main className="shared-main">
        {loading ? <LoadingBlock label={t("Opening shared report…", "جارٍ فتح التقرير المشترك…")} /> : error ? (
          <div className="glass panel shared-error">
            <EmptyState icon="lock" title={t("This shared report is not available", "هذا التقرير المشترك غير متاح")} text={error + " " + t("The owner may have disabled sharing.", "قد يكون المالك قد أوقف المشاركة.")} action={<Link to="/login" className="btn primary">{t("Go to SMART FIX 3D", "الذهاب إلى SMART FIX 3D")}</Link>} />
          </div>
        ) : report ? (
          <>
            <div className="shared-note glass"><Icon name="info" size={16} /><p>{t("This is a read-only copy of a SMART FIX 3D report. Uploaded private photos are not shown. Shared 3D screenshots appear below.", "هذه نسخة للقراءة فقط من تقرير SMART FIX 3D. لا تظهر الصور الخاصة المرفوعة. تظهر لقطات 3D المشتركة أدناه.")}</p></div>
            <ReportView data={report} />
          </>
        ) : null}
      </main>
      <footer className="auth-footer">{t("SMART FIX 3D is an educational diagnostic assistant, not a replacement for a qualified technician.", "SMART FIX 3D مساعد تشخيص تعليمي وليس بديلاً عن فني مؤهل.")}</footer>
    </div>
  );
}
