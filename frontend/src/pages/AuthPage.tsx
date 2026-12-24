import { useState, type FormEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { api, errorMessage } from "../api";
import { Icon } from "../components/Icons";
import { Logo } from "../components/Logo";
import { Spinner } from "../components/UI";
import { useI18n } from "../i18n";
import { useAuth, useToast } from "../store";
import type { AuthResponse } from "../types";

type Mode = "login" | "register";

export default function AuthPage() {
  const { t, lang, setLang } = useI18n();
  const { setSession } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const toast = useToast((s) => s.push);
  const [mode, setMode] = useState<Mode>("login");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [country, setCountry] = useState("");
  const [accept, setAccept] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const from = (location.state as { from?: string } | null)?.from || "/";

  function switchMode(next: Mode) {
    setMode(next); setError("");
  }

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError(""); setBusy(true);
    try {
      if (mode === "login") {
        const res = await api.post<AuthResponse>("/auth/login", { email: email.trim(), password }, { token: null });
        setSession(res.access_token, res.user);
        toast(t("Welcome back.", "مرحباً بعودتك."), "success");
        navigate(from, { replace: true });
      } else if (mode === "register") {
        if (!accept) { setError(t("Please accept the Terms of Use and Privacy Policy.", "يرجى الموافقة على شروط الاستخدام وسياسة الخصوصية.")); return; }
        const res = await api.post<AuthResponse>("/auth/register", {
          email: email.trim(), password, full_name: fullName.trim(), language: lang, country: country.trim(), accept_terms: accept,
        }, { token: null });
        setSession(res.access_token, res.user);
        toast(t("Account created. All features are free.", "تم إنشاء الحساب. كل الميزات مجانية."), "success");
        navigate("/", { replace: true });
      }
    } catch (err) {
      const msg = errorMessage(err);
      setError(msg.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-page">
      <div className="auth-atmosphere" aria-hidden="true"><span className="orb orb-a" /><span className="orb orb-b" /></div>
      <header className="auth-top">
        <Logo size={44} />
        <button className="lang-toggle" onClick={() => setLang(lang === "en" ? "ar" : "en")}><Icon name="globe" size={16} /> {lang === "en" ? "العربية" : "English"}</button>
      </header>

      <div className="auth-grid">
        <section className="auth-promo">
          <div className="promo-copy">
            <span className="eyebrow"><span className="live-dot" /> {t("AI + COMPUTER VISION + 3D", "ذكاء اصطناعي + رؤية حاسوبية + 3D")}</span>
            <h1>{t("Find the fault.", "اكتشف العطل.")}<br /><em>{t("See the system.", "شاهد النظام.")}</em></h1>
            <p>{t(
              "Describe a device problem, add photos, and explore the likely affected parts in an interactive 3D laboratory. Reports stay in your private history.",
              "صف مشكلة الجهاز وأضف صوراً واستكشف الأجزاء المتأثرة المحتملة في مختبر ثلاثي الأبعاد تفاعلي. تبقى التقارير في سجلك الخاص.",
            )}</p>
            <ul className="promo-list">
              <li><Icon name="check" size={16} /> {t("AI-assisted diagnosis with clear uncertainty", "تشخيص بمساعدة الذكاء الاصطناعي مع وضوح عدم اليقين")}</li>
              <li><Icon name="check" size={16} /> {t("Exploded, cutaway, X-ray and component isolation views", "عروض التفكيك والقطع والأشعة السينية وعزل المكونات")}</li>
              <li><Icon name="check" size={16} /> {t("Free for every account. No card required.", "مجاني لكل حساب. بلا حاجة لبطاقة.")}</li>
            </ul>
          </div>
          <div className="promo-visual" aria-hidden="true">
            <div className="hero-stage">
              <div className="hero-ring ring-1" /><div className="hero-ring ring-2" /><div className="hero-ring ring-3" />
              <div className="hero-phone"><span className="hero-phone-screen"><Icon name="diagnose" size={44} /></span></div>
              <div className="hero-chip chip-1"><Icon name="cube" size={15} /> 3D</div>
              <div className="hero-chip chip-2"><Icon name="sparkles" size={15} /> {t("AI analysis", "تحليل ذكي")}</div>
              <div className="hero-chip chip-3"><Icon name="shield" size={15} /> {t("Safety aware", "سلامة أولاً")}</div>
            </div>
          </div>
        </section>

        <section className="auth-card glass">
          <div className="auth-card-head">
            <span className="eyebrow">{t("SECURE ACCOUNT ACCESS", "دخول آمن للحساب")}</span>
            <h2>{mode === "login" ? t("Sign in", "تسجيل الدخول") : t("Create your free account", "أنشئ حسابك المجاني")}</h2>
            <p>{mode === "register" ? t("Full access to every tool, free.", "وصول كامل لكل الأدوات، مجاناً.") : t("Use your email and password to continue.", "استخدم بريدك وكلمة المرور للمتابعة.")}</p>
          </div>

          <form onSubmit={submit} className="auth-form" noValidate>
            {mode === "register" && (
              <label className="field">
                <span>{t("Full name", "الاسم الكامل")}</span>
                <div className="input-wrap"><Icon name="user" size={17} /><input value={fullName} onChange={(e) => setFullName(e.target.value)} required maxLength={120} autoComplete="name" placeholder={t("Your name", "اسمك")} /></div>
              </label>
            )}
            <label className="field">
              <span>{t("Email address", "البريد الإلكتروني")}</span>
              <div className="input-wrap"><Icon name="mail" size={17} /><input type={mode === "login" ? "text" : "email"} value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="username" autoCapitalize="none" spellCheck={false} placeholder={mode === "login" ? "" : "name@example.com"} dir="ltr" /></div>
            </label>
            {mode === "register" && (
              <label className="field">
                <span>{t("Country (optional)", "الدولة (اختياري)")}</span>
                <div className="input-wrap"><Icon name="globe" size={17} /><input value={country} onChange={(e) => setCountry(e.target.value)} maxLength={80} autoComplete="country-name" placeholder={t("e.g. Saudi Arabia", "مثال: السعودية")} /></div>
              </label>
            )}
            <label className="field">
              <span>{t("Password", "كلمة المرور")}</span>
              <div className="input-wrap"><Icon name="key" size={17} /><input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={mode === "register" ? 8 : 1} autoComplete={mode === "register" ? "new-password" : "current-password"} placeholder={mode === "register" ? t("At least 8 characters, letters and numbers", "8 أحرف على الأقل مع حروف وأرقام") : "••••••••" } /></div>
            </label>
            {mode === "register" && (
              <label className="check-row">
                <input type="checkbox" checked={accept} onChange={(e) => setAccept(e.target.checked)} />
                <span>
                  {t("I agree to the ", "أوافق على ")}
                  <Link to="/terms" className="inline-link">{t("Terms of Use", "شروط الاستخدام")}</Link>
                  {t(" and ", " و")}
                  <Link to="/privacy" className="inline-link">{t("Privacy Policy", "سياسة الخصوصية")}</Link>
                  {t(".", ".")}
                </span>
              </label>
            )}

            {error && <div className="form-error" role="alert"><Icon name="alert" size={17} /><span>{error}</span></div>}

            <button className="btn primary big wide" type="submit" disabled={busy}>
              {busy ? <Spinner size={18} /> : <Icon name={mode === "register" ? "sparkles" : "arrow"} size={18} />}
              {mode === "login" ? t("Sign in", "تسجيل الدخول") : t("Create free account", "إنشاء حساب مجاني")}
            </button>
          </form>

          <div className="auth-switch">
            {mode === "login" && (
              <span>{t("New to SMART FIX 3D?", "جديد في SMART FIX 3D؟")} <button className="link-btn strong" type="button" onClick={() => switchMode("register")}>{t("Create an account", "أنشئ حساباً")}</button></span>
            )}
            {mode === "register" && <span>{t("Already have an account?", "لديك حساب بالفعل؟")} <button className="link-btn strong" type="button" onClick={() => switchMode("login")}>{t("Sign in", "تسجيل الدخول")}</button></span>}
          </div>

          <div className="auth-trust">
            <span><Icon name="shield" size={14} /> {t("Encrypted transport", "اتصال مشفر")}</span>
            <span><Icon name="lock" size={14} /> {t("Private images", "صور خاصة")}</span>
            <span><Icon name="check" size={14} /> {t("Free, no card required", "مجاني، بلا بطاقة")}</span>
          </div>
        </section>
      </div>
      <footer className="auth-footer">
        <div className="auth-footer-links">
          <Link to="/privacy">{t("Privacy Policy", "سياسة الخصوصية")}</Link>
          <Link to="/terms">{t("Terms of Use", "شروط الاستخدام")}</Link>
          <Link to="/about">{t("About & Contact", "من نحن والتواصل")}</Link>
        </div>
        {t("SMART FIX 3D is an educational diagnostic assistant, not a replacement for a qualified technician.", "SMART FIX 3D مساعد تشخيص تعليمي وليس بديلاً عن فني مؤهل.")}
      </footer>
    </div>
  );
}
