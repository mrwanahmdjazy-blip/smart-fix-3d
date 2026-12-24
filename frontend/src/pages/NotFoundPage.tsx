import { Link } from "react-router-dom";
import { Icon } from "../components/Icons";
import { Logo } from "../components/Logo";
import { useI18n } from "../i18n";
import { useAuth } from "../store";

export default function NotFoundPage() {
  const { t, lang, setLang } = useI18n();
  const { token } = useAuth();
  const home = token ? "/" : "/login";

  return (
    <div className="shared-page notfound-page">
      <header className="shared-header">
        <Link to={home} className="logo-link"><Logo size={40} /></Link>
        <div className="shared-header-actions">
          <button className="lang-toggle" onClick={() => setLang(lang === "en" ? "ar" : "en")} aria-label={t("Switch language", "تبديل اللغة")}>
            <Icon name="globe" size={16} /> {lang === "en" ? "العربية" : "English"}
          </button>
        </div>
      </header>
      <main className="notfound-main">
        <div className="glass panel notfound-card">
          <span className="notfound-code" aria-hidden="true">404</span>
          <h1>{t("This page does not exist", "هذه الصفحة غير موجودة")}</h1>
          <p>{t("The link may be wrong, or the page may have moved. Go back to the app and continue from there.", "قد يكون الرابط خاطئاً أو أن الصفحة نُقلت. ارجع إلى التطبيق وتابع من هناك.")}</p>
          <div className="notfound-actions">
            <Link to={home} className="btn primary"><Icon name="home" size={16} /> {token ? t("Back to home", "العودة للرئيسية") : t("Sign in", "تسجيل الدخول")}</Link>
            <Link to="/about" className="btn ghost"><Icon name="info" size={16} /> {t("About & contact", "من نحن والتواصل")}</Link>
          </div>
        </div>
      </main>
      <footer className="auth-footer">{t("SMART FIX 3D is an educational diagnostic assistant, not a replacement for a qualified technician.", "SMART FIX 3D مساعد تشخيص تعليمي وليس بديلاً عن فني مؤهل.")}</footer>
    </div>
  );
}
