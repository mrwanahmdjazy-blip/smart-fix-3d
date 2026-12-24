import { lazy, Suspense, useEffect, useState, type ReactNode } from "react";
import { Navigate, Outlet, Route, Routes, useLocation } from "react-router-dom";
import Layout from "./components/Layout";
import { Logo } from "./components/Logo";
import { Icon } from "./components/Icons";
import { EmptyState, ErrorBoundary, ErrorBox, Spinner } from "./components/UI";
import { useI18n } from "./i18n";
import { useAuth } from "./store";
import AdminPage from "./pages/AdminPage";
import AssistantPage from "./pages/AssistantPage";
import AuthPage from "./pages/AuthPage";
import DiagnosePage from "./pages/DiagnosePage";
import HistoryPage from "./pages/HistoryPage";
import HomePage from "./pages/HomePage";
import KnowledgePage from "./pages/KnowledgePage";
import LegalPage from "./pages/LegalPage";
import LibraryPage from "./pages/LibraryPage";
import NotFoundPage from "./pages/NotFoundPage";
import ProfilePage from "./pages/ProfilePage";
import ReportProblemPage from "./pages/ReportProblemPage";
import SettingsPage from "./pages/SettingsPage";
import SharedPage from "./pages/SharedPage";

const LabPage = lazy(() => import("./pages/LabPage"));

function Splash() {
  const { t } = useI18n();
  return (
    <div className="splash-screen">
      <Logo size={58} />
      <Spinner size={24} />
      <p>{t("Starting the diagnostic workspace…", "جارٍ تشغيل مساحة التشخيص…")}</p>
    </div>
  );
}

function OfflineBanner() {
  const { t } = useI18n();
  const [offline, setOffline] = useState(() => typeof navigator !== "undefined" && !navigator.onLine);
  useEffect(() => {
    const goOnline = () => setOffline(false);
    const goOffline = () => setOffline(true);
    window.addEventListener("online", goOnline);
    window.addEventListener("offline", goOffline);
    return () => { window.removeEventListener("online", goOnline); window.removeEventListener("offline", goOffline); };
  }, []);
  if (!offline) return null;
  return (
    <div className="offline-banner" role="status">
      <Icon name="alert" size={15} /> {t("You are offline. Check your connection; actions will not work until it returns.", "أنت غير متصل بالإنترنت. تحقق من اتصالك؛ لن تعمل الإجراءات حتى يعود.")}
    </div>
  );
}

function CrashScreen() {
  const { t } = useI18n();
  return (
    <div className="crash-screen">
      <div className="glass panel crash-card">
        <span className="crash-ico"><Icon name="alert" size={30} /></span>
        <h2>{t("Something went wrong on this page", "حدث خطأ في هذه الصفحة")}</h2>
        <p>{t("Your data is safe. Reload the page or go back home to continue.", "بياناتك بأمان. أعد تحميل الصفحة أو ارجع للرئيسية للمتابعة.")}</p>
        <div className="notfound-actions">
          <button className="btn primary" onClick={() => window.location.reload()}><Icon name="refresh" size={16} /> {t("Reload page", "إعادة تحميل الصفحة")}</button>
          <a className="btn ghost" href={import.meta.env.BASE_URL}><Icon name="home" size={16} /> {t("Back to home", "العودة للرئيسية")}</a>
        </div>
      </div>
    </div>
  );
}

function RequireAuth({ children }: { children: ReactNode }) {
  const { token, ready } = useAuth();
  const location = useLocation();
  if (!ready) return <Splash />;
  if (!token) return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  return <>{children}</>;
}

function PublicOnly({ children }: { children: ReactNode }) {
  const { token, ready } = useAuth();
  if (!ready) return <Splash />;
  if (token) return <Navigate to="/" replace />;
  return <>{children}</>;
}

function AdminGate() {
  const { user } = useAuth();
  const { t } = useI18n();
  if (user?.role !== "admin") {
    return (
      <div className="page">
        <div className="glass panel">
          <EmptyState icon="lock" title={t("Administrator access required", "يتطلب وصول المسؤول")} text={t("This area is restricted to administrator accounts. Ordinary user accounts cannot open admin functions.", "هذه المنطقة مخصصة لحسابات المسؤولين. لا تستطيع حسابات المستخدمين العادية فتح وظائف الإدارة.")} />
        </div>
      </div>
    );
  }
  return <AdminPage />;
}

function LabRoute() {
  const { t } = useI18n();
  return (
    <Suspense fallback={<div className="page"><div className="loading-block"><Spinner size={26} /><span>{t("Loading 3D engine…", "جارٍ تحميل محرك 3D…")}</span></div></div>}>
      <LabPage />
    </Suspense>
  );
}

export default function App() {
  const { bootstrap, ready, token } = useAuth();
  const location = useLocation();
  useEffect(() => { bootstrap(); }, [bootstrap]);

  if (!ready && token) return <Splash />;

  return (
    <>
      <OfflineBanner />
      <ErrorBoundary key={location.pathname} fallback={() => <CrashScreen />}>
        <Routes>
          <Route path="/login" element={<PublicOnly><AuthPage /></PublicOnly>} />
          <Route path="/shared/:token" element={<SharedPage />} />
          <Route path="/privacy" element={<LegalPage kind="privacy" />} />
          <Route path="/terms" element={<LegalPage kind="terms" />} />
          <Route path="/about" element={<LegalPage kind="about" />} />
          <Route element={<RequireAuth><Layout /></RequireAuth>}>
            <Route path="/" element={<HomePage />} />
            <Route path="/diagnose" element={<DiagnosePage />} />
            <Route path="/lab" element={<LabRoute />} />
            <Route path="/library" element={<LibraryPage />} />
            <Route path="/knowledge" element={<KnowledgePage />} />
            <Route path="/history" element={<HistoryPage />} />
            <Route path="/assistant" element={<AssistantPage />} />
            <Route path="/report-problem" element={<ReportProblemPage />} />
            <Route path="/profile" element={<ProfilePage />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="/admin" element={<AdminGate />} />
          </Route>
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </ErrorBoundary>
    </>
  );
}
