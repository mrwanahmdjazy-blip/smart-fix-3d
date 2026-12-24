import { useCallback, useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { api, errorMessage } from "../api";
import { useI18n } from "../i18n";
import { useAuth, useToast } from "../store";
import type { NotificationOut } from "../types";
import { Icon, type IconName } from "./Icons";
import { Logo } from "./Logo";
import { Toaster } from "./UI";

interface NavItem { to: string; icon: IconName; en: string; ar: string; end?: boolean }
const NAV: NavItem[] = [
  { to: "/", icon: "home", en: "Home", ar: "الرئيسية", end: true },
  { to: "/diagnose", icon: "diagnose", en: "Diagnose", ar: "تشخيص" },
  { to: "/lab", icon: "cube", en: "3D Laboratory", ar: "المختبر ثلاثي الأبعاد" },
  { to: "/library", icon: "library", en: "Device Library", ar: "مكتبة الأجهزة" },
  { to: "/knowledge", icon: "book", en: "Knowledge Center", ar: "مركز المعرفة" },
  { to: "/history", icon: "history", en: "Diagnostic History", ar: "سجل التشخيص" },
  { to: "/assistant", icon: "bot", en: "AI Assistant", ar: "المساعد الذكي" },
  { to: "/report-problem", icon: "alert", en: "Report a Problem", ar: "إبلاغ عن مشكلة" },
  { to: "/profile", icon: "user", en: "Profile", ar: "الملف الشخصي" },
  { to: "/settings", icon: "settings", en: "Settings", ar: "الإعدادات" },
];

export default function Layout() {
  const { t, tl, lang, setLang, date, n } = useI18n();
  const { user, logout, refresh, token } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const toast = useToast((s) => s.push);
  const [drawer, setDrawer] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [userMenu, setUserMenu] = useState(false);
  const [notifications, setNotifications] = useState<NotificationOut[]>([]);
  const [unread, setUnread] = useState(0);

  const loadNotifications = useCallback(async () => {
    if (!token) return;
    try {
      const data = await api.get<{ notifications: NotificationOut[]; unread: number }>("/account/notifications");
      setNotifications(data.notifications);
      setUnread(data.unread);
    } catch { /* silent background refresh */ }
  }, [token]);

  useEffect(() => {
    setDrawer(false);
    setNotifOpen(false);
    setUserMenu(false);
    refresh();
    loadNotifications();
  }, [location.pathname, refresh, loadNotifications]);

  async function markRead(item: NotificationOut) {
    if (item.read) return;
    try {
      await api.post(`/account/notifications/${item.id}/read`);
      setNotifications((prev) => prev.map((x) => x.id === item.id ? { ...x, read: true } : x));
      setUnread((u) => Math.max(0, u - 1));
    } catch { /* ignore */ }
  }

  async function markAll() {
    try {
      await api.post("/account/notifications/read-all");
      setNotifications((prev) => prev.map((x) => ({ ...x, read: true })));
      setUnread(0);
    } catch (e) { toast(errorMessage(e).message, "error"); }
  }

  function signOut() {
    logout();
    navigate("/login", { replace: true });
  }

  const initials = (user?.profile.full_name || user?.email || "U").trim().slice(0, 2).toUpperCase();
  const navItems = [...NAV];

  const sidebar = (
    <aside className="sidebar">
      <div className="sidebar-head">
        <NavLink to="/" className="logo-link" onClick={() => setDrawer(false)}><Logo size={40} /></NavLink>
        <button className="icon-btn sidebar-close" onClick={() => setDrawer(false)} aria-label={t("Close menu", "إغلاق القائمة")}><Icon name="close" /></button>
      </div>
      <nav className="nav-list" aria-label={t("Main navigation", "التنقل الرئيسي")}>
        {navItems.map((item) => (
          <NavLink key={item.to} to={item.to} end={item.end} className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`} onClick={() => setDrawer(false)}>
            <span className="nav-ico"><Icon name={item.icon} size={19} /></span>
            <span className="nav-label">{t(item.en, item.ar)}</span>
          </NavLink>
        ))}
        {user?.role === "admin" && (
          <NavLink to="/admin" className={({ isActive }) => `nav-item admin-link ${isActive ? "active" : ""}`} onClick={() => setDrawer(false)}>
            <span className="nav-ico"><Icon name="shield" size={19} /></span>
            <span className="nav-label">{t("Admin Console", "لوحة الإدارة")}</span>
          </NavLink>
        )}
      </nav>

      <div className="sidebar-foot">
        <div className="sidebar-user">
          <NavLink to="/profile" className="user-chip" onClick={() => setDrawer(false)}>
            <span className="avatar">{initials}</span>
            <span className="user-chip-text"><strong>{user?.profile.full_name || t("Account", "الحساب")}</strong><small>{user?.email}</small></span>
          </NavLink>
          <button className="icon-btn" onClick={signOut} title={t("Sign out", "تسجيل الخروج")} aria-label={t("Sign out", "تسجيل الخروج")}><Icon name="logout" size={18} /></button>
        </div>
        <div className="side-legal">
          <Link to="/privacy">{t("Privacy", "الخصوصية")}</Link>
          <Link to="/terms">{t("Terms", "الشروط")}</Link>
          <Link to="/about">{t("About & Contact", "من نحن والتواصل")}</Link>
        </div>
      </div>
    </aside>
  );

  return (
    <div className="app-shell">
      <div className={`drawer-wrap ${drawer ? "open" : ""}`}>
        <div className="drawer-backdrop" onClick={() => setDrawer(false)} />
        {sidebar}
      </div>
      <div className="app-main">
        <header className="topbar">
          <button className="icon-btn mobile-menu" onClick={() => setDrawer(true)} aria-label={t("Open menu", "فتح القائمة")}><Icon name="menu" /></button>
          <NavLink to="/" className="topbar-brand" aria-label="SMART FIX 3D"><Logo compact size={30} /></NavLink>
          <div className="topbar-context">
            <span className="live-dot" /> <span>{t("AI Diagnostic Platform", "منصة التشخيص بالذكاء الاصطناعي")}</span>
          </div>
          <div className="topbar-actions">
            <button className="lang-toggle" onClick={() => setLang(lang === "en" ? "ar" : "en")} aria-label={t("Switch language", "تبديل اللغة")}>
              <Icon name="globe" size={16} /> {lang === "en" ? "العربية" : "English"}
            </button>
            <div className="notif-wrap">
              <button className="icon-btn bell-btn" onClick={() => { setNotifOpen((v) => !v); setUserMenu(false); }} aria-label={t("Notifications", "الإشعارات")}>
                <Icon name="bell" size={19} />
                {unread > 0 && <span className="notif-dot">{unread > 9 ? "9+" : n(unread)}</span>}
              </button>
              {notifOpen && (
                <div className="popover notif-pop">
                  <div className="popover-head">
                    <strong>{t("Notifications", "الإشعارات")}</strong>
                    {unread > 0 && <button className="link-btn" onClick={markAll}>{t("Mark all read", "تحديد الكل كمقروء")}</button>}
                  </div>
                  <div className="notif-list">
                    {notifications.length === 0 && <p className="muted small pad">{t("No notifications yet.", "لا توجد إشعارات بعد.")}</p>}
                    {notifications.slice(0, 12).map((item) => (
                      <button key={item.id} className={`notif-item ${item.read ? "" : "unread"}`} onClick={() => markRead(item)}>
                        <span className="notif-item-ico"><Icon name="info" size={16} /></span>
                        <span>
                          <strong>{tl(item.title_en, item.title_ar)}</strong>
                          <p>{tl(item.body_en, item.body_ar)}</p>
                          <small>{date(item.created_at)}</small>
                        </span>
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
            <div className="usermenu-wrap">
              <button className="avatar-btn" onClick={() => { setUserMenu((v) => !v); setNotifOpen(false); }} aria-label={t("Account menu", "قائمة الحساب")}>
                <span className="avatar">{initials}</span>
              </button>
              {userMenu && (
                <div className="popover user-pop">
                  <div className="popover-user"><strong>{user?.profile.full_name || t("Account", "الحساب")}</strong><small>{user?.email}</small></div>
                  <NavLink to="/profile" className="popover-link" onClick={() => setUserMenu(false)}><Icon name="user" size={16} /> {t("Profile", "الملف الشخصي")}</NavLink>
                  <NavLink to="/settings" className="popover-link" onClick={() => setUserMenu(false)}><Icon name="settings" size={16} /> {t("Settings", "الإعدادات")}</NavLink>
                  <button className="popover-link danger" onClick={signOut}><Icon name="logout" size={16} /> {t("Sign out", "تسجيل الخروج")}</button>
                </div>
              )}
            </div>
          </div>
        </header>
        {(notifOpen || userMenu) && <div className="popover-backdrop" onClick={() => { setNotifOpen(false); setUserMenu(false); }} />}
        <main className="page-content">
          <Outlet />
        </main>
      </div>
      <Toaster />
    </div>
  );
}
