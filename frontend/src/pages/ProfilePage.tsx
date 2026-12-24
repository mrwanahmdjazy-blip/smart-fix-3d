import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, errorMessage, saveBlob } from "../api";
import { Icon } from "../components/Icons";
import { CategoryArt, EmptyState, ErrorBox, LoadingBlock, Modal, Spinner } from "../components/UI";
import { useI18n } from "../i18n";
import { useAuth, useToast } from "../store";
import type { OverviewOut } from "../types";

export default function ProfilePage() {
  const { t, tl, date, n } = useI18n();
  const { user, logout, refresh } = useAuth();
  const navigate = useNavigate();
  const toast = useToast((s) => s.push);
  const [overview, setOverview] = useState<OverviewOut | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [fullName, setFullName] = useState("");
  const [country, setCountry] = useState("");
  const [saving, setSaving] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deletePassword, setDeletePassword] = useState("");
  const [deleteConfirm, setDeleteConfirm] = useState("");
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState("");

  const load = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const ov = await api.get<OverviewOut>("/account/overview");
      setOverview(ov);
      setFullName(ov.user.profile.full_name);
      setCountry(ov.user.profile.country);
    } catch (e) { setError(errorMessage(e).message); }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { load(); }, [load]);

  async function saveProfile(e: FormEvent) {
    e.preventDefault(); setSaving(true);
    try {
      await api.patch("/account/profile", { full_name: fullName.trim(), country: country.trim() });
      toast(t("Profile updated.", "حُدّث الملف الشخصي."), "success");
      await refresh(); await load();
    } catch (err) { toast(errorMessage(err).message, "error"); }
    finally { setSaving(false); }
  }

  async function removeSaved(id: number) {
    try {
      await api.delete(`/account/saved-devices/${id}`);
      setOverview((prev) => prev ? { ...prev, saved_devices: prev.saved_devices.filter((s) => s.id !== id) } : prev);
      toast(t("Saved device removed.", "أُزيل الجهاز المحفوظ."), "info");
    } catch (e) { toast(errorMessage(e).message, "error"); }
  }

  async function removeFavorite(id: number) {
    try {
      await api.delete(`/account/favorites/${id}`);
      setOverview((prev) => prev ? { ...prev, favorites: prev.favorites.filter((f) => f.id !== id) } : prev);
      toast(t("Removed from favorites.", "أُزيل من المفضلة."), "info");
    } catch (e) { toast(errorMessage(e).message, "error"); }
  }

  async function exportData() {
    setExporting(true);
    try {
      const blob = await api.blob("/account/export");
      const stamp = new Date().toISOString().slice(0, 10);
      saveBlob(blob, `smart-fix-3d-export-${stamp}.json`);
      toast(t("Personal data export downloaded.", "تم تنزيل نسخة بياناتك الشخصية."), "success");
    } catch (e) { toast(errorMessage(e).message, "error"); }
    finally { setExporting(false); }
  }

  async function deleteAccount() {
    setDeleteError("");
    if (deleteConfirm.trim() !== "DELETE") { setDeleteError(t("Type DELETE exactly to confirm.", "اكتب DELETE تماماً للتأكيد.")); return; }
    setDeleting(true);
    try {
      await api.delete("/account", { password: deletePassword, confirmation: deleteConfirm.trim() });
      logout();
      navigate("/login", { replace: true });
      toast(t("Your account and personal data were deleted.", "حُذف حسابك وبياناتك الشخصية."), "success");
    } catch (e) { setDeleteError(errorMessage(e).message); }
    finally { setDeleting(false); }
  }

  if (loading && !overview) return <div className="page"><LoadingBlock label={t("Loading your profile…", "جارٍ تحميل ملفك الشخصي…")} /></div>;
  if (error && !overview) return <div className="page"><ErrorBox message={error} onRetry={load} /></div>;
  const u = overview?.user || user;
  if (!u) return null;

  return (
    <div className="page profile-page">
      <div className="page-head">
        <div><span className="eyebrow">{t("USER ACCOUNT", "حساب المستخدم")}</span><h1>{t("Your profile", "ملفك الشخصي")}</h1><p>{t("Manage your account details, saved devices, favorites and personal data.", "أدر بيانات حسابك وأجهزتك المحفوظة ومفضلاتك وبياناتك الشخصية.")}</p></div>
      </div>

      <div className="profile-grid">
        <section className="profile-card glass">
          <div className="profile-identity">
            <span className="avatar big">{(u.profile.full_name || u.email).slice(0, 2).toUpperCase()}</span>
            <div>
              <h2>{u.profile.full_name || t("Account", "الحساب")}</h2>
              <p>{u.email}</p>
              <div className="device-tags">
                <span className="badge outline-cyan">{u.role === "admin" ? t("Administrator", "مسؤول") : t("Member", "عضو")}</span>
                {u.email_verified ? <span className="badge outline-green"><Icon name="check" size={11} /> {t("Email verified", "البريد موثق")}</span> : <span className="badge outline-amber">{t("Email not verified", "البريد غير موثق")}</span>}
              </div>
            </div>
          </div>
          <div className="profile-facts">
            <div><small>{t("Member since", "عضو منذ")}</small><strong>{date(u.created_at, { dateStyle: "long" })}</strong></div>
            <div><small>{t("Diagnoses saved", "تشخيصات محفوظة")}</small><strong>{n(overview?.diagnostic_count || 0)}</strong></div>
          </div>
        </section>

        <section className="profile-card glass">
          <span className="eyebrow">{t("PROFILE DETAILS", "تفاصيل الملف")}</span>
          <h2>{t("Edit profile", "تعديل الملف")}</h2>
          <form className="form-col" onSubmit={saveProfile}>
            <label className="field"><span>{t("Full name", "الاسم الكامل")}</span><input value={fullName} onChange={(e) => setFullName(e.target.value)} maxLength={120} /></label>
            <label className="field"><span>{t("Country", "الدولة")}</span><input value={country} onChange={(e) => setCountry(e.target.value)} maxLength={80} placeholder={t("Optional", "اختياري")} /></label>
            <label className="field"><span>{t("Email (sign-in identifier)", "البريد الإلكتروني (معرّف الدخول)")}</span><input value={u.email} disabled dir="ltr" /></label>
            <div className="row-end"><button className="btn primary" type="submit" disabled={saving}>{saving ? <Spinner size={16} /> : <Icon name="check" size={16} />} {t("Save changes", "حفظ التغييرات")}</button></div>
          </form>
        </section>

        <section className="profile-card glass span-2">
          <div className="section-head compact"><div><span className="eyebrow">{t("SAVED DEVICES", "الأجهزة المحفوظة")}</span><h2>{t("My devices", "أجهزتي")}</h2></div><Link to="/library" className="text-link tiny">{t("Add from library", "أضف من المكتبة")} <Icon name="arrow" size={13} /></Link></div>
          {!overview?.saved_devices.length ? (
            <EmptyState icon="library" title={t("No saved devices yet", "لا توجد أجهزة محفوظة بعد")} text={t("Open a supported model in the library and choose “Save to my devices”.", "افتح طرازاً مدعوماً في المكتبة واختر «حفظ في أجهزتي».")} />
          ) : (
            <div className="saved-list">
              {overview.saved_devices.map((s) => s.model && (
                <div key={s.id} className="saved-row">
                  <span className="fav-thumb"><CategoryArt slug={s.model.category_slug} previewUrl={s.model.preview_url} /></span>
                  <div className="saved-info"><strong>{s.nickname || `${s.model.manufacturer} ${s.model.name}`}</strong><small>{s.model.manufacturer} {s.model.name} · {s.model.version}{s.nickname ? "" : ""}</small>{s.serial_note && <small>{t("Note", "ملاحظة")}: {s.serial_note}</small>}</div>
                  <button className="btn ghost small" onClick={() => navigate(`/lab?model=${s.model!.id}`)}><Icon name="cube" size={14} /> {t("Open 3D", "افتح 3D")}</button>
                  <button className="icon-btn danger" onClick={() => removeSaved(s.id)} aria-label={t("Remove saved device", "إزالة الجهاز المحفوظ")}><Icon name="trash" size={15} /></button>
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="profile-card glass">
          <div className="section-head compact"><div><span className="eyebrow">{t("FAVORITES", "المفضلة")}</span><h2>{t("Favorite models", "الطرازات المفضلة")}</h2></div></div>
          {!overview?.favorites.length ? <p className="muted small">{t("No favorites yet. Tap the star on any supported model.", "لا توجد مفضلات بعد. انقر النجمة على أي طراز مدعوم.")}</p> : (
            <div className="fav-manage-list">
              {overview.favorites.map((f) => (
                <div className="fav-row static" key={f.id}>
                  <span className="fav-thumb"><CategoryArt slug={f.category_slug} previewUrl={f.preview_url} /></span>
                  <span><strong>{f.manufacturer} {f.name}</strong><small>{f.version}</small></span>
                  <button className="icon-btn danger" onClick={() => removeFavorite(f.id)} aria-label={t("Remove favorite", "إزالة من المفضلة")}><Icon name="trash" size={15} /></button>
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="profile-card glass">
          <span className="eyebrow">{t("PRIVACY & DATA", "الخصوصية والبيانات")}</span>
          <h2>{t("Your data", "بياناتك")}</h2>
          <p className="small muted">{t("Download a JSON copy of your account, diagnostics, reports metadata, favorites and saved devices. Uploaded image files stay private and are not embedded.", "نزّل نسخة JSON من حسابك وتشخيصاتك وبيانات التقارير والمفضلة والأجهزة المحفوظة. تبقى الصور المرفوعة خاصة ولا تُضمّن.")}</p>
          <button className="btn ghost wide" onClick={exportData} disabled={exporting}>{exporting ? <Spinner size={16} /> : <Icon name="download" size={16} />} {t("Export my personal data (JSON)", "تصدير بياناتي الشخصية (JSON)")}</button>
          <div className="danger-zone">
            <h3><Icon name="alert" size={16} /> {t("Danger zone", "منطقة الخطر")}</h3>
            <p className="small">{t("Deleting your account permanently removes your profile, diagnostics, reports and 3D screenshots.", "حذف حسابك يزيل نهائياً ملفك وتشخيصاتك وتقاريرك ولقطاتك ثلاثية الأبعاد.")}</p>
            <button className="btn danger ghost-danger" onClick={() => { setDeleteOpen(true); setDeleteError(""); setDeletePassword(""); setDeleteConfirm(""); }}><Icon name="trash" size={16} /> {t("Delete my account", "احذف حسابي")}</button>
          </div>
        </section>
      </div>

      <Modal open={deleteOpen} onClose={() => setDeleteOpen(false)} title={t("Delete your account permanently?", "حذف حسابك نهائياً؟")}>
        <div className="form-col">
          <div className="form-error"><Icon name="alert" size={18} /><div><strong>{t("This action cannot be undone", "لا يمكن التراجع عن هذا الإجراء")}</strong><p>{t("All diagnostics, reports and 3D screenshots will be deleted. Export your data first if you need a copy.", "ستُحذف كل التشخيصات والتقارير واللقطات ثلاثية الأبعاد. صدّر بياناتك أولاً إذا احتجت نسخة.")}</p></div></div>
          <label className="field"><span>{t("Current password", "كلمة المرور الحالية")}</span><input type="password" value={deletePassword} onChange={(e) => setDeletePassword(e.target.value)} autoComplete="current-password" /></label>
          <label className="field"><span>{t("Type DELETE to confirm", "اكتب DELETE للتأكيد")}</span><input value={deleteConfirm} onChange={(e) => setDeleteConfirm(e.target.value)} placeholder="DELETE" dir="ltr" autoComplete="off" /></label>
          {deleteError && <p className="form-error-text">{deleteError}</p>}
          <div className="row-end"><button className="btn ghost" onClick={() => setDeleteOpen(false)}>{t("Cancel", "إلغاء")}</button><button className="btn danger" onClick={deleteAccount} disabled={deleting || !deletePassword || !deleteConfirm}>{deleting ? <Spinner size={16} /> : <Icon name="trash" size={16} />} {t("Delete account permanently", "احذف الحساب نهائياً")}</button></div>
        </div>
      </Modal>
    </div>
  );
}
