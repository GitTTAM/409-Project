"""Build the report and contribution PDFs from the editable Markdown sources.

Only this development tool needs ReportLab and pypdf. The application does not.
"""

from html import escape
from pathlib import Path
import re

from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, PageBreak


ROOT = Path(__file__).resolve().parents[1]
DOCUMENTS = (("CFG_Report", 3), ("Team_Contributions", 1))


def page_footer(canvas, document):
    canvas.setFont("Helvetica", 9)
    canvas.setFillColor(colors.HexColor("#526174"))
    canvas.drawString(
        0.7 * inch, 0.4 * inch, "409 CFG | Matt Lawrence, Steven Yang, Devin Finn"
    )
    canvas.drawRightString(7.8 * inch, 0.4 * inch, str(document.page))


def build(name, expected_pages):
    source = ROOT / "docs" / (name + ".md")
    output = source.with_suffix(".pdf")
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            "Body",
            fontName="Helvetica",
            fontSize=10.5,
            leading=14.5,
            textColor=colors.HexColor("#24354b"),
            spaceAfter=8,
        )
    )
    styles["Title"].fontSize = 21
    styles["Title"].leading = 26
    styles["Title"].spaceAfter = 12
    styles["Heading2"].fontSize = 13
    styles["Heading2"].leading = 17
    styles["Heading2"].spaceBefore = 9
    story = []
    # These documents use paragraphs, headings, and explicit page breaks only.
    for block in re.split(r"\n\s*\n", source.read_text(encoding="utf-8").strip()):
        if block.strip() == "<!-- page -->":
            story.append(PageBreak())
            continue
        style = "Body"
        if block.startswith("# "):
            block, style = block[2:], "Title"
        elif block.startswith("## "):
            block, style = block[3:], "Heading2"
        story.append(Paragraph(escape(" ".join(block.splitlines())), styles[style]))
    document = SimpleDocTemplate(
        str(output),
        pagesize=(8.5 * inch, 11 * inch),
        rightMargin=0.7 * inch,
        leftMargin=0.7 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.65 * inch,
        title=(
            "CFG to Chomsky Normal Form"
            if name == "CFG_Report"
            else "Team contribution statement"
        ),
        author="Matt Lawrence, Steven Yang, Devin Finn",
    )
    document.build(story, onFirstPage=page_footer, onLaterPages=page_footer)
    pages = len(PdfReader(output).pages)
    if pages != expected_pages:
        raise RuntimeError(
            "{} has {} pages; expected {}".format(output.name, pages, expected_pages)
        )
    print("Built {} ({} pages)".format(output.relative_to(ROOT), pages))


def main():
    for name, pages in DOCUMENTS:
        build(name, pages)


if __name__ == "__main__":
    main()
