import { useEffect, useMemo, useRef, useState, type FormEvent } from "react";
import { api, errorMessage, safeHttpUrl } from "../api";
import { Icon } from "../components/Icons";
import { ErrorBox, LoadingBlock, SafetyBanner, Spinner } from "../components/UI";
import { useI18n } from "../i18n";
import type { AssistantReply, CategoryInfo, DeviceModelInfo } from "../types";

interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  meta?: AssistantReply;
}

const QUICK: { en: string; ar: string }[] = [
  { en: "How do I use SMART FIX 3D?", ar: "كيف أستخدم SMART FIX 3D؟" },
  { en: "How do I report a bug in the app?", ar: "كيف أبلّغ عن مشكلة في التطبيق؟" },
  { en: "What signs mean I should stop using the device?", ar: "ما العلامات التي تعني أنه يجب إيقاف استخدام الجهاز؟" },
  { en: "Why can a device overheat under load?", ar: "لماذا قد يسخن الجهاز تحت الحمل؟" },
  { en: "How can I tell whether a battery is aging or faulty?", ar: "كيف أعرف إن كانت البطارية متقادمة أم معطلة؟" },
  { en: "What information helps a technician diagnose faster?", ar: "ما المعلومات التي تساعد الفني على التشخيص أسرع؟" },
];

