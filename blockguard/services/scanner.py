"""
BlockGuard Scanner Service.

Orchestrates the AI infringement detection pipeline. Given a suspected file,
it routes through the same 3-Tier system used during registration and compares
the result against every protected record in the ledger.

Results are returned as a ScanReport for clean serialisation in the API layer.
"""
from __future__ import annotations

import difflib
import hashlib
from dataclasses import dataclass, field

import imagehash

from blockguard.models.ledger import LedgerModel
from blockguard.services.fingerprint import (
    IMAGE_EXTENSIONS,
    TEXT_EXTENSIONS,
    extract_text,
    _get_extension,
)
from config import get_config

_cfg = get_config()


@dataclass
class ScanReport:
    """Complete results of an AI infringement scan.

    Attributes:
        infringement_count: Number of ledger assets flagged as infringed.
        details:            Multi-line console log string for the UI.
        success:            False if the scan could not be completed.
        error:              Error description (populated only when success=False).
    """
    infringement_count: int = 0
    details: str = ""
    success: bool = True
    error: str = ""


def _scan_image(file_bytes: bytes, preamble_log: str) -> ScanReport:
    """Run Tier 1 perceptual hash comparison against all protected image records.

    Args:
        file_bytes:   Raw bytes of the suspected image file.
        preamble_log: Any log text accumulated before this scan (e.g. crawler output).

    Returns:
        A populated ScanReport instance.
    """
    report = ScanReport(details=preamble_log)

    try:
        import io
        from PIL import Image
        suspected_phash = imagehash.phash(Image.open(io.BytesIO(file_bytes)))
    except Exception:
        report.success = False
        report.error = "Could not process image — file may be corrupt or unsupported."
        return report

    records = LedgerModel.get_all_protected()
    for rec in records:
        if not rec["perceptual_hash"]:
            continue
        try:
            registered_phash = imagehash.hex_to_hash(rec["perceptual_hash"])
            distance = suspected_phash - registered_phash
        except Exception:
            continue

        if distance <= _cfg.IMAGE_PHASH_THRESHOLD:
            LedgerModel.mark_infringed(rec["id"])
            report.infringement_count += 1
            report.details += (
                f"\n[IMAGE AI] ⚠ Visual match detected: '{rec['filename']}' "
                f"(Hamming distance: {distance} ≤ threshold {_cfg.IMAGE_PHASH_THRESHOLD})"
            )
        else:
            report.details += (
                f"\n[IMAGE AI] ✓ '{rec['filename']}' is visually distinct "
                f"(distance: {distance})."
            )

    return report


def _scan_text(file_bytes: bytes, filename: str, preamble_log: str) -> ScanReport:
    """Run Tier 2 NLP sequence matching against all protected document records.

    Args:
        file_bytes:   Raw bytes of the suspected document.
        filename:     Lowercase filename for format detection.
        preamble_log: Any log text accumulated before this scan.

    Returns:
        A populated ScanReport instance.
    """
    report = ScanReport(details=preamble_log)
    suspected_text = extract_text(file_bytes, filename)

    if not suspected_text.strip():
        report.success = False
        report.error = "AI scan failed: could not extract any text from the document."
        return report

    records = LedgerModel.get_all_protected()
    for rec in records:
        if not rec["content_hash"]:
            continue

        if rec["filename"].lower() == filename:
            report.details += f"\n[TEXT AI] ↩ Skipped '{rec['filename']}' (same filename — self-check)."
            continue

        registered_text = rec["full_text"] or ""
        if not registered_text:
            continue

        ratio = difflib.SequenceMatcher(
            None, suspected_text, registered_text, autojunk=False
        ).ratio()
        percentage = int(ratio * 100)

        if ratio >= _cfg.TEXT_SIMILARITY_THRESHOLD:
            LedgerModel.mark_infringed(rec["id"])
            report.infringement_count += 1
            report.details += (
                f"\n[TEXT AI] ⚠ INFRINGEMENT DETECTED against '{rec['filename']}': "
                f"{percentage}% similarity (threshold: {int(_cfg.TEXT_SIMILARITY_THRESHOLD * 100)}%)"
            )
        else:
            report.details += (
                f"\n[TEXT AI] ✓ '{rec['filename']}' — {percentage}% similar. Safe."
            )

    return report


def _scan_universal(file_bytes: bytes, preamble_log: str) -> ScanReport:
    """Run Tier 3 exact SHA-256 hash comparison against all records.

    Args:
        file_bytes:   Raw bytes of the suspected file.
        preamble_log: Any log text accumulated before this scan.

    Returns:
        A populated ScanReport instance.
    """
    report = ScanReport(details=preamble_log)
    suspected_hash = hashlib.sha256(file_bytes).hexdigest()
    records = LedgerModel.get_all_protected()

    for rec in records:
        if rec["content_hash"] == suspected_hash:
            LedgerModel.mark_infringed(rec["id"])
            report.infringement_count += 1
            report.details += (
                f"\n[EXACT MATCH] ⚠ Binary-identical file found: '{rec['filename']}' "
                f"(SHA-256 match)."
            )

    if report.infringement_count == 0:
        report.details += "\n[EXACT MATCH] ✓ No binary-identical files found in ledger."

    return report


def run_scan(file_bytes: bytes, filename: str, preamble_log: str = "") -> ScanReport:
    """Public entry point: route a suspected file through the correct scan tier.

    Args:
        file_bytes:   Raw bytes of the file to analyse.
        filename:     Lowercase filename used for extension-based routing.
        preamble_log: Optional log text to prepend (e.g. from the web crawler).

    Returns:
        A ScanReport with full results.
    """
    ext = _get_extension(filename)

    if ext in IMAGE_EXTENSIONS:
        report = _scan_image(file_bytes, preamble_log)
    elif ext in TEXT_EXTENSIONS:
        report = _scan_text(file_bytes, filename, preamble_log)
    else:
        report = _scan_universal(file_bytes, preamble_log)

    return report
