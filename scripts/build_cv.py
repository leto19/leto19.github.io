"""Build the downloadable CV from index.html.

Run: python3 scripts/build_cv.py
Dependencies: reportlab, lxml (pip install reportlab lxml).
The website supplies the content and links. Abstracts and web controls are omitted.
"""

import re
from html import escape
from pathlib import Path

from lxml import html
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer,
)


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "George_Close_CV.pdf"
BLUE = colors.HexColor("#174e72")
BODY = ParagraphStyle("Body", fontName="Helvetica", fontSize=10, leading=14,
                      textColor=colors.HexColor("#202b33"), spaceAfter=9)
TITLE = ParagraphStyle("Title", parent=BODY, fontName="Helvetica-Bold",
                       fontSize=20, leading=25, spaceAfter=10)
HEADING = ParagraphStyle("Heading", parent=BODY, fontName="Helvetica-Bold",
                         fontSize=13, leading=17, textColor=BLUE,
                         spaceBefore=15, spaceAfter=9, keepWithNext=True)
PUB_TITLE = ParagraphStyle("Publication", parent=BODY, fontName="Helvetica-Bold",
                           fontSize=10.5, leading=14, spaceAfter=4)
SMALL = ParagraphStyle("Small", parent=BODY, fontSize=9, leading=12, spaceAfter=5)


def clean(text):
    return re.sub(r"\s+", " ", text).translate(str.maketrans({
        "—": "-", "–": "-", "‑": "-", "🏆": "",
    }))


def content(node):
    """Keep text, emphasis, line breaks and working PDF links."""
    if node.get("class") == "links":
        return " | ".join(content_link(a) for a in node.findall("a"))
    result = escape(clean(node.text or ""))
    for child in node:
        if child.tag in {"button", "script"} or child.get("class") == "abstract":
            pass
        elif child.tag == "br":
            result += "<br/>"
        else:
            inner = content(child)
            if child.tag == "a":
                url = child.get("href", "")
                if not url.startswith(("https://", "http://", "mailto:")):
                    url = "https://leto19.github.io/" + url
                inner = f'<link href="{escape(url, quote=True)}" color="#174e72">{inner}</link>'
            elif child.tag in {"strong", "b", "i", "u"}:
                tag = "b" if child.tag == "strong" else child.tag
                inner = f"<{tag}>{inner}</{tag}>"
            if child.get("class") == "time-desc":
                result += "<br/>"
            result += inner
        result += escape(clean(child.tail or ""))
    return result.strip()


def content_link(node):
    return (f'<link href="{escape(node.get("href"), quote=True)}" color="#174e72">'
            f'{content(node)}</link>')


def build():
    page = html.parse(str(ROOT / "index.html"))
    story = [Paragraph("Dr. George Close", TITLE),
             Paragraph("ML Researcher in Speech &amp; Audio", PUB_TITLE),
             Paragraph('<link href="mailto:georgeclose14@gmail.com" color="#174e72">'
                       'georgeclose14@gmail.com</link> | '
                       '<link href="mailto:george@zyphra.com" color="#174e72">'
                       'george@zyphra.com</link> | '
                       '<link href="https://leto19.github.io/" color="#174e72">'
                       'leto19.github.io</link>', SMALL), Spacer(1, 10)]
    for section in page.xpath("//main//section"):
        classes = section.get("class", "").split()
        if "stats" in classes:
            continue
        heading = section.find("h2")
        if heading is not None:
            if heading.text == "Experience & Qualifications":
                story.append(PageBreak())
            story.append(Paragraph(content(heading), HEADING))
        if "intro" in classes:
            story.extend(Paragraph(content(p), BODY) for p in section.findall("p"))
        elif section.find("ol") is not None:
            for item in section.findall("ol/li"):
                date, details = item.findall("span")
                story.append(KeepTogether([
                    Paragraph(content(date), SMALL),
                    Paragraph(content(details), BODY),
                ]))
        elif section.xpath("ul[@class='pubs']"):
            for p in section.findall("p"):
                story.append(Paragraph(content(p), BODY))
            for pub in section.findall("ul/li"):
                block = [Paragraph(content(pub.find("h3")), PUB_TITLE)]
                block.extend(Paragraph(content(p), SMALL) for p in pub.findall("p"))
                block.append(Spacer(1, 9))
                story.append(KeepTogether(block))
        else:
            for item in section.findall("ul/li"):
                story.append(Paragraph("&#8226; " + content(item), SMALL))

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#63717b"))
        canvas.drawString(45, 28, "George Close | Curriculum Vitae")
        canvas.drawRightString(letter[0] - 45, 28, str(doc.page))
        canvas.restoreState()

    document = SimpleDocTemplate(
        str(OUTPUT), pagesize=letter, rightMargin=45, leftMargin=45,
        topMargin=40, bottomMargin=46, title="Dr. George Close - ML Researcher in Speech & Audio",
        author="George Close",
    )
    document.build(story, onFirstPage=footer, onLaterPages=footer)
    print(f"Built {OUTPUT}")


if __name__ == "__main__":
    build()
