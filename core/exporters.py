"""Convert agent output (simple Markdown / plain text) into downloadable DOCX files."""

import re
from io import BytesIO

from docx import Document
from docx.shared import Pt

_BOLD_PATTERN = re.compile(r"(\*\*[^*]+\*\*)")


def _add_inline(paragraph, text: str) -> None:
    """Add text to a paragraph, rendering **bold** segments."""
    for part in _BOLD_PATTERN.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            paragraph.add_run(part[2:-2]).bold = True
        else:
            paragraph.add_run(part)


def markdown_to_docx_bytes(markdown_text: str) -> bytes:
    """Render a small Markdown subset (headings, bullets, bold, paragraphs) to DOCX."""
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    for raw_line in markdown_text.splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()

        if not stripped:
            continue
        if stripped in ("---", "***"):
            continue

        heading = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if heading:
            level = len(heading.group(1))
            doc.add_heading(heading.group(2).replace("**", ""), level=min(level, 3))
            continue

        bullet = re.match(r"^[-*•]\s+(.*)$", stripped)
        if bullet:
            _add_inline(doc.add_paragraph(style="List Bullet"), bullet.group(1))
            continue

        _add_inline(doc.add_paragraph(), stripped)

    buffer = BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def text_to_docx_bytes(plain_text: str) -> bytes:
    """Render plain text (e.g. a cover letter) to DOCX, one paragraph per block."""
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    for block in re.split(r"\n\s*\n", plain_text.strip()):
        doc.add_paragraph(block.strip())

    buffer = BytesIO()
    doc.save(buffer)
    return buffer.getvalue()
