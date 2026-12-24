from __future__ import annotations

import io
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from ..config import get_settings
from ..models import Diagnostic, utcnow

ARABIC_FONT = "SmartFixArabic"
_font_registered = False


def _ensure_font() -> bool:
    global _font_registered
    if _font_registered:
        return True
    font_path = get_settings().static_dir / "fonts" / "Amiri-Regular.ttf"
    if not font_path.exists():
        return False
    try:
        pdfmetrics.registerFont(TTFont(ARABIC_FONT, str(font_path)))
        _font_registered = True
    except Exception:
        return False
    return _font_registered


def _shape_ar(text: str) -> str:
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        return get_display(arabic_reshaper.reshape(text))
    except Exception:
        return text


def _styles(lang: str):
    use_ar = lang == "ar" and _ensure_font()
    font = ARABIC_FONT if use_ar else "Helvetica"
    bold = ARABIC_FONT if use_ar else "Helvetica-Bold"
    align = 2 if use_ar else 0  # 2 = right, 0 = left

    def P(name, size, leading, color="#14212b", space_after=3, bold_font=False):
        return ParagraphStyle(
            name, fontName=bold if bold_font else font, fontSize=size, leading=leading,
            textColor=colors.HexColor(color), alignment=align, spaceAfter=space_after,
            wordWrap="RTL" if use_ar else None,
        )

    return use_ar, {
        "title": P("title", 24, 30, "#111714", 2, True),
        "subtitle": P("subtitle", 10, 14, "#1f7a5c", 8, True),
        "h2": P("h2", 13, 18, "#14532d", 4, True),
        "body": P("body", 10, 15, "#1f2937", 4),
        "small": P("small", 8.5, 12, "#4b5563", 3),
        "label": P("label", 8, 11, "#1f7a5c", 1, True),
        "banner": P("banner", 9.5, 14, "#14212b", 3, True),
    }


def _t(text, lang: str, use_ar: bool) -> str:
    value = str(text or "")
    value = _shape_ar(value) if use_ar else value
    return escape(value)


