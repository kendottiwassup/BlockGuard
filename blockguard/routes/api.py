"""
BlockGuard API Routes Blueprint.

All REST endpoints are registered here under the /api prefix.
Each route performs input validation before delegating to a service.

Endpoints:
    POST /api/register  — Register a new asset on the ledger.
    POST /api/ai_scan   — Scan a file or URL for infringement.
    GET  /api/ledger    — Retrieve all ledger records + analytics.
    POST /api/chat      — Query the RAG chatbot.
"""
import hashlib
import sqlite3

from flask import Blueprint, current_app, jsonify, request

from blockguard.models.ledger import LedgerAsset, LedgerModel
from blockguard.services.chatbot import get_chat_response
from blockguard.services.crawler import fetch_url
from blockguard.services.fingerprint import generate_fingerprints
from blockguard.services.scanner import run_scan

api_bp = Blueprint("api", __name__)


# ---------------------------------------------------------------------------
# POST /api/register
# ---------------------------------------------------------------------------
@api_bp.route("/register", methods=["POST"])
def register():
    """Mint a new intellectual asset onto the BlockGuard ledger.

    Accepts a multipart/form-data POST with:
        file  (required): The asset file to register.
        owner (optional): Creator name; defaults to 'Anonymous'.

    Returns:
        200 JSON: {"message": str, "id": sha256_hash_str}
        400 JSON: {"error": str}
    """
    if "file" not in request.files or not request.files["file"].filename:
        return jsonify({"error": "No file was uploaded."}), 400

    uploaded_file = request.files["file"]
    owner = (request.form.get("owner") or "Anonymous").strip()[:128]

    if not owner:
        owner = "Anonymous"

    file_bytes = uploaded_file.read()
    if len(file_bytes) == 0:
        return jsonify({"error": "Uploaded file is empty."}), 400

    if len(file_bytes) > current_app.config["MAX_CONTENT_LENGTH"]:
        return jsonify({"error": "File exceeds the maximum allowed size (32 MB)."}), 413

    # --- Fingerprint ---
    fingerprint = generate_fingerprints(file_bytes, uploaded_file.filename)

    # --- Build blockchain block ---
    originating_node_hash = hashlib.sha256(file_bytes).hexdigest()
    prev_hash = LedgerModel.get_last_block_hash()

    asset = LedgerAsset(
        filename=uploaded_file.filename,
        originating_node_hash=originating_node_hash,
        previous_block_hash=prev_hash,
        owner=owner,
        perceptual_hash=fingerprint.perceptual_hash,
        content_hash=fingerprint.content_hash,
        full_text=fingerprint.full_text,
    )

    try:
        LedgerModel.insert(asset)
    except sqlite3.IntegrityError:
        return jsonify({"error": "This exact asset is already registered on the ledger."}), 409

    return jsonify({
        "message": f"Asset secured. Method: {fingerprint.description}.",
        "id": originating_node_hash,
        "tier": fingerprint.tier,
    })


# ---------------------------------------------------------------------------
# POST /api/ai_scan
# ---------------------------------------------------------------------------
@api_bp.route("/ai_scan", methods=["POST"])
def ai_scan():
    """Run the AI infringement detection pipeline on a file or URL.

    Accepts a multipart/form-data POST with ONE of:
        scan_url       (str):  URL to download and analyse.
        suspected_file (file): Locally uploaded file to analyse.

    Returns:
        200 JSON: {"message": str}
        400 JSON: {"message": str}   (errors are surfaced as messages for the UI log)
    """
    file_bytes: bytes | None = None
    filename: str = ""
    preamble_log: str = ""

    # --- Input Resolution: URL takes priority ---
    scan_url = (request.form.get("scan_url") or "").strip()

    if scan_url:
        crawl = fetch_url(scan_url)
        preamble_log = crawl.log
        if not crawl.success:
            return jsonify({"message": f"CRAWLER ERROR: {crawl.error}\n{preamble_log}"}), 400
        file_bytes = crawl.file_bytes
        filename = crawl.filename.lower()

    elif "suspected_file" in request.files and request.files["suspected_file"].filename:
        f = request.files["suspected_file"]
        file_bytes = f.read()
        filename = f.filename.lower()
        preamble_log = f"[SCAN] File uploaded locally: '{f.filename}'\n"

    else:
        return jsonify({"message": "No file or URL was provided for scanning."}), 400

    if not file_bytes:
        return jsonify({"message": "The target file is empty or could not be read."}), 400

    # --- Run Scan ---
    report = run_scan(file_bytes, filename, preamble_log)

    if not report.success:
        return jsonify({"message": f"SCAN FAILED: {report.error}\n{report.details}"}), 400

    if report.infringement_count > 0:
        summary = (
            f"⚠ AI ANALYSIS COMPLETE: {report.infringement_count} infringement(s) detected."
        )
    else:
        summary = "✓ AI ANALYSIS COMPLETE: No infringements found in the ledger."

    return jsonify({"message": f"{summary}\n{report.details}"})


# ---------------------------------------------------------------------------
# GET /api/ledger
# ---------------------------------------------------------------------------
@api_bp.route("/ledger", methods=["GET"])
def get_ledger():
    """Retrieve all ledger records and analytics counters.

    Returns:
        200 JSON: {
            "assets":    list[dict],
            "analytics": {"protected": int, "infringed": int}
        }
    """
    assets = [dict(row) for row in LedgerModel.get_all()]
    analytics = LedgerModel.get_analytics()
    return jsonify({"assets": assets, "analytics": analytics})


# ---------------------------------------------------------------------------
# POST /api/chat
# ---------------------------------------------------------------------------
@api_bp.route("/chat", methods=["POST"])
def chat():
    """Process a user message through the RAG chatbot pipeline.

    Accepts a JSON body: {"message": str}

    Returns:
        200 JSON: {"answer": str, "source": str}
        400 JSON: {"answer": str, "source": "Error"}
    """
    try:
        body = request.get_json(force=True, silent=True) or {}
        user_message = (body.get("message") or "").strip()
    except Exception:
        return jsonify({"answer": "Invalid request format.", "source": "Error"}), 400

    if not user_message:
        return jsonify({"answer": "Please send a non-empty message.", "source": "Error"}), 400

    if len(user_message) > 2000:
        return jsonify({"answer": "Message is too long (max 2,000 characters).", "source": "Error"}), 400

    response = get_chat_response(user_message)
    return jsonify({"answer": response.answer, "source": response.source})
