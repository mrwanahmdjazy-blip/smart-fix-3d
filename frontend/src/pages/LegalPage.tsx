import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { Icon } from "../components/Icons";
import { Logo } from "../components/Logo";
import { useI18n } from "../i18n";
import { useAuth } from "../store";

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="legal-section">
      <h3>{title}</h3>
      {children}
    </section>
  );
}

function LegalFooterLinks() {
  const { t } = useI18n();
  return (
    <div className="legal-foot-nav">
      <Link to="/privacy">{t("Privacy Policy", "سياسة الخصوصية")}</Link>
      <Link to="/terms">{t("Terms of Use", "شروط الاستخدام")}</Link>
      <Link to="/about">{t("About & Contact", "من نحن والتواصل")}</Link>
    </div>
  );
}

export default function LegalPage({ kind }: { kind: "privacy" | "terms" | "about" }) {
  const { t, lang, setLang } = useI18n();
  const { token } = useAuth();
  const backTo = token ? "/" : "/login";
  const updated = t("Last updated: December 2026", "آخر تحديث: ديسمبر 2026");

  return (
    <div className="shared-page legal-page">
      <header className="shared-header">
        <Link to={backTo} className="logo-link"><Logo size={40} /></Link>
        <div className="shared-header-actions">
          <button className="lang-toggle" onClick={() => setLang(lang === "en" ? "ar" : "en")} aria-label={t("Switch language", "تبديل اللغة")}>
            <Icon name="globe" size={16} /> {lang === "en" ? "العربية" : "English"}
          </button>
          <Link to={backTo} className="btn ghost small"><Icon name={token ? "home" : "arrow"} size={15} /> {token ? t("Back to app", "العودة للتطبيق") : t("Sign in", "تسجيل الدخول")}</Link>
        </div>
      </header>

      <main className="legal-wrap">
        <div className="glass panel legal-card">
          {kind === "privacy" && (
            <>
              <span className="eyebrow">{t("LEGAL", "قانوني")}</span>
              <h1>{t("Privacy Policy", "سياسة الخصوصية")}</h1>
              <p className="legal-meta">{updated}</p>
              <Section title={t("1. What we collect", "1. البيانات التي نجمعها")}>
                <ul>
                  <li>{t("Account data: name, email address, country (optional), and your language preference.", "بيانات الحساب: الاسم، البريد الإلكتروني، الدولة (اختياري)، ولغة الاستخدام.")}</li>
                  <li>{t("Diagnostic content: the problem description you write, answers to clarifying questions, and the photos you upload.", "محتوى التشخيص: وصف المشكلة الذي تكتبه، إجاباتك على أسئلة التوضيح، والصور التي ترفعها.")}</li>
                  <li>{t("Technical data: basic server logs (IP address, time, request path) for security, rate limits, and error tracking.", "بيانات تقنية: سجلات السيرفر الأساسية (عنوان IP، الوقت، مسار الطلب) للأمان وحدود الاستخدام وتتبع الأخطاء.")}</li>
                </ul>
              </Section>
              <Section title={t("2. How we use your data", "2. كيف نستخدم بياناتك")}>
                <p>{t("We use your data only to run the service: generating AI-assisted diagnostics, saving your private history and reports, showing your 3D views, and protecting the app from abuse.", "نستخدم بياناتك فقط لتشغيل الخدمة: توليد التشخيص بمساعدة الذكاء الاصطناعي، حفظ سجلك وتقاريرك الخاصة، عرض العروض ثلاثية الأبعاد، وحماية التطبيق من الإساءة.")}</p>
              </Section>
              <Section title={t("3. Who processes your data", "3. من يعالج بياناتك")}>
                <ul>
                  <li>{t("Google Gemini: your text and uploaded photos are sent to the Gemini API to produce the diagnosis and assistant answers.", "Google Gemini: يُرسل نصك وصورك المرفوعة إلى واجهة Gemini لإنتاج التشخيص وإجابات المساعد.")}</li>
                  <li>{t("Hosting provider: stores the database, uploaded files, and application logs.", "مزوّد الاستضافة: يخزن قاعدة البيانات والملفات المرفوعة وسجلات التطبيق.")}</li>
                </ul>
                <p>{t("We do not sell your personal data.", "نحن لا نبيع بياناتك الشخصية.")}</p>
              </Section>
              <Section title={t("4. Photos and shared reports", "4. الصور والتقارير المشتركة")}>
                <p>{t("Uploaded photos stay private and are not shown in shared links. A shared report is read-only, and you can revoke its link at any time from your history. Other users cannot open your diagnostics.", "الصور المرفوعة تبقى خاصة ولا تظهر في الروابط المشتركة. التقرير المشترك للقراءة فقط، ويمكنك إلغاء رابطه في أي وقت من سجلك. لا يستطيع المستخدمون الآخرون فتح تشخيصاتك.")}</p>
              </Section>
              <Section title={t("5. Storage and security", "5. الحفظ والأمان")}>
                <p>{t("Passwords are stored as hashes. Traffic is encrypted in transit (HTTPS). Local storage in your browser keeps only your sign-in token and language choice. No service is 100% secure, so keep your password private.", "تُخزن كلمات المرور بصيغة مشفرة. الاتصال مشفر (HTTPS). التخزين المحلي في متصفحك يحتفظ فقط برمز الدخول واللغة. لا توجد خدمة آمنة 100%، لذا احفظ كلمة مرورك.")}</p>
              </Section>
              <Section title={t("6. Your rights", "6. حقوقك")}>
                <p>{t("From Profile you can export a JSON copy of your account, or delete your account and all related diagnostics, reports, favorites, and records. Deletion cannot be undone.", "من الملف الشخصي يمكنك تنزيل نسخة JSON من حسابك، أو حذف حسابك مع كل التشخيصات والتقارير والمفضلة والسجلات المرتبطة. الحذف لا يمكن التراجع عنه.")}</p>
              </Section>
              <Section title={t("7. Contact", "7. التواصل")}>
                <p>{t("For any privacy question or request, use the ", "لأي سؤال أو طلب يخص الخصوصية، استخدم صفحة ")}<Link to="/report-problem" className="inline-link">{t("Report a Problem", "الإبلاغ عن مشكلة")}</Link>{t(" page inside the app and choose the feedback type.", " داخل التطبيق واختر نوع الملاحظة.")}</p>
              </Section>
            </>
          )}

          {kind === "terms" && (
            <>
              <span className="eyebrow">{t("LEGAL", "قانوني")}</span>
              <h1>{t("Terms of Use", "شروط الاستخدام")}</h1>
              <p className="legal-meta">{updated}</p>
              <Section title={t("1. The service", "1. الخدمة")}>
                <p>{t("SMART FIX 3D is an educational diagnostic assistant. It suggests likely faults and shows representative 3D models. It does not replace a certified technician, and it does not test your device physically.", "SMART FIX 3D مساعد تشخيص تعليمي. يقترح الأعطال المحتملة ويعرض نماذج ثلاثية الأبعاد تمثيلية. لا يغني عن فني مؤهل، ولا يفحص جهازك فعلياً.")}</p>
              </Section>
              <Section title={t("2. Free access", "2. الوصول المجاني")}>
                <ul>
                  <li>{t("SMART FIX 3D is free. Every page and tool is available to every registered account with no trial, subscription, card or payment.", "SMART FIX 3D مجاني. كل الصفحات والأدوات متاحة لكل حساب مسجل بلا تجربة ولا اشتراك ولا بطاقة ولا دفع.")}</li>
                </ul>
              </Section>
              <Section title={t("3. Safety", "3. السلامة")}>
                <p>{t("Diagnostics are estimates, not guarantees. For high-voltage systems, damaged lithium batteries, brakes, steering, gas appliances, refrigerants, or dangerous mechanics, stop use and contact a qualified technician. Always follow the safety warning shown in the app.", "التشخيص تقدير وليس ضماناً. في أنظمة الجهد العالي، بطاريات الليثيوم التالفة، الفرامل، التوجيه، أجهزة الغاز، غازات التبريد، أو الميكانيكا الخطرة، توقف عن الاستخدام وتواصل مع فني مؤهل. اتبع دائماً تحذير السلامة الظاهر في التطبيق.")}</p>
              </Section>
              <Section title={t("4. Your account", "4. حسابك")}>
                <p>{t("Keep your password private. You are responsible for activity under your account. Do not misuse the service, try to bypass limits, or upload illegal or harmful content.", "احفظ كلمة مرورك. أنت مسؤول عن النشاط في حسابك. لا تسيء استخدام الخدمة أو تتجاوز الحدود أو ترفع محتوى غير قانوني أو ضار.")}</p>
              </Section>
              <Section title={t("5. 3D models and content", "5. النماذج والمحتوى")}>
                <p>{t("3D models are original representative educational models, not manufacturer CAD. Internal layout may differ from a physical device. AI answers can be incomplete or wrong; verify important steps before acting.", "النماذج ثلاثية الأبعاد تعليمية تمثيلية ومن صنعنا، وليست مخططات المصنّع. قد يختلف الترتيب الداخلي عن الجهاز الحقيقي. إجابات الذكاء الاصطناعي قد تكون ناقصة أو خاطئة؛ تحقق من الخطوات المهمة قبل التنفيذ.")}</p>
              </Section>
              <Section title={t("6. Changes and liability", "6. التغييرات والمسؤولية")}>
                <p>{t("We may update the service or these terms. The service is provided as is, without guarantees. To the extent allowed by law, we are not liable for damage caused by relying on a diagnostic estimate.", "قد نحدّث الخدمة أو هذه الشروط. تُقدَّم الخدمة كما هي بدون ضمانات. بالحدود التي يسمح بها القانون، لسنا مسؤولين عن ضرر ناتج عن الاعتماد على تقدير تشخيصي.")}</p>
              </Section>
              <Section title={t("7. Contact", "7. التواصل")}>
                <p>{t("For any question about these terms, use the ", "لأي سؤال حول هذه الشروط، استخدم صفحة ")}<Link to="/report-problem" className="inline-link">{t("Report a Problem", "الإبلاغ عن مشكلة")}</Link>{t(" page inside the app.", " داخل التطبيق.")}</p>
              </Section>
            </>
          )}

          {kind === "about" && (
            <>
              <span className="eyebrow">{t("ABOUT", "من نحن")}</span>
              <h1>{t("About SMART FIX 3D", "عن SMART FIX 3D")}</h1>
              <p className="legal-meta">{updated}</p>
              <Section title={t("What we build", "ماذا نقدّم")}>
                <p>{t("SMART FIX 3D is an AI-assisted diagnostic platform for phones, laptops, cars, and refrigerators. Describe a problem, add photos, answer a few clarifying questions, and get a structured report with likely causes, tests, and safety notes. Explore the affected parts in an interactive 3D laboratory.", "SMART FIX 3D منصة تشخيص بمساعدة الذكاء الاصطناعي للهواتف والحواسيب والسيارات والثلاجات. صف المشكلة وأضف صوراً وأجب عن أسئلة توضيحية قليلة لتحصل على تقرير منظم بالأسباب المحتملة والاختبارات وملاحظات السلامة. استكشف الأجزاء المتأثرة في مختبر ثلاثي الأبعاد تفاعلي.")}</p>
              </Section>
              <Section title={t("How it works", "كيف يعمل")}>
                <ul>
                  <li>{t("AI diagnosis: Google Gemini vision model with a strict answer format and automatic model fallback.", "التشخيص الذكي: نموذج رؤية من Google Gemini بصيغة إجابة صارمة وتبديل تلقائي للموديل عند الحاجة.")}</li>
                  <li>{t("3D models: original representative educational models built for this app, not manufacturer CAD.", "النماذج ثلاثية الأبعاد: نماذج تعليمية تمثيلية أصلية بُنيت لهذا التطبيق، وليست مخططات المصنّع.")}</li>
                  <li>{t("Safety first: hazardous steps are replaced with a warning and a referral to a qualified technician.", "السلامة أولاً: الخطوات الخطرة تُستبدل بتحذير وإحالة إلى فني مؤهل.")}</li>
                  <li>{t("Two languages: full Arabic (RTL) and English (LTR) support.", "لغتان: دعم كامل للعربية (من اليمين لليسار) والإنجليزية (من اليسار لليمين).")}</li>
                </ul>
              </Section>
              <Section title={t("Contact us", "تواصل معنا")}>
                <p>{t("Questions, bug reports, or suggestions are welcome. Sign in and open the ", "نرحب بالأسئلة وبلاغات الأخطاء والاقتراحات. سجّل الدخول وافتح صفحة ")}<Link to="/report-problem" className="inline-link">{t("Report a Problem", "الإبلاغ عن مشكلة")}</Link>{t(" page; your message goes directly to the team with the current page attached.", "؛ تصل رسالتك مباشرة للفريق مع الصفحة الحالية مرفقة.")}</p>
              </Section>
              <Section title={t("Important notice", "ملاحظة مهمة")}>
                <p>{t("SMART FIX 3D is an educational diagnostic assistant, not a replacement for a certified technician. Reports never claim physical testing.", "SMART FIX 3D مساعد تشخيص تعليمي وليس بديلاً عن فني مؤهل. التقارير لا تدّعي أبداً إجراء فحص فعلي.")}</p>
              </Section>
            </>
          )}

          <LegalFooterLinks />
        </div>
      </main>
      <footer className="auth-footer">{t("SMART FIX 3D is an educational diagnostic assistant, not a replacement for a qualified technician.", "SMART FIX 3D مساعد تشخيص تعليمي وليس بديلاً عن فني مؤهل.")}</footer>
    </div>
  );
}
