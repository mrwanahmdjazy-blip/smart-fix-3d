import { safeHttpUrl, staticUrl } from "../api";
import { useI18n } from "../i18n";
import type { DiagnosticOut, Lang } from "../types";
import { Icon } from "./Icons";
import { ConfidenceBar, SafetyBanner, StatusBadge } from "./UI";

export interface SharedReport {
  report_number: string;
  created_at: string;
  model_name: string;
  manufacturer: string;
  version: string;
  language: Lang;
  problem_description: string;
  symptoms: string[];
  status: "confirmed" | "likely" | "uncertain";
  confidence: number;
  summary: string;
  safety_level: "normal" | "caution" | "danger";
  professional_help_required: boolean;
  result: DiagnosticOut["result"];
  screenshots: string[];
}

type ReportData = DiagnosticOut | SharedReport;

const PRIORITY_CLASS: Record<string, string> = { now: "red", soon: "amber", routine: "cyan" };

export default function ReportView({ data, onOpenLab, onOpenComponent }: { data: ReportData; onOpenLab?: () => void; onOpenComponent?: (slug: string) => void }) {
  const { t, tl, date, percent } = useI18n();
  const r = data.result;
  const causes = r.possible_causes || [];
  const affected = r.affected_components || [];
  const observations = r.observations || [];
  const actions = r.recommended_actions || [];
  const followups = r.follow_up_questions || [];
  const clarifications = r.clarifications || [];
  const references = r.references || [];
  const notices = r.safety?.notices || [];
  const causeLang = data.language;
  const contentIsRtl = causeLang === "ar";

  return (
    <article className="report-view">
      <header className="report-head glass">
        <div className="report-head-main">
          <span className="eyebrow">{t("AI-ASSISTED DIAGNOSTIC REPORT", "تقرير تشخيص بمساعدة الذكاء الاصطناعي")}</span>
          <h2>{data.report_number} <span className="report-device">· {data.manufacturer} {data.model_name}</span></h2>
          <div className="report-meta">
            <span><Icon name="clock" size={14} /> {date(data.created_at)}</span>
            {data.version && <span><Icon name="chip" size={14} /> {t("Version", "الإصدار")}: {data.version}</span>}
            <StatusBadge status={data.status} />
          </div>
        </div>
        <div className="report-head-side">
          <ConfidenceBar value={data.confidence} />
          <p className="tiny muted">{t("Confidence is an AI estimate, not a calibrated probability.", "الثقة تقدير من الذكاء الاصطناعي وليست احتمالاً معايراً.")}</p>
          {onOpenLab && <button className="btn primary small" onClick={onOpenLab}><Icon name="cube" size={15} /> {t("Open in 3D Lab", "افتح في المختبر ثلاثي الأبعاد")}</button>}
        </div>
      </header>

      <SafetyBanner level={r.safety_level || data.safety_level} notices={notices} professional={r.professional_help_required || data.professional_help_required} />

      <div className="report-grid">
        <section className="report-section glass span-2">
          <h3><span className="sec-num">01</span> {t("Problem description", "وصف المشكلة")}</h3>
          <p className="report-problem" dir={contentIsRtl ? "rtl" : "ltr"}>{data.problem_description}</p>
          {data.symptoms.length > 0 && (
            <div className="chip-row">
              {data.symptoms.map((s) => <span key={s} className="tag">{s}</span>)}
            </div>
          )}
          {clarifications.length > 0 && (
            <div className="clarify-recap">
              <span className="obs-label">{t("Clarifying answers", "إجابات التوضيح")}</span>
              {clarifications.map((c, i) => (
                <p key={i} className="small" dir={contentIsRtl ? "rtl" : "ltr"}><strong>{c.question}</strong> {c.answer}</p>
              ))}
            </div>
          )}
        </section>

        <section className="report-section glass span-2">
          <h3><span className="sec-num">02</span> {t("AI findings summary", "ملخص نتائج الذكاء الاصطناعي")}</h3>
          <p className="lead" dir={contentIsRtl ? "rtl" : "ltr"}>{r.summary}</p>
          <p className="tiny muted"><Icon name="info" size={13} /> {t("Generated from your description, uploaded photos and the stored knowledge base. No physical test was performed.", "أُنشئ من وصفك والصور المرفوعة وقاعدة المعرفة المخزنة. لم يُجرَ أي فحص فعلي للجهاز.")}</p>
        </section>

        <section className="report-section glass">
          <h3><span className="sec-num">03</span> {t("Possible causes", "الأسباب المحتملة")}</h3>
          {causes.length === 0 && <p className="muted">{t("No ranked causes were returned. More information is needed.", "لم تُعرض أسباب مرتبة. هناك حاجة لمعلومات إضافية.")}</p>}
          <div className="cause-list">
            {causes.map((c, i) => (
              <div className="cause-card" key={`${c.title}-${i}`}>
                <div className="cause-top">
                  <strong dir={contentIsRtl ? "rtl" : "ltr"}>{c.title}</strong>
                  <span className={`badge outline-${c.likelihood === "high" ? "amber" : c.likelihood === "medium" ? "cyan" : "slate"}`}>
                    {c.likelihood === "high" ? t("High", "مرتفع") : c.likelihood === "medium" ? t("Medium", "متوسط") : t("Low", "منخفض")}
                  </span>
                </div>
                <p dir={contentIsRtl ? "rtl" : "ltr"}>{c.explanation}</p>
                {c.evidence?.length > 0 && (
                  <ul className="evidence-list" dir={contentIsRtl ? "rtl" : "ltr"}>
                    {c.evidence.map((ev, j) => <li key={j}>{ev}</li>)}
                  </ul>
                )}
              </div>
            ))}
          </div>
        </section>

        <section className="report-section glass">
          <h3><span className="sec-num">04</span> {t("Affected components", "المكونات المتأثرة")}</h3>
          {affected.length === 0 && <p className="muted">{t("No catalog component was identified with enough confidence.", "لم يُحدد مكون من الكتالوج بثقة كافية.")}</p>}
          <div className="affected-list">
            {affected.map((c, i) => {
              const name = tl(c.name_en, c.name_ar, c.name);
              return (
                <button key={`${c.component_slug}-${i}`} className={`affected-item ${onOpenComponent || onOpenLab ? "clickable" : ""}`} onClick={() => { if (onOpenComponent) onOpenComponent(c.component_slug); else if (onOpenLab) onOpenLab(); }} disabled={!onOpenComponent && !onOpenLab}>
                  <span className="affected-idx">{i + 1}</span>
                  <span className="affected-body">
                    <strong>{name}</strong>
                    <p dir={contentIsRtl ? "rtl" : "ltr"}>{c.relevance}</p>
                    <ConfidenceBar value={c.confidence} showLabel={false} />
                  </span>
                  <span className="affected-conf">{percent(c.confidence)}</span>
                  {(onOpenComponent || onOpenLab) && <Icon name="cube" size={16} />}
                </button>
              );
            })}
          </div>
        </section>

        <section className="report-section glass">
          <h3><span className="sec-num">05</span> {t("Supporting observations", "الملاحظات الداعمة")}</h3>
          {observations.length === 0 && <p className="muted">{t("No observations recorded.", "لم تُسجل ملاحظات.")}</p>}
          <div className="obs-list">
            {observations.map((o, i) => (
              <div className="obs-item" key={i}>
                <span className={`obs-src src-${o.source}`}><Icon name={o.source === "image" ? "image" : o.source === "knowledge" ? "book" : "file"} size={15} /></span>
                <div>
                  <span className="obs-label">{o.source === "image" ? t("From image", "من الصورة") : o.source === "knowledge" ? t("From knowledge base", "من قاعدة المعرفة") : t("From description", "من الوصف")}</span>
                  <p dir={contentIsRtl ? "rtl" : "ltr"}>{o.detail}</p>
                </div>
              </div>
            ))}
          </div>
        </section>

        <section className="report-section glass">
          <h3><span className="sec-num">06</span> {t("Recommended next steps", "الخطوات التالية الموصى بها")}</h3>
          <div className="action-list">
            {actions.map((a, i) => (
              <div className="action-item" key={i}>
                <span className={`action-prio outline-${PRIORITY_CLASS[a.priority] || "cyan"}`}>{a.priority === "now" ? t("Now", "فوراً") : a.priority === "soon" ? t("Soon", "قريباً") : t("Routine", "دوري")}</span>
                <div>
                  <p dir={contentIsRtl ? "rtl" : "ltr"}>{a.action}</p>
                  {a.safety_note && <small className="safety-note"><Icon name="alert" size={13} /> {a.safety_note}</small>}
                </div>
              </div>
            ))}
          </div>
        </section>

        {followups.length > 0 && (
          <section className="report-section glass span-2">
            <h3><span className="sec-num">07</span> {t("Questions that can reduce uncertainty", "أسئلة تقلل عدم اليقين")}</h3>
            <ul className="follow-list" dir={contentIsRtl ? "rtl" : "ltr"}>
              {followups.map((q, i) => <li key={i}>{q}</li>)}
            </ul>
            <p className="tiny muted">{t("Run a new diagnosis and add these answers for a sharper result.", "أجرِ تشخيصاً جديداً وأضف هذه الإجابات لنتيجة أدق.")}</p>
          </section>
        )}

        {data.screenshots.length > 0 && (
          <section className="report-section glass span-2">
            <h3><span className="sec-num">3D</span> {t("3D visualization captures", "لقطات التصور ثلاثي الأبعاد")}</h3>
            <div className="report-shots">
              {data.screenshots.map((src, i) => (
                <a key={i} href={staticUrl(src) || undefined} target="_blank" rel="noreferrer" className="report-shot">
                  <img src={staticUrl(src)} alt={`${t("3D capture", "لقطة ثلاثية الأبعاد")} ${i + 1}`} loading="lazy" />
                </a>
              ))}
            </div>
          </section>
        )}

        <section className="report-section glass span-2">
          <h3><span className="sec-num">08</span> {t("Technical references", "المراجع الفنية")}</h3>
          {references.length === 0 && <p className="muted">{t("No external references were cited for this diagnosis.", "لم تُستشهد مراجع خارجية لهذا التشخيص.")}</p>}
          <ol className="ref-list">
            {references.map((ref, i) => (
              <li key={`${ref.url}-${i}`}>
                <a href={safeHttpUrl(ref.url) || undefined} target="_blank" rel="noreferrer">{ref.title} <Icon name="arrow" size={13} /></a>
                <span>{ref.publisher}</span>
              </li>
            ))}
          </ol>
          <p className="tiny muted">{t("The 3D asset shown in the lab is a representative educational model, not manufacturer CAD. Only the selected catalog model is in scope.", "النموذج ثلاثي الأبعاد في المختبر تمثيلي تعليمي وليس رسومات هندسية من الشركة المصنعة. الطراز المحدد من الكتالوج وحده ضمن النطاق.")}</p>
        </section>
      </div>
    </article>
  );
}
