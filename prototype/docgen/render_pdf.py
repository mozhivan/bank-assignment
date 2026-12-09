"""PDF for RD-01 to RD-05 (FR-071), with reportlab Platypus. `invariant=1` fixes the creation
date and file ID, so the same content gives the same bytes (R-3). The notice is in a banner at
the top and in the header of every page (FR-072); a key/value table on page 1 is the metadata
header block."""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

from reportlab import rl_config
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from docgen.model import NOTICE, Document

rl_config.invariant = 1

INK = colors.HexColor("#1f2933")
ACCENT = colors.HexColor("#8a1c1c")
RULE = colors.HexColor("#c8ccd0")

_styles = getSampleStyleSheet()
BODY = ParagraphStyle("Body", parent=_styles["BodyText"], fontName="Helvetica", fontSize=10, leading=14, textColor=INK)
CELL = ParagraphStyle("Cell", parent=BODY, fontSize=9, leading=12)
TITLE = ParagraphStyle("DocTitle", parent=_styles["Title"], fontName="Helvetica-Bold", fontSize=18, textColor=INK)
HEADING = ParagraphStyle("Heading", parent=_styles["Heading2"], fontName="Helvetica-Bold", fontSize=12,
                         textColor=INK, spaceBefore=10, spaceAfter=4)
BANNER = ParagraphStyle("Banner", parent=BODY, fontName="Helvetica-Bold", textColor=colors.white,
                        alignment=TA_CENTER)


def _p(text: str, style: ParagraphStyle = BODY) -> Paragraph:
    return Paragraph(escape(text), style)


def _grid(rows: list[list[str]], widths: list[float], header: bool) -> Table:
    table = Table([[_p(c, CELL) for c in row] for row in rows], colWidths=widths, hAlign="LEFT")
    style = [("GRID", (0, 0), (-1, -1), 0.5, RULE), ("VALIGN", (0, 0), (-1, -1), "TOP")]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef0f2")))
    table.setStyle(TableStyle(style))
    return table


def render(doc: Document, path: Path) -> None:
    width = A4[0] - 40 * mm

    def on_page(canvas, template) -> None:
        canvas.saveState()
        canvas.setFont("Helvetica-Bold", 8)
        canvas.setFillColor(ACCENT)
        canvas.drawCentredString(A4[0] / 2, A4[1] - 12 * mm, NOTICE)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(INK)
        canvas.drawString(20 * mm, 12 * mm, f"{doc.doc_id} · {doc.title} · Version {doc.version}")
        canvas.drawRightString(A4[0] - 20 * mm, 12 * mm, f"Page {template.page}")
        canvas.restoreState()

    banner = Table([[_p(NOTICE, BANNER)]], colWidths=[width])
    banner.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), ACCENT), ("TOPPADDING", (0, 0), (-1, -1), 6),
                                ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    story = [banner, Spacer(1, 6 * mm), _p(doc.title, TITLE),
             _grid([list(pair) for pair in doc.metadata()], [45 * mm, width - 45 * mm], header=False)]
    for section in doc.sections:
        story.append(_p(section.heading, HEADING))
        story += [_p(text) for text in section.paragraphs]
        if section.table:
            columns = len(section.table.columns)
            story.append(_grid([list(section.table.columns), *map(list, section.table.rows)],
                               [width / columns] * columns, header=True))
        if section.bullets:
            story.append(ListFlowable([ListItem(_p(b), leftIndent=12) for b in section.bullets],
                                      bulletType="bullet", start="•", leftIndent=12))

    SimpleDocTemplate(
        str(path), pagesize=A4, invariant=1,
        leftMargin=20 * mm, rightMargin=20 * mm, topMargin=20 * mm, bottomMargin=20 * mm,
        title=doc.title, author=f"{doc.owner_dept} (synthetic)", subject=NOTICE,
        keywords=[doc.doc_id, doc.type, f"version {doc.version}", doc.status, doc.access_level],
        creator="docgen", producer="docgen",
    ).build(story, onFirstPage=on_page, onLaterPages=on_page)
