import logging
import os

from flask import Flask, request, jsonify, abort

from . import config  # memuat .env lebih dulu
from .gemini_rest import GeminiRestError, generate
from .knowledge_base import KnowledgeBase
from .pipeline import LLMError, respond

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("chatbot")

app = Flask(__name__)

# CORS sederhana (tanpa flask-cors): izinkan origin frontend dev
_ALLOWED_ORIGINS = {"http://127.0.0.1:5500", "http://localhost:5500"}


@app.after_request
def _add_cors_headers(response):
    origin = request.headers.get("Origin")
    if origin in _ALLOWED_ORIGINS:
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Credentials"] = "true"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return response


@app.route("/api/health", methods=["GET", "OPTIONS"])
def health():
    if request.method == "OPTIONS":
        return "", 204
    return jsonify({
        "status": "ok",
        "kb_mode": config.KB_MODE.upper(),
        "gemini_configured": bool(API_KEY),
        "model": MODEL,
        "faq_entries": kb.report.faq_loaded,
        "doc_chunks": kb.report.chunks,
        "retrieval": "tfidf",
    })


kb = KnowledgeBase.load()
log.info("KB_MODE=%s | FAQ=%d | chunk=%d", config.KB_MODE, kb.report.faq_loaded, kb.report.chunks)

API_KEY = os.getenv("GEMINI_API_KEY") or None
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
TIMEOUT = float(os.getenv("GEMINI_TIMEOUT", "60"))


def call_gemini(system: str, user: str) -> str | None:
    """Panggilan REST langsung (tanpa SDK). Aturan dipisah dari data pengguna lewat systemInstruction."""
    try:
        return generate(system, user, model=MODEL, api_key=API_KEY, timeout=TIMEOUT)
    except GeminiRestError as exc:
        raise LLMError(str(exc)) from exc


@app.route("/api/chat", methods=["POST", "OPTIONS"])
def chat():
    if request.method == "OPTIONS":
        return "", 204
    payload = request.get_json(silent=True) or {}
    message = payload.get("message", "")
    if not isinstance(message, str) or len(message) < 2 or len(message) > 2000:
        abort(400, "message harus berisi 2–2000 karakter")
    try:
        result = respond(message, kb, call_gemini if API_KEY else None)
    except LLMError as exc:
        abort(502, f"Gagal menghubungi Gemini API: {exc}")
    return jsonify({
        "answer": result.answer,
        "sources": result.sources,
        "route": result.route,
        "score": round(result.score, 3),
    })


if __name__ == "__main__":
    """Jalankan server langsung: python -m backend.main (cocok untuk demo/dev)."""
    app.run(host="127.0.0.1", port=8000, debug=True)
