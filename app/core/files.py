"""Check uploaded files before anything reads them, and pull text out of PDFs locally."""

from __future__ import annotations

import base64
import binascii
import io

from pypdf import PdfReader

MAX_FILE_BYTES = 3 * 1024 * 1024
MAX_PDF_PAGES = 10
_MAGIC = {
    "application/pdf": (b"%PDF-",),
    "image/png": (b"\x89PNG\r\n\x1a\n",),
    "image/jpeg": (b"\xff\xd8\xff",),
    "image/webp": (b"RIFF",),
}


class FileRejectedError(ValueError):
    """The upload can't be accepted; the message is safe to show to the user."""


def decode(data: str, mime: str) -> bytes:
    """Decode strict base64 and confirm the bytes really are the claimed file type."""
    if mime not in _MAGIC:
        raise FileRejectedError("Please upload a PDF, PNG, JPG or WEBP file.")
    try:
        blob = base64.b64decode(data, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise FileRejectedError("The file could not be read. Please try again.") from exc
    if len(blob) > MAX_FILE_BYTES:
        raise FileRejectedError("Files can be up to 3 MB. Try a smaller photo or a PDF.")
    if not blob.startswith(_MAGIC[mime]) or (mime == "image/webp" and blob[8:12] != b"WEBP"):
        raise FileRejectedError(
            "That file's contents don't match its type. Please upload it again."
        )
    return blob


def pdf_text(blob: bytes) -> str:
    """The text layer of a PDF (first pages only), or "" for scanned or unreadable PDFs."""
    try:
        reader = PdfReader(io.BytesIO(blob))
        pages = reader.pages[:MAX_PDF_PAGES]
        return "\n".join(page.extract_text() or "" for page in pages)
    except Exception:  # a malformed PDF just means "no text layer"; the AI path takes over
        return ""
