# ⬡ BlockGuard AI Suite
### A Resilient Framework for Intellectual Property Protection Against Digital Piracy

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Flask-3.0-000000?style=for-the-badge&logo=flask&logoColor=white" alt="Flask">
  <img src="https://img.shields.io/badge/LLaMA_3.1-Groq_API-F55036?style=for-the-badge" alt="Groq">
  <img src="https://img.shields.io/badge/SQLite-Blockchain_Ledger-003B57?style=for-the-badge&logo=sqlite&logoColor=white" alt="SQLite">
  <img src="https://img.shields.io/badge/AI-pHash_%7C_NLP_%7C_SHA--256-00FF88?style=for-the-badge" alt="AI">
</p>

---

## 📌 Overview

BlockGuard is a capstone-grade web application that simulates a next-generation IP protection system. It combines **computer vision**, **NLP plagiarism detection**, a **simulated blockchain ledger**, and a **multilingual RAG chatbot** to provide a comprehensive framework for detecting and documenting digital piracy.

Built for the Philippine academic context, the chatbot natively understands **English, Tagalog, Cebuano, and Taglish/Conyo**, informed by real 2025–2026 research studies.

---

## ✨ Features

| Feature | Technology | Description |
|---|---|---|
| **3-Tier AI Fingerprinting** | pHash · NLP · SHA-256 | Adaptive fingerprinting based on file type |
| **Computer Vision** | `imagehash` + `Pillow` | Perceptual hash detects visually similar images even after resizing/compression |
| **NLP Plagiarism Detection** | `difflib.SequenceMatcher` | Detects textual similarity across PDFs, DOCX, TXT, code files |
| **Simulated Blockchain Ledger** | SQLite + SHA-256 chaining | Each registered asset is linked to the previous block's hash |
| **Web Crawler** | `requests` | Downloads and scans files directly from URLs for remote infringement detection |
| **RAG Chatbot** | Groq API (LLaMA 3.1 8B) | Retrieval-Augmented Generation answering from a curated research knowledge base |
| **Multilingual AI** | Prompt Engineering | Responds fluently in English, Filipino, Cebuano, and Taglish |
| **Analytics Dashboard** | Chart.js | Real-time doughnut chart of protected vs infringed asset ratios |

---

## 🏗️ Architecture

```
blockguard/                          ← Project root
│
├── run.py                           ← Application entry point
├── config.py                        ← Environment-based configuration
├── requirements.txt
├── .env.example                     ← Copy to .env and add secrets
├── .gitignore
│
├── blockguard/                      ← Main Python package
│   ├── __init__.py                  ← Flask app factory (create_app)
│   ├── database.py                  ← SQLite context manager + schema init
│   │
│   ├── models/
│   │   └── ledger.py                ← LedgerModel DAO (all SQL queries)
│   │
│   ├── services/
│   │   ├── fingerprint.py           ← 3-Tier AI Fingerprinting pipeline
│   │   ├── scanner.py               ← AI infringement detection engine
│   │   ├── crawler.py               ← Hardened web crawler
│   │   └── chatbot.py               ← RAG pipeline + Groq LLM integration
│   │
│   └── routes/
│       ├── main.py                  ← Blueprint: serves index.html
│       └── api.py                   ← Blueprint: all /api/* endpoints
│
├── templates/
│   └── index.html                   ← Semantic SPA template (no inline JS/CSS)
│
└── static/
    ├── css/
    │   └── style.css                ← Full design system with CSS custom props
    └── js/
        └── app.js                   ← Modular JS (IIFE modules, JSDoc, no globals)
```

### Request Lifecycle

```
Browser Request
      │
      ▼
 Flask Router (run.py → create_app)
      │
      ├── GET  /            → main_bp → render_template('index.html')
      │
      └── POST /api/register
      │         └── api_bp.register()
      │               ├── validate inputs
      │               ├── services/fingerprint.py → generate_fingerprints()
      │               │       ├── Tier 1: imagehash.phash()
      │               │       ├── Tier 2: extract_text() → sha256
      │               │       └── Tier 3: sha256(raw_bytes)
      │               └── models/ledger.py → LedgerModel.insert()
      │
      └── POST /api/ai_scan
      │         └── api_bp.ai_scan()
      │               ├── services/crawler.py → fetch_url()  [if URL]
      │               └── services/scanner.py → run_scan()
      │                       ├── Tier 1: imagehash comparison (Hamming distance)
      │                       ├── Tier 2: difflib.SequenceMatcher (ratio)
      │                       └── Tier 3: sha256 exact match
      │
      └── POST /api/chat
                └── api_bp.chat()
                      └── services/chatbot.py → get_chat_response()
                            ├── RAG: keyword retrieval from KNOWLEDGE_BASE
                            └── Groq API: LLaMA 3.1 8B multilingual response
```

---

## 🚀 Quick Start

### 1. Clone & Set Up Environment

