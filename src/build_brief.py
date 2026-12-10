from __future__ import annotations

import json
import sys
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


ROOT = Path(__file__).resolve().parents[1]
SUMMARY = json.loads((ROOT / "outputs" / "summary.json").read_text())
OUTPUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "outputs" / "pricing-margin-intelligence-executive-brief.pdf"

INK = HexColor("#07130d")
PAPER = HexColor("#f2efe6")
GREEN = HexColor("#c6ff32")
MUTED = HexColor("#617066")
LINE = HexColor("#c9cec8")


def money(value: float) -> str:
    if abs(value) >= 1_000_000:
        return f"${value / 1_000_000:.1f}M"
    if abs(value) >= 1_000:
        return f"${value / 1_000:.0f}K"
    return f"${value:,.0f}"


styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="Kicker", fontName="Helvetica-Bold", fontSize=8, leading=10, textColor=MUTED, spaceAfter=7, uppercase=True, letterSpacing=1.2))
styles.add(ParagraphStyle(name="Hero", fontName="Helvetica-Bold", fontSize=36, leading=34, textColor=INK, spaceAfter=16))
styles.add(ParagraphStyle(name="Lead", fontName="Helvetica", fontSize=13, leading=18, textColor=INK, spaceAfter=18))
styles.add(ParagraphStyle(name="Section", fontName="Helvetica-Bold", fontSize=17, leading=20, textColor=INK, spaceBefore=9, spaceAfter=8))
styles.add(ParagraphStyle(name="BodySmall", fontName="Helvetica", fontSize=9.5, leading=14, textColor=INK, spaceAfter=7))
styles.add(ParagraphStyle(name="Metric", fontName="Helvetica-Bold", fontSize=20, leading=23, textColor=INK, alignment=TA_LEFT))
styles.add(ParagraphStyle(name="MetricLabel", fontName="Helvetica", fontSize=7.8, leading=10, textColor=MUTED, alignment=TA_LEFT))
styles.add(ParagraphStyle(name="Footer", fontName="Helvetica", fontSize=7.5, leading=9, textColor=MUTED))


def footer(canvas, document):
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.line(18 * mm, 14 * mm, 192 * mm, 14 * mm)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 7.5)
    canvas.drawString(18 * mm, 9.5 * mm, "DONOVAN KORE - PRICING & MARGIN INTELLIGENCE - SYNTHETIC CASE STUDY")
    canvas.drawRightString(192 * mm, 9.5 * mm, str(document.page))
    canvas.restoreState()


h = SUMMARY["headline"]
pvm = SUMMARY["price_volume_mix"]
doc = SimpleDocTemplate(
    str(OUTPUT),
    pagesize=A4,
    rightMargin=18 * mm,
    leftMargin=18 * mm,
    topMargin=18 * mm,
    bottomMargin=20 * mm,
    title="Pricing & Margin Intelligence - Executive Brief",
    author="Donovan Kore",
)

story = [
    Paragraph("COMMERCIAL ANALYTICS / EXECUTIVE BRIEF / 2026", styles["Kicker"]),
    Paragraph("Pricing &amp;<br/>Margin Intelligence", styles["Hero"]),
    Paragraph(
        "Where is commercial discounting eroding contribution margin, and which accounts or product families should Finance and Revenue Operations review first?",
        styles["Lead"],
    ),
]

