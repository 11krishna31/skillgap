"""Resume and text extraction utilities."""
from io import BytesIO
import re

MAX_BYTES = 10 * 1024 * 1024      # 10 MB
MAX_CHARS = 200_000
SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}


class ExtractionError(ValueError):
    """User-facing message for a file that could not be read."""


def _clean(text):
    text = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t\u00a0]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()[:MAX_CHARS]


def extract_text(filename: str, data: bytes) -> str:
    name = (filename or "").lower()
    if not data:
        raise ExtractionError("The file is empty.")
    if len(data) > MAX_BYTES:
        raise ExtractionError("The file is larger than 10 MB. Please upload a smaller file.")
    try:
        if name.endswith(".pdf"):
            import fitz
            doc = fitz.open(stream=data, filetype="pdf")
            if doc.needs_pass:
                raise ExtractionError("This PDF is password-protected. Remove the password and upload it again.")
            text = "\n".join(page.get_text("text") for page in doc)
            if not text.strip():
                raise ExtractionError("No text could be read from this PDF. It is probably a scanned image; export it as a text PDF or DOCX.")
            return _clean(text)
        if name.endswith(".docx"):
            from docx import Document
            doc = Document(BytesIO(data))
            chunks = [p.text for p in doc.paragraphs if p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    chunks.append(" | ".join(dict.fromkeys(c.text.strip() for c in row.cells if c.text.strip())))
            return _clean("\n".join(chunks))
        if name.endswith(".txt"):
            for enc in ("utf-8-sig", "utf-16", "cp1252"):
                try:
                    return _clean(data.decode(enc))
                except UnicodeDecodeError:
                    continue
            return _clean(data.decode("utf-8", errors="replace"))
    except ExtractionError:
        raise
    except Exception as exc:
        raise ExtractionError("This file could not be read. It may be damaged or not really a "
                              f"{name.rsplit('.', 1)[-1].upper()} file.") from exc
    raise ExtractionError("Unsupported file type. Upload a PDF, DOCX or TXT file.")
