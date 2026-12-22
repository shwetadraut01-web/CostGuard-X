import io
from datetime import datetime
from typing import Any, Dict, List
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

# Cross-platform Japanese CID font built into ReportLab
try:
    pdfmetrics.registerFont(UnicodeCIDFont("HeiseiKakuGo-W5"))
    JP_FONT = "HeiseiKakuGo-W5"
except Exception:
    JP_FONT = "Helvetica"


def get_japanese_fiscal_year(dt: datetime) -> str:
    """Japanese Fiscal Year runs April 1 to March 31. Dec 2026 = FY2026 Q3."""
    month = dt.month
    fy = dt.year if month >= 4 else dt.year - 1
    if 4 <= month <= 6:
        q = "Q1"
    elif 7 <= month <= 9:
        q = "Q2"
    elif 10 <= month <= 12:
        q = "Q3"
    else:
        q = "Q4"
    return f"FY{fy} {q}"


def generate_bilingual_monthly_pdf(pipeline_data: Dict[str, Any], jpy_rate: float = 155.0) -> bytes:
    """Generate a Japanese + English Monthly FinOps PDF report with Hanko approval box."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=40, rightMargin=40, topMargin=40, bottomMargin=40)

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("JPTitle", parent=styles["Heading1"], fontName=JP_FONT, fontSize=18, leading=24, textColor=colors.HexColor("#0A66C2"))
    h2_style = ParagraphStyle("JPH2", parent=styles["Heading2"], fontName=JP_FONT, fontSize=13, leading=18, textColor=colors.HexColor("#111827"))
    body_style = ParagraphStyle("JPBody", parent=styles["Normal"], fontName=JP_FONT, fontSize=10, leading=15, textColor=colors.HexColor("#1F2937"))

    now = datetime.now()
    jp_date = f"{now.year}年{now.month:02d}月{now.day:02d}日"
    fy_label = get_japanese_fiscal_year(now)

    kpis = pipeline_data.get("summary_kpis", {})
    total_usd = float(kpis.get("total_spend", 0.0))
    avoidable_usd = float(kpis.get("total_avoidable_monthly_spend", 0.0))
    total_jpy = int(round(total_usd * jpy_rate))
    avoidable_jpy = int(round(avoidable_usd * jpy_rate))

    elements: List[Any] = []

    # 1. Cover Header & Hanko Approval Box
    elements.append(Paragraph("CostGuard-X 月次クラウドコスト最適化レポート (Monthly FinOps Report)", title_style))
    elements.append(Spacer(1, 6))
    elements.append(Paragraph(f"作成日 / Date: {jp_date}  |  会計年度 / Fiscal Period: {fy_label}  |  IAM Read-Only 安全監査済み", body_style))
    elements.append(Spacer(1, 14))

    # Approval Box with Hanko Stamp Spaces
    hanko_data = [
        ["承認 (Approval / 部長)", "確認 (Reviewed / 課長)", "作成 (Prepared / 担当)"],
        ["\n\n( 印 / Hanko )\n", "\n\n( 印 / Hanko )\n", "\n\n( 印 / Hanko )\n"],
    ]
    hanko_table = Table(hanko_data, colWidths=[170, 170, 170])
    hanko_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), JP_FONT),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
        ("GRID", (0, 0), (-1, -1), 0.75, colors.HexColor("#94A3B8")),
    ]))
    elements.append(hanko_table)
    elements.append(Spacer(1, 16))

    # 2. Keigo Executive Summary
    elements.append(Paragraph("1. エグゼクティブサマリー (Executive Summary in Keigo)", h2_style))
    elements.append(Spacer(1, 6))
    keigo_summary = (
        f"平素より大変お世話になっております。{fy_label}におけるAWSクラウド利用状況の月次監査結果をご報告申し上げます。<br/><br/>"
        f"当期の総クラウド支出は <b>¥{total_jpy:,}</b>（${total_usd:,.2f}）でございます。"
        f"統計的異常検知（MADロバストZスコア）およびルールベース無駄分析の結果、"
        f"月間 <b>¥{avoidable_jpy:,}</b>（${avoidable_usd:,.2f}/月）の削減可能コストが特定されました。<br/><br/>"
        f"本レポートはIAM読み取り専用権限（ReadOnlyAccess）にて安全に算出されており、本番環境への影響はございません。"
        f"詳細をご確認の上、最適化施策のご検討につきまして何卒よろしくお願い申し上げます。ご確認をお願いいたします。"
    )
    elements.append(Paragraph(keigo_summary, body_style))
    elements.append(Spacer(1, 14))

    # 3. Service-Wise Cost Breakdown in JPY & USD
    elements.append(Paragraph("2. AWSサービス別コスト内訳 (Service-Wise Spend in JPY)", h2_style))
    elements.append(Spacer(1, 6))

    svc_rows = [["AWS Service", "Cost (JPY)", "Cost (USD)", "Share (%)"]]
    for s in pipeline_data.get("cost_by_service", []):
        c_usd = float(s.get("cost", 0.0))
        c_jpy = int(round(c_usd * jpy_rate))
        svc_rows.append([str(s.get("service", "")), f"¥{c_jpy:,}", f"${c_usd:,.2f}", f"{float(s.get('percentage', 0.0)):.1f}%"])

    if len(svc_rows) == 1:
        svc_rows.append(["No Service Data", "¥0", "$0.00", "0.0%"])

    svc_table = Table(svc_rows, colWidths=[160, 130, 120, 100])
    svc_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), JP_FONT),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0A66C2")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
    ]))
    elements.append(svc_table)
    elements.append(Spacer(1, 14))

    # 4. Top Waste Findings
    elements.append(Paragraph("3. 主なコスト削減対象リソース (Top Waste Recommendations)", h2_style))
    elements.append(Spacer(1, 6))

    w_rows = [["Resource ID", "Category", "Est. Monthly Saving (JPY)", "Confidence"]]
    for w in [x for x in pipeline_data.get("waste_cases", []) if x.get("is_waste")][:8]:
        sav_usd = float(w.get("counterfactual", {}).get("potential_avoidable_monthly", 0.0))
        sav_jpy = int(round(sav_usd * jpy_rate))
        conf = w.get("confidence", {}).get("score", 0)
        w_rows.append([str(w.get("resource_id")), str(w.get("category")), f"¥{sav_jpy:,} (${sav_usd:.2f})", f"{conf}%"])

    if len(w_rows) == 1:
        w_rows.append(["None", "Optimal", "¥0", "100%"])

    w_table = Table(w_rows, colWidths=[150, 140, 140, 80])
    w_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), JP_FONT),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#059669")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
    ]))
    elements.append(w_table)

    doc.build(elements)
    return buf.getvalue()