export default function AssistantPage() {
  const { t, tl, lang, date } = useI18n();
  const [models, setModels] = useState<DeviceModelInfo[]>([]);
  const [modelId, setModelId] = useState<number>(0);
  const [loadingModels, setLoadingModels] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<{ code: string; message: string } | null>(null);
  const endRef = useRef<HTMLDivElement>(null);

  async function loadModels() {
    setLoadingModels(true); setLoadError("");
    try {
      const res = await api.get<{ categories: CategoryInfo[] }>("/catalog/categories");
      setModels(res.categories.flatMap((c) => c.models));
    } catch (e) { setLoadError(errorMessage(e).message); }
    finally { setLoadingModels(false); }
  }
  useEffect(() => { loadModels(); }, []);
  useEffect(() => { endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [messages, sending]);

  const selectedModel = useMemo(() => models.find((m) => m.id === modelId) || null, [models, modelId]);

  async function send(text: string) {
    const content = text.trim();
    if (!content || sending) return;
    setError(null);
    const nextMessages: ChatMessage[] = [...messages, { role: "user", content }];
    setMessages(nextMessages);
    setInput("");
    setSending(true);
    try {
      const res = await api.post<AssistantReply>("/assistant/chat", {
        messages: nextMessages.slice(-10).map((m) => ({ role: m.role, content: m.content })),
        device_model_id: modelId || null,
        language: lang,
      });
      setMessages([...nextMessages, { role: "assistant", content: res.reply, meta: res }]);
    } catch (e) {
      const info = errorMessage(e);
      setError(info);
    } finally { setSending(false); }
  }

  function submit(e: FormEvent) { e.preventDefault(); send(input); }
  function resetChat() { setMessages([]); setError(null); setInput(""); }

  if (loadingModels) return <div className="page" aria-busy="true"><LoadingBlock label={t("Loading assistant context…", "جارٍ تحميل سياق المساعد…")} /></div>;
  if (loadError) return <div className="page"><ErrorBox message={loadError} onRetry={loadModels} /></div>;

  return (
    <div className="page assistant-page">
      <div className="page-head">
        <div><span className="eyebrow">{t("AI ASSISTANT", "المساعد الذكي")}</span><h1>{t("Technical guidance, with limits stated", "إرشاد فني مع توضيح الحدود")}</h1><p>{t("Ask about devices, components, safe next steps or how to use SMART FIX 3D. The assistant uses stored knowledge and never claims to test a device.", "اسأل عن الأجهزة المدعومة والمكونات والخطوات الآمنة. يستخدم المساعد المعرفة المخزنة ولا يدّعي فحص أي جهاز.")}</p></div>
        <div className="page-head-actions">{messages.length > 0 && <button className="btn ghost small" onClick={resetChat}><Icon name="plus" size={15} /> {t("New conversation", "محادثة جديدة")}</button>}</div>
      </div>

      <div className="assistant-layout">
        <section className="chat-panel glass">
          <div className="chat-scroll" aria-busy={sending} aria-live="polite">
            {messages.length === 0 && (
              <div className="chat-welcome">
                <span className="chat-bot-orb"><Icon name="bot" size={36} /></span>
                <h2>{t("How can I help?", "كيف أساعدك؟")}</h2>
                <p>{t("I give cautious educational guidance about supported devices. For dangerous symptoms, I will tell you to stop and seek a qualified technician. I cannot replace a physical inspection.", "أقدم إرشاداً تعليمياً حذراً حول الأجهزة المدعومة. عند الأعراض الخطرة سأنصحك بالتوقف ومراجعة فني مؤهل. لا أستطيع أن أحل محل الفحص الفعلي.")}</p>
                <div className="quick-prompts">
                  {QUICK.map((q) => <button key={q.en} className="quick-prompt" onClick={() => send(tl(q.en, q.ar))}>{tl(q.en, q.ar)} <Icon name="arrow" size={13} /></button>)}
                </div>
              </div>
            )}
            {messages.map((m, i) => (
              <div key={i} className={`chat-row ${m.role}`}>
                {m.role === "assistant" && <span className="chat-avatar"><Icon name="bot" size={19} /></span>}
                <div className="chat-col">
                  <div className={`chat-bubble ${m.role}`}>
                    <p dir={lang === "ar" ? "rtl" : "ltr"}>{m.content}</p>
                  </div>
                  {m.meta && (
                    <div className="chat-meta">
                      {m.meta.safety_level !== "normal" && <SafetyBanner level={m.meta.safety_level} notices={m.meta.safety?.notices} professional={m.meta.professional_help_required} />}
                      {m.meta.follow_up_questions?.length > 0 && (
                        <div className="chat-followups">
                          {m.meta.needs_clarification && <span className="chat-clarify-note"><Icon name="info" size={12} /> {t("Answer these so I can give you a more accurate answer:", "أجب عن هذه الأسئلة لأعطيك إجابة أدق:")}</span>}
                          {m.meta.follow_up_questions.map((q, j) => <button key={j} className="chip-btn" onClick={() => send(q)}>{q} <Icon name="arrow" size={12} /></button>)}
                        </div>
                      )}
                      {m.meta.references?.length > 0 && (
                        <div className="chat-refs">
                          <strong><Icon name="book" size={13} /> {t("References", "المراجع")}</strong>
                          {m.meta.references.map((r, j) => <a key={j} href={safeHttpUrl(r.url) || undefined} target="_blank" rel="noreferrer">{r.title} · {r.publisher} <Icon name="arrow" size={11} /></a>)}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              </div>
            ))}
            {sending && (
              <div className="chat-row assistant">
                <span className="chat-avatar"><Icon name="bot" size={19} /></span>
                <div className="chat-bubble assistant typing" role="status" aria-live="polite">
                  <Spinner size={15} />
                  <span className="sr-only">{t("Assistant is writing a reply…", "المساعد يكتب الرد…")}</span>
                </div>
              </div>
            )}
            {error && (
              <div className="form-error" role="alert">
                <Icon name="alert" size={18} />
                <div>
                  <strong>{error.code === "AI_NOT_CONFIGURED" ? t("AI provider is not configured", "مزوّد الذكاء الاصطناعي غير مهيأ") : t("The assistant could not answer", "تعذر على المساعد الإجابة")}</strong>
                  <p>{error.message}</p>
                  {error.code === "AI_NOT_CONFIGURED" && <p className="tiny">{t("Set GEMINI_API_KEY on the backend and restart the API. No answer was generated or stored.", "عيّن GEMINI_API_KEY في الخادم وأعد تشغيل الواجهة البرمجية. لم يُنشأ رد أو يُخزن.")}</p>}
                </div>
                {error.code !== "AI_NOT_CONFIGURED" && <button className="btn ghost small" onClick={() => send(messages.filter((m) => m.role === "user").slice(-1)[0]?.content || "")}>{t("Retry", "إعادة المحاولة")}</button>}
              </div>
            )}
            <div ref={endRef} />
          </div>
          <form className="chat-input-row" onSubmit={submit}>
            <textarea value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(input); } }} rows={1} maxLength={4000} placeholder={t("Ask about a symptom, component or safe next step…", "اسأل عن عرض أو مكون أو خطوة آمنة تالية…")} disabled={sending} aria-label={t("Message the AI assistant", "راسل المساعد الذكي")} />
            <button className="btn primary" type="submit" disabled={sending || !input.trim()} aria-label={t("Send message", "إرسال الرسالة")}>{sending ? <Spinner size={17} /> : <Icon name="send" size={17} />}</button>
          </form>
          <p className="chat-disclaimer"><Icon name="info" size={12} /> {t("AI responses can be wrong or incomplete. Confidence is not certainty. Never use this chat for emergency decisions or hazardous repairs.", "قد تكون ردود الذكاء الاصطناعي خاطئة أو ناقصة. الثقة ليست يقيناً. لا تستخدم هذه المحادثة لقرارات الطوارئ أو الإصلاحات الخطرة.")}</p>
        </section>

        <aside className="assistant-side">
          <section className="glass panel">
            <span className="eyebrow">{t("CONVERSATION CONTEXT", "سياق المحادثة")}</span>
            <h3>{t("Selected device (optional)", "الجهاز المحدد (اختياري)")}</h3>
            <label className="field">
              <select value={modelId} onChange={(e) => setModelId(Number(e.target.value))}>
                <option value={0}>{t("No specific model", "بدون طراز محدد")}</option>
                {models.map((m) => <option key={m.id} value={m.id}>{m.manufacturer_name} {m.name} · {m.version}</option>)}
              </select>
            </label>
            {selectedModel ? (
              <p className="small muted">{t("Answers will be limited to this supported model and its", "ستقتصر الإجابات على هذا الطراز المدعوم ومكوناته البالغة")} {selectedModel.components.length} {t("catalog components.", "مكوناً في الكتالوج.")}</p>
            ) : (
              <p className="small muted">{t("Without a model, the assistant answers from general knowledge and may ask for the exact model.", "بدون طراز يجيب المساعد من المعرفة العامة وقد يطلب الطراز المحدد.")}</p>
            )}
            <div className="side-note"><Icon name="shield" size={16} /><p>{t("Hazardous systems (high voltage, batteries, brakes, gas, refrigerant) are always referred to qualified technicians.", "تُحال الأنظمة الخطرة (الجهد العالي، البطاريات، الفرامل، الغاز، غاز التبريد) دائماً إلى فنيين مؤهلين.")}</p></div>
          </section>
          <section className="glass panel">
            <h3>{t("Privacy", "الخصوصية")}</h3>
            <p className="small muted">{t("Chat messages are sent to the configured AI provider only to answer the current conversation. They are not saved to your diagnostic history. Do not include personal or sensitive data.", "تُرسل رسائل المحادثة إلى مزوّد الذكاء الاصطناعي المهيأ للإجابة عن المحادثة الحالية فقط. لا تُحفظ في سجل التشخيص. لا تضمّن بيانات شخصية أو حساسة.")}</p>
          </section>
        </aside>
      </div>
    </div>
  );
}
