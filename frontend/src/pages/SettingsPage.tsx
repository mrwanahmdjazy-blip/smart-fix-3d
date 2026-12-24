import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { api, errorMessage } from "../api";
import { Icon } from "../components/Icons";
import { Spinner } from "../components/UI";
import { useI18n } from "../i18n";
import { useAuth, useToast } from "../store";
import type { Lang } from "../types";

interface Health { status: string; version: string; ai_configured: boolean; ai_model: string | null; database: string }

export default function SettingsPage() {
  const { t, lang, setLang, n } = useI18n();
  const { user, refresh } = useAuth();
  const toast = useToast((s) => s.push);
  const [notificationsOn, setNotificationsOn] = useState(true);
  const [savingSettings, setSavingSettings] = useState(false);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [changing, setChanging] = useState(false);
  const [pwError, setPwError] = useState("");
  const [health, setHealth] = useState<Health | null>(null);

  useEffect(() => {
    if (user?.profile) setNotificationsOn(user.profile.notifications_enabled);
  }, [user?.profile]);

  useEffect(() => {
    api.get<Health>("/health").then(setHealth).catch(() => setHealth(null));
  }, []);

  async function changeLanguage(next: Lang) {
    setLang(next);
    if (!user) return;
    setSavingSettings(true);
    try {
      await api.patch("/account/settings", { language: next });
      await refresh();
      toast(next === "ar" ? "تم حفظ اللغة العربية." : "English language saved.", "success");
    } catch (e) { toast(errorMessage(e).message, "error"); }
    finally { setSavingSettings(false); }
  }

  async function toggleNotifications(value: boolean) {
    setNotificationsOn(value);
    try {
      await api.patch("/account/settings", { notifications_enabled: value });
      await refresh();
      toast(t("Notification preference saved.", "حُفظ خيار الإشعارات."), "success");
    } catch (e) { setNotificationsOn(!value); toast(errorMessage(e).message, "error"); }
  }

  async function changePassword(e: FormEvent) {
    e.preventDefault(); setPwError("");
    if (newPassword !== confirmPassword) { setPwError(t("New passwords do not match.", "كلمتا المرور الجديدتان غير متطابقتين.")); return; }
    if (newPassword.length < 8 || !/[A-Za-z]/.test(newPassword) || !/\d/.test(newPassword)) { setPwError(t("Use at least 8 characters with at least one letter and one number.", "استخدم 8 أحرف على الأقل مع حرف واحد ورقم واحد على الأقل.")); return; }
    setChanging(true);
    try {
      await api.post("/auth/change-password", { current_password: currentPassword, new_password: newPassword });
      toast(t("Password changed.", "غُيّرت كلمة المرور."), "success");
      setCurrentPassword(""); setNewPassword(""); setConfirmPassword("");
    } catch (err) { setPwError(errorMessage(err).message); }
    finally { setChanging(false); }
  }

  return (
    <div className="page settings-page">
      <div className="page-head">
        <div><span className="eyebrow">{t("PREFERENCES & SECURITY", "التفضيلات والأمان")}</span><h1>{t("Settings", "الإعدادات")}</h1><p>{t("Choose your interface language, notification preference and account security options.", "اختر لغة الواجهة وتفضيل الإشعارات وخيارات أمان الحساب.")}</p></div>
      </div>

      <div className="settings-grid">
        <section className="settings-card glass">
          <span className="eyebrow">{t("LOCALIZATION", "التعريب")}</span>
          <h2><Icon name="globe" size={19} /> {t("Language & direction", "اللغة والاتجاه")}</h2>
          <p className="small muted">{t("The full interface supports English (LTR) and Arabic (RTL), including numbers, dates and currency formats.", "تدعم الواجهة الكاملة الإنجليزية (من اليسار لليمين) والعربية (من اليمين لليسار) مع تنسيقات الأرقام والتواريخ والعملة.")}</p>
          <div className="lang-options">
            <button className={`lang-option ${lang === "en" ? "selected" : ""}`} onClick={() => changeLanguage("en")} disabled={savingSettings}>
              <span className="lang-flag">EN</span><span><strong>English</strong><small>Left to right · English (US) formats</small></span>{lang === "en" && <Icon name="check" size={17} />}
            </button>
            <button className={`lang-option ${lang === "ar" ? "selected" : ""}`} onClick={() => changeLanguage("ar")} disabled={savingSettings}>
              <span className="lang-flag">ع</span><span><strong>العربية</strong><small>من اليمين إلى اليسار · تنسيقات عربية</small></span>{lang === "ar" && <Icon name="check" size={17} />}
            </button>
          </div>
          <div className="format-preview"><small>{t("Format preview", "معاينة التنسيق")}</small><span>{n(1234.5, { style: "currency", currency: "USD" })}</span><span>{new Intl.DateTimeFormat(lang === "ar" ? "ar-EG" : "en-US", { dateStyle: "long" }).format(new Date())}</span></div>
        </section>

        <section className="settings-card glass">
          <span className="eyebrow">{t("NOTIFICATIONS", "الإشعارات")}</span>
          <h2><Icon name="bell" size={19} /> {t("Account alerts", "تنبيهات الحساب")}</h2>
          <p className="small muted">{t("In-app notifications keep you updated about your account and reports.", "تبقّيك الإشعارات داخل التطبيق على اطلاع بحسابك وتقاريرك.")}</p>
          <label className="switch-row">
            <span><strong>{t("Notification reminders", "تذكيرات الإشعارات")}</strong><small>{t("In-app notifications about your account and reports", "إشعارات داخل التطبيق عن حسابك وتقاريرك")}</small></span>
            <input type="checkbox" checked={notificationsOn} onChange={(e) => toggleNotifications(e.target.checked)} aria-label={t("Enable notifications", "تفعيل الإشعارات")} />
            <span className="switch-ui" />
          </label>
          <p className="tiny muted">{t("Security notices may still appear in your account.", "قد تظهر إشعارات الأمان في حسابك رغم ذلك.")}</p>
        </section>

        <section className="settings-card glass">
          <span className="eyebrow">{t("ACCOUNT SECURITY", "أمان الحساب")}</span>
          <h2><Icon name="key" size={19} /> {t("Change password", "تغيير كلمة المرور")}</h2>
          <form className="form-col" onSubmit={changePassword}>
            <label className="field"><span>{t("Current password", "كلمة المرور الحالية")}</span><input type="password" value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} autoComplete="current-password" required /></label>
            <label className="field"><span>{t("New password", "كلمة المرور الجديدة")}</span><input type="password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} autoComplete="new-password" required minLength={8} placeholder={t("8+ characters with letters and numbers", "8 أحرف أو أكثر مع حروف وأرقام")} /></label>
            <label className="field"><span>{t("Confirm new password", "تأكيد كلمة المرور الجديدة")}</span><input type="password" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} autoComplete="new-password" required /></label>
            {pwError && <p className="form-error-text">{pwError}</p>}
            <div className="row-end"><button className="btn primary" type="submit" disabled={changing || !currentPassword || !newPassword}>{changing ? <Spinner size={16} /> : <Icon name="shield" size={16} />} {t("Update password", "تحديث كلمة المرور")}</button></div>
          </form>
          <p className="tiny muted"><Icon name="lock" size={12} /> {t("Passwords are stored only as a strong Argon2 hash.", "تُخزن كلمات المرور كتجزئة Argon2 قوية فقط.")}</p>
        </section>

        <section className="settings-card glass">
          <span className="eyebrow">{t("PRIVACY", "الخصوصية")}</span>
          <h2><Icon name="shield" size={19} /> {t("Data & privacy", "البيانات والخصوصية")}</h2>
          <ul className="settings-list">
            <li><Icon name="check" size={15} /><span>{t("Uploaded photos are stored privately and served only to your authenticated account.", "تُخزن الصور المرفوعة بشكل خاص وتُقدّم فقط لحسابك الموثق.")}</span></li>
            <li><Icon name="check" size={15} /><span>{t("Only 3D screenshots you explicitly save are included in shared report links.", "لقطات 3D التي تحفظها صراحةً فقط هي التي تُضمّن في روابط التقرير المشتركة.")}</span></li>
            <li><Icon name="check" size={15} /><span>{t("Your history stays saved. You can delete any report or your whole account.", "يبقى سجلك محفوظاً. يمكنك حذف أي تقرير أو حسابك بالكامل.")}</span></li>
          </ul>
          <div className="row-wrap"><Link to="/profile" className="btn ghost small"><Icon name="download" size={15} /> {t("Export or delete data in Profile", "صدّر أو احذف البيانات من الملف الشخصي")}</Link></div>
        </section>

        <section className="settings-card glass span-2">
          <span className="eyebrow">{t("SYSTEM STATUS", "حالة النظام")}</span>
          <h2><Icon name="activity" size={19} /> {t("Service configuration", "إعداد الخدمة")}</h2>
          <div className="health-grid">
            <div className={`health-item ${health?.status === "ok" ? "ok" : ""}`}><span className="health-dot" /><div><strong>{t("Backend API", "الواجهة الخلفية")}</strong><small>{health?.status === "ok" ? `${t("Online", "متصل")} · v${health.version}` : t("Status unavailable", "الحالة غير متاحة")}</small></div></div>
            <div className={`health-item ${health?.ai_configured ? "ok" : "warn"}`}><span className="health-dot" /><div><strong>{t("AI provider", "مزوّد الذكاء الاصطناعي")}</strong><small>{health ? (health.ai_configured ? `${t("Configured", "مهيأ")} · ${health.ai_model}` : t("Not configured — diagnosis and assistant return a setup message", "غير مهيأ — التشخيص والمساعد يعرضان رسالة إعداد")) : "—"}</small></div></div>
          </div>
          <p className="tiny muted">{t("Server secrets are stored only in backend environment variables and are never sent to the browser.", "تُخزن أسرار الخادم فقط في متغيرات بيئة الواجهة الخلفية ولا تُرسل إلى المتصفح أبداً.")}</p>
        </section>
      </div>
    </div>
  );
}