metric_data = [
    [
        Paragraph(f"{SUMMARY['metadata']['generated_order_lines']:,}", styles["Metric"]),
        Paragraph(money(h["revenue"]), styles["Metric"]),
        Paragraph(f"{h['contribution_margin']:.1%}", styles["Metric"]),
        Paragraph(money(h["recoverable_opportunity"]), styles["Metric"]),
    ],
    [
        Paragraph("VALIDATED ORDER LINES", styles["MetricLabel"]),
        Paragraph("SYNTHETIC REVENUE", styles["MetricLabel"]),
        Paragraph("CONTRIBUTION MARGIN", styles["MetricLabel"]),
        Paragraph("MODELED RECOVERY", styles["MetricLabel"]),
    ],
]
metrics = Table(metric_data, colWidths=[43.5 * mm] * 4, rowHeights=[11 * mm, 11 * mm])
metrics.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, -1), GREEN),
    ("BOX", (0, 0), (-1, -1), 0.6, INK),
    ("INNERGRID", (0, 0), (-1, -1), 0.4, INK),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ("LEFTPADDING", (0, 0), (-1, -1), 7),
]))
story += [metrics, Spacer(1, 10 * mm)]

sections = [
    ("Decision use", "Prioritize account and category reviews where realized discount exceeds an explicit segment guardrail. The system does not automate price changes."),
    ("Evidence base", "A deterministic generator produces 48,000 synthetic order lines from January 2024 through December 2025 across 240 accounts, 32 SKUs, four product categories, four regions and three channels."),
    ("Method", "Contribution equals realized revenue less product cost and freight. Guardrails are 14% for Enterprise, 10% for Mid-market and 7% for SMB. The recovery case retains only 55% of discount above the guardrail."),
    ("Primary finding", f"{h['revenue_below_guardrail_share']:.1%} of revenue sits on lines above the stated discount guardrail. The conservative scenario identifies {money(h['recoverable_opportunity'])} for structured review, not guaranteed savings."),
]
for title, body in sections:
    story += [Paragraph(title, styles["Section"]), Paragraph(body, styles["BodySmall"])]

story += [PageBreak(), Paragraph("RESULTS / VALIDATION / BOUNDARIES", styles["Kicker"]), Paragraph("Read the opportunity with its constraints attached.", styles["Hero"])]

dashboard = Image(str(ROOT / "assets" / "pricing-dashboard.png"), width=166 * mm, height=108.9 * mm)
story += [dashboard, Spacer(1, 4 * mm)]

bridge_data = [
    [Paragraph("PRICE EFFECT", styles["MetricLabel"]), Paragraph("VOLUME EFFECT", styles["MetricLabel"]), Paragraph("MIX EFFECT", styles["MetricLabel"])],
    [Paragraph(("+" if pvm["price_effect"] >= 0 else "") + money(pvm["price_effect"]), styles["Metric"]), Paragraph(("+" if pvm["volume_effect"] >= 0 else "") + money(pvm["volume_effect"]), styles["Metric"]), Paragraph(("+" if pvm["mix_effect"] >= 0 else "") + money(pvm["mix_effect"]), styles["Metric"])],
]
bridge = Table(bridge_data, colWidths=[58 * mm] * 3, rowHeights=[8 * mm, 13 * mm])
bridge.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, -1), PAPER),
    ("BOX", (0, 0), (-1, -1), 0.6, LINE),
    ("INNERGRID", (0, 0), (-1, -1), 0.4, LINE),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ("LEFTPADDING", (0, 0), (-1, -1), 7),
]))
story += [bridge, Spacer(1, 3 * mm)]
story += [
    Paragraph("Validation", styles["Section"]),
    Paragraph("Six automated tests verify row count and identifiers, date and discount bounds, contribution reconciliation, guardrail logic, grouped revenue reconciliation and price-volume-mix reconciliation.", styles["BodySmall"]),
    Paragraph("Recommended action", styles["Section"]),
    Paragraph("Begin with the Partner channel and Automation category, then review the ranked account queue with Sales before any policy change. Measure win rate, retention and realized margin during a controlled pilot.", styles["BodySmall"]),
    Paragraph("Boundary", styles["Section"]),
    Paragraph("All data and organizations are synthetic. The scenario excludes elasticity, churn, competitive response, rebates, returns, taxes, working capital and implementation cost. It is a review-prioritization device, not a forecast or realized-savings claim.", styles["BodySmall"]),
]

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print(OUTPUT)
