"""Extract plain text from uploaded resume files (PDF, DOCX, TXT)."""

from io import BytesIO

from docx import Document
from pypdf import PdfReader

SUPPORTED_TYPES = ["pdf", "docx", "txt"]


def extract_text_from_upload(uploaded_file) -> str:
    """Return the text content of a Streamlit UploadedFile."""
    name = uploaded_file.name.lower()
    data = uploaded_file.getvalue()

    if name.endswith(".pdf"):
        return _extract_pdf(data)
    if name.endswith(".docx"):
        return _extract_docx(data)
    if name.endswith(".txt"):
        return data.decode("utf-8", errors="ignore").strip()

    raise ValueError(f"Unsupported file type. Please upload one of: {', '.join(SUPPORTED_TYPES)}")


def _extract_pdf(data: bytes) -> str:
    try:
        reader = PdfReader(BytesIO(data))
        if reader.is_encrypted:
            reader.decrypt("")  # many "protected" PDFs open with an empty password
        pages = [page.extract_text() or "" for page in reader.pages]
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"Could not read the PDF: {exc}") from exc

    text = "\n".join(pages).strip()
    if not text:
        raise ValueError(
            "No text found in this PDF. It may be a scanned image. "
            "Try a text-based PDF, a DOCX file, or paste the text instead."
        )
    return text


def _extract_docx(data: bytes) -> str:
    try:
        doc = Document(BytesIO(data))
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"Could not read the DOCX file: {exc}") from exc

    parts = [p.text for p in doc.paragraphs if p.text.strip()]
    # Resumes often use tables for layout - include their text too.
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts).strip()
