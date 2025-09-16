from pathlib import Path
import html
import re
from typing import Optional

from PyPDF2 import PdfReader

def extract_text(path: Path) -> str:
    """
    Read text from .txt or .pdf.
    - TXT: UTF-8 with 'ignore' on errors.
    - PDF: PyPDF2 text extraction per page.
    Returns a single string (can be empty if PDF has no extractable text).
    """
    p = Path(path)
    suffix = p.suffix.lower()
    if suffix == ".pdf":
        out = []
        with open(p, "rb") as f:
            reader = PdfReader(f)
            for page in reader.pages:
                try:
                    text = page.extract_text() or ""
                    out.append(text)
                except Exception:
                    # Some PDFs may have parsing issues; ignore page on error
                    out.append("")
        raw = "\n".join(out)
        return _normalize_whitespace(raw)
    else:
        # default: treat as plain text
        raw = p.read_text(encoding="utf-8", errors="ignore")
        return _normalize_whitespace(raw)

def _normalize_whitespace(s: str) -> str:
    """
    Normalize newlines and multiple spaces for consistency.
    Keeps paragraph breaks but collapses extreme spacing.
    """
    # Convert Windows newlines to \n
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    # Collapse 3+ newlines to 2 (keep paragraph separation)
    s = re.sub(r"\n{3,}", "\n\n", s)
    # Collapse very long spaces inside lines
    s = re.sub(r"[ \t]{2,}", " ", s)
    return s.strip()