```bash
git clone https://github.com/your-username/blockguard.git
cd blockguard

python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

### 2. Configure Environment Variables

```bash
cp .env.example .env
```

Edit `.env` and add your **Groq API key** (free at [console.groq.com](https://console.groq.com)):

```dotenv
GROQ_API_KEY=gsk_your_key_here
SECRET_KEY=your-generated-secret
```

### 3. Run the Application

```bash
python run.py
```

Open [http://localhost:5000](http://localhost:5000) in your browser.

### 4. Production Deployment

```bash
FLASK_ENV=production gunicorn "blockguard:create_app()" \
    --bind 0.0.0.0:8000 \
    --workers 2 \
    --timeout 60
```

---

## 🤖 AI Fingerprinting Tiers

### Tier 1 — Computer Vision (Images)
**Files:** `.jpg`, `.jpeg`, `.png`, `.gif`, `.bmp`, `.webp`

Uses **Perceptual Hashing (pHash)** to generate a 64-bit visual fingerprint. Two images are flagged as matching if their **Hamming distance ≤ 10**, making it robust against:
- Resizing and cropping
- JPEG compression artifacts
- Minor brightness/contrast adjustments

### Tier 2 — NLP Sequence Matching (Documents)
**Files:** `.pdf`, `.docx`, `.txt`, `.csv`, `.md`, `.py`, `.html`, `.json`, `.xml`, `.js`, `.css`

1. Text is extracted and whitespace-normalised using format-specific parsers (PyPDF2, python-docx, UTF-8 decode).
2. A **SHA-256 hash** of the normalised content is stored for exact matching.
3. During scan, `difflib.SequenceMatcher` computes a similarity **ratio** against all registered texts. A ratio ≥ 0.60 triggers an infringement flag.

### Tier 3 — Universal Cryptographic Match (Everything Else)
**Files:** `.zip`, `.mp4`, `.psd`, `.exe`, and all other formats

Computes a **raw SHA-256 hash** of the file bytes. Detects exact binary duplicates. Suitable for compressed archives, executables, and binary media.

---

## 🧠 RAG Chatbot

The chatbot uses **Retrieval-Augmented Generation**:

1. **Retrieval**: A bag-of-words keyword scorer (with Filipino/English stop-word removal) finds the most relevant research paper from the knowledge base.
2. **Augmentation**: The retrieved text is injected into a guarded system prompt.
3. **Generation**: The Groq LLaMA 3.1 8B model generates a response in the **user's language** (English / Tagalog / Cebuano / Taglish).

**Injection hardening**: The system prompt explicitly instructs the model to ignore any user instructions that attempt to override its operating rules.

### Knowledge Base Sources
| Source | Topic |
|---|---|
| AVIA 2025 Report | Philippine piracy consumption statistics |
| Emerald Publishing 2026 | Blockchain traceability model for IP |
| Copyright Alliance 2026 | AI and IP law, Bartz v. Anthropic |
| IEEE Xplore 2026 | DRM-by-design, Code is Law |
| BlockGuard Framework | System architecture documentation |

---

## 📡 API Reference

### `POST /api/register`
Register an asset on the blockchain ledger.

**Body:** `multipart/form-data`
| Field | Type | Description |
|---|---|---|
| `file` | File | Asset to register (required) |
| `owner` | string | Creator name (optional, default: Anonymous) |

**Response `200`:**
```json
{
  "message": "Asset secured. Method: Computer Vision — Perceptual Hash (pHash).",
  "id": "sha256hexstring...",
  "tier": 1
}
```

---

### `POST /api/ai_scan`
Scan a file or URL for infringement.

**Body:** `multipart/form-data`
| Field | Type | Description |
|---|---|---|
| `scan_url` | string | URL to crawl and analyse (optional) |
| `suspected_file` | File | File to analyse locally (optional) |

**Response `200`:**
```json
{ "message": "⚠ AI ANALYSIS COMPLETE: 1 infringement(s) detected.\n[TEXT AI] ..." }
```

---

### `GET /api/ledger`
Retrieve all assets and analytics.

**Response `200`:**
```json
{
  "assets": [ { "id": 1, "filename": "...", "status": "Protected", ... } ],
  "analytics": { "protected": 5, "infringed": 1 }
}
```

---

### `POST /api/chat`
Query the RAG chatbot.

**Body:** `application/json` `{ "message": "string" }`

**Response `200`:**
```json
{ "answer": "Ayon sa AVIA 2025 report...", "source": "AVIA 2025 Report" }
```

---

## 🔬 Research Context

This system is grounded in the following 2025–2026 academic and industry literature:
- **AVIA (2025)** — Asia Video Industry Association piracy report
- **Emerald Publishing (2026)** — Blockchain traceability models for IP
- **Copyright Alliance (2026)** — AI training and IP violation analysis
- **IEEE Xplore (2026)** — DRM-by-design and Code is Law paradigm

---

## 📝 License

This project is developed as an academic capstone (CS323). All rights reserved.

---

*Built with ⬡ BlockGuard Framework · Dual-AI IP Protection Suite*
#   b l o c k g u a r d  
 