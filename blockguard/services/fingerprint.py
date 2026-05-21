"""
BlockGuard Fingerprint Service.

Implements the 3-Tier AI Fingerprinting pipeline:

    Tier 1 — Images    → Perceptual Hashing (pHash) via imagehash + Pillow.
    Tier 2 — Documents → NLP text extraction + SHA-256 of normalised content.
    Tier 3 — Universal → Raw SHA-256 cryptographic hash (fallback for all other types).

Each tier returns a consistent FingerprintResult dataclass so the rest of
the application never needs to branch on file type.
"""
import hashlib
import io
from dataclasses import dataclass, field
from typing import Optional

import imagehash
from PIL import Image, UnidentifiedImageError
from PyPDF2 import PdfReader
from docx import Document


# --- Type Aliases ---
Bytes = bytes


# ---------------------------------------------------------------------------
# Supported MIME/extension groupings
# ---------------------------------------------------------------------------
IMAGE_EXTENSIONS = frozenset({".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"})
TEXT_EXTENSIONS = frozenset({
    ".pdf", ".docx", ".txt", ".csv", ".md",
    ".py", ".html", ".json", ".xml", ".js", ".css",
})


@dataclass
class FingerprintResult:
    """The output of the fingerprinting pipeline for a single file.

    Attributes:
        perceptual_hash: pHash hex string (images only; None otherwise).
        content_hash:    SHA-256 of extracted/normalised content (documents)
                         or of raw bytes (universal fallback).
        full_text:       Normalised text extracted from the file (documents only).
        tier:            Which pipeline tier handled this file (1, 2, or 3).
        description:     Human-readable description of the protection method used.
    """
    perceptual_hash: Optional[str] = None
    content_hash: Optional[str] = None
    full_text: str = ""
    tier: int = 3
    description: str = "Universal Raw Hash"


def _get_extension(filename: str) -> str:
    """Return the lowercase file extension including the leading dot.

    Args:
        filename: The original filename, e.g. 'Report.PDF'.

    Returns:
        Lowercase extension string, e.g. '.pdf'.
    """
    dot_index = filename.rfind(".")
    return filename[dot_index:].lower() if dot_index != -1 else ""


def extract_text(file_bytes: Bytes, filename: str) -> str:
    """Extract and normalise text content from a supported document type.

    Supports PDF, DOCX, and plain-text files including code and data formats.
    All whitespace is collapsed to single spaces for consistent comparison.

    Args:
        file_bytes: Raw bytes of the file.
        filename:   Lowercase filename used to determine the parser.

    Returns:
        A single normalised string of extracted text, or an empty string
        if extraction is not possible for the given format.
    """
    text = ""
    ext = _get_extension(filename)

    if ext == ".pdf":
        try:
            reader = PdfReader(io.BytesIO(file_bytes))
            text = " ".join(
                page.extract_text() or "" for page in reader.pages
            )
        except Exception:
            pass

    elif ext == ".docx":
        try:
            doc = Document(io.BytesIO(file_bytes))
            text = " ".join(para.text for para in doc.paragraphs)
        except Exception:
            pass

    elif ext in TEXT_EXTENSIONS:
        text = file_bytes.decode("utf-8", errors="ignore")

    return " ".join(text.split())   # Collapse all whitespace


def generate_fingerprints(file_bytes: Bytes, filename: str) -> FingerprintResult:
    """Route a file through the 3-Tier fingerprinting pipeline.

    The routing logic is:
        - Tier 1 (IMAGE):  Use perceptual hashing (pHash) for visual similarity.
        - Tier 2 (TEXT):   Extract text, hash normalised content for NLP matching.
        - Tier 3 (UNIVERSAL): SHA-256 of raw bytes for exact binary matching.

    Args:
        file_bytes: Raw bytes of the uploaded file.
        filename:   Original filename (case-insensitive extension matching is applied).

    Returns:
        A FingerprintResult populated according to the selected tier.
    """
    ext = _get_extension(filename)
    result = FingerprintResult()

    # --- Tier 1: Computer Vision (Perceptual Hashing) ---
    if ext in IMAGE_EXTENSIONS:
        result.tier = 1
        result.description = "Computer Vision — Perceptual Hash (pHash)"
        try:
            img = Image.open(io.BytesIO(file_bytes))
            result.perceptual_hash = str(imagehash.phash(img))
        except (UnidentifiedImageError, Exception):
            # Corrupt image: fall through to universal hash
            result.tier = 3
            result.description = "Universal Raw Hash (image parse failed)"
            result.content_hash = hashlib.sha256(file_bytes).hexdigest()
        return result

    # --- Tier 2: NLP Sequence Matching ---
    if ext in TEXT_EXTENSIONS:
        result.tier = 2
        result.description = "NLP Sequence Matching — Content Hash (SHA-256)"
        full_text = extract_text(file_bytes, filename)
        result.full_text = full_text

        if full_text.strip():
            result.content_hash = hashlib.sha256(
                full_text.encode("utf-8")
            ).hexdigest()
        else:
            # Empty extraction: fall through to raw hash
            result.content_hash = hashlib.sha256(file_bytes).hexdigest()
            result.description += " [raw fallback — text extraction empty]"
        return result

    # --- Tier 3: Universal Cryptographic Fingerprint ---
    result.tier = 3
    result.description = "Universal Raw Hash — SHA-256 (exact binary match)"
    result.content_hash = hashlib.sha256(file_bytes).hexdigest()
    return result