def generate_report_pdf(diag: Diagnostic, lang: str = "en") -> bytes:
    settings = get_settings()
    use_ar, S = _styles(lang)
    ar = lang == "ar"
    result = diag.result or {}
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
        title=f"SMART FIX 3D Report #{diag.id}", author="SMART FIX 3D",
    )
    story = []

    def T(en: str, ar_text: str) -> str:
        return ar_text if ar else en

    story.append(Paragraph("SMART FIX 3D", S["title"]))
    story.append(Paragraph(T("AI-ASSISTED DIAGNOSTIC REPORT", "تقرير تشخيص بمساعدة الذكاء الاصطناعي"), S["subtitle"]))

    model = diag.model
    meta_rows = [
        [T("Report ID", "رقم التقرير"), f"SF3D-{diag.id:06d}"],
        [T("Diagnostic date (UTC)", "تاريخ التشخيص (UTC)"), diag.created_at.strftime("%Y-%m-%d %H:%M")],
        [T("Device", "الجهاز"), f"{model.manufacturer.name if model else ''} {diag.model_name}".strip()],
        [T("Version", "الإصدار"), (model.version if model else "") or "-"],
        [T("Status", "الحالة"), {"confirmed": T("CONFIRMED", "مؤكد"), "likely": T("LIKELY", "مرجح"), "uncertain": T("UNCERTAIN", "غير مؤكد")}.get(diag.status, diag.status)],
        [T("Confidence estimate", "تقدير الثقة"), f"{round(diag.confidence * 100)}% ({T('estimate, not a calibrated probability', 'تقدير وليس احتمالاً معايراً')})"],
        [T("Safety level", "مستوى السلامة"), diag.safety_level.upper()],
    ]
    table_data = [[Paragraph(_t(a, lang, use_ar), S["label"]), Paragraph(_t(b, lang, use_ar), S["body"])] for a, b in meta_rows]
    meta = Table(table_data, colWidths=[52 * mm, 120 * mm])
    meta.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.3, colors.HexColor("#d5dee8")),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f1f6fa")),
    ]))
    story.append(meta)
    story.append(Spacer(1, 8))

    notice = result.get("safety", {}).get("notices", [])
    if notice:
        notice_text = notice[0].get("ar" if ar else "en", "")
        banner_color = {"normal": "#e8f5f3", "caution": "#fff4db", "danger": "#fde8e8"}.get(diag.safety_level, "#e8f5f3")
        banner = Table([[Paragraph(_t(notice_text, lang, use_ar), S["banner"])]], colWidths=[172 * mm])
        banner.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(banner_color)),
            ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#c9a227" if diag.safety_level != "normal" else "#86c9a6")),
            ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ]))
        story.append(banner)
        story.append(Spacer(1, 8))

    def section(title_en: str, title_ar: str):
        story.append(Paragraph(_t(T(title_en, title_ar), lang, use_ar), S["h2"]))

    def para(en: str, ar_text: str, style="body"):
        story.append(Paragraph(_t(T(en, ar_text), lang, use_ar), S[style]))

    section("Problem description", "وصف المشكلة")
    para(diag.problem_description, diag.problem_description)
    if diag.symptoms:
        para("Symptoms: " + ", ".join(diag.symptoms), "الأعراض: " + "، ".join(diag.symptoms), "small")
    story.append(Spacer(1, 4))

    section("AI findings summary", "ملخص نتائج الذكاء الاصطناعي")
    para(result.get("summary", ""), result.get("summary", ""))

    causes = result.get("possible_causes", [])
    if causes:
        section("Possible causes", "الأسباب المحتملة")
        for i, c in enumerate(causes, 1):
            para(f"{i}. {c.get('title', '')} ({str(c.get('likelihood', '')).upper()})", f"{i}. {c.get('title', '')} ({str(c.get('likelihood', '')).upper()})")
            para(c.get("explanation", ""), c.get("explanation", ""), "small")
            evidence = " | ".join(c.get("evidence", []))
            if evidence:
                para("Evidence: " + evidence, "الدليل: " + evidence, "small")

    observations = result.get("observations", [])
    if observations:
        section("Supporting observations", "الملاحظات الداعمة")
        for o in observations:
            para(f"[{str(o.get('source', '')).upper()}] {o.get('detail', '')}", f"[{str(o.get('source', '')).upper()}] {o.get('detail', '')}", "small")

    comps = result.get("affected_components", [])
    if comps:
        section("Affected components", "المكونات المتأثرة")
        for c in comps:
            name = c.get("name_ar") if ar and c.get("name_ar") else c.get("name_en", c.get("name", ""))
            para(f"{name} - {round(float(c.get('confidence', 0)) * 100)}%: {c.get('relevance', '')}", f"{name} - {round(float(c.get('confidence', 0)) * 100)}%: {c.get('relevance', '')}")

    actions = result.get("recommended_actions", [])
    if actions:
        section("Recommended next steps", "الخطوات التالية الموصى بها")
        for i, a in enumerate(actions, 1):
            note = f" [{a.get('safety_note')}]" if a.get("safety_note") else ""
            para(f"{i}. ({str(a.get('priority', '')).upper()}) {a.get('action', '')}{note}", f"{i}. ({str(a.get('priority', '')).upper()}) {a.get('action', '')}{note}", "small")

    followups = result.get("follow_up_questions", [])
    if followups:
        section("Questions that can reduce uncertainty", "أسئلة تقلل عدم اليقين")
        for q in followups:
            para("- " + q, "- " + q, "small")

    shots = diag.report.screenshots if diag.report else []
    shot_items = []
    for rel in shots:
        path: Path = settings.storage_dir / rel
        if path.exists():
            try:
                from PIL import Image as PILImage
                with PILImage.open(path) as im:
                    w, h = im.size
                width = 82 * mm
                height = width * h / max(w, 1)
                if height > 62 * mm:
                    height = 62 * mm
                    width = height * w / max(h, 1)
                shot_items.append(Image(str(path), width=width, height=height))
            except Exception:
                continue
    if shot_items:
        section("3D visualization captures", "لقطات التصور ثلاثي الأبعاد")
        rows = [shot_items[i:i + 2] for i in range(0, len(shot_items), 2)]
        for row in rows:
            if len(row) == 1:
                row.append("")
            t = Table([row], colWidths=[86 * mm, 86 * mm])
            t.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
            story.append(t)
            story.append(Spacer(1, 4))

    refs = result.get("references", [])
    if refs:
        section("Technical references", "المراجع الفنية")
        for r in refs:
            title = escape(str(r.get("title", "")))
            publisher = escape(str(r.get("publisher", "")))
            url = escape(str(r.get("url", "")))
            story.append(Paragraph(f'{title} - {publisher}. <link href="{url}" color="#1f7a5c">{url}</link>', S["small"]))

    story.append(Spacer(1, 10))
    story.append(Paragraph(_t(
        T(
            "Limitations: This report is an educational AI-assisted assessment. SMART FIX 3D did not physically test the device. "
            "Confidence values are estimates. The 3D model is a representative educational model, not manufacturer CAD. "
            "Only a qualified technician can confirm a diagnosis with reliable tests.",
            "الحدود: هذا التقرير تقييم تعليمي بمساعدة الذكاء الاصطناعي. لم تختبر SMART FIX 3D الجهاز فعلياً. "
            "قيم الثقة تقديرية. النموذج ثلاثي الأبعاد تمثيلي تعليمي وليس رسومات هندسية من الشركة المصنعة. "
            "الفني المؤهل وحده يستطيع تأكيد التشخيص باختبارات موثوقة.",
        ), lang, use_ar,
    ), S["small"]))

    def footer(canvas, doc_):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(colors.HexColor("#6b7280"))
        canvas.drawString(18 * mm, 9 * mm, f"SMART FIX 3D  |  Report SF3D-{diag.id:06d}  |  {utcnow().strftime('%Y-%m-%d')}")
        canvas.drawRightString(A4[0] - 18 * mm, 9 * mm, str(doc_.page))
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()
