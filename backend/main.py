import logging
import os

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from . import config  # memuat .env lebih dulu
from .gemini_rest import GeminiRestError, generate
from .intents import jawaban_intent, load_intents
from .knowledge_base import KnowledgeBase
from .log_db import init_db, log_chat
from .masking import mask
from .pipeline import LLMError, respond

# Adaptor ke model Model Engineer: classify(teks) -> (intent, skor). Bila model belum tersedia (belum dilatih,
# folder model_engineer/ tidak ada), classify = None dan intent sementara sama dengan route pipeline.
try:
    from . import intent_model as _intent_model
    classify = _intent_model.classify if _intent_model.TERSEDIA else None
except ModuleNotFoundError as exc:
    if exc.name != f"{__package__}.intent_model":
        raise
    classify = None

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("chatbot")

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024  # tolak badan permintaan yang tidak wajar besarnya (HTTP 413)
app.json.ensure_ascii = False

kb = KnowledgeBase.load()
log.info("KB_MODE=%s | FAQ=%d | chunk=%d", config.KB_MODE, kb.report.faq_loaded, kb.report.chunks)
init_db()
intents = load_intents()
log.info("intents.json: %d intent dimuat", len(intents))

# Penyedia LLM: gemini (bawaan) atau groq. Kunci selalu dari .env, tidak pernah dari kode.
PROVIDER = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
if PROVIDER not in ("gemini", "groq"):
    raise ValueError("LLM_PROVIDER harus 'gemini' atau 'groq'")
if PROVIDER == "gemini":
    API_KEY = os.getenv("GEMINI_API_KEY") or None
    MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
else:
    API_KEY = os.getenv("GROQ_API_KEY") or None
    MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
TIMEOUT = float(os.getenv("GEMINI_TIMEOUT", "60"))
# 1 = jawaban diambil dari intents.json berdasarkan intent hasil classify(); 0 = jawaban dari pipeline (bawaan)
JAWABAN_DARI_INTENT = os.getenv("JAWABAN_DARI_INTENT", "0") == "1"

MAX_CHARS = 2000
MIN_CHARS = 2
ALLOWED_ORIGINS = {"http://127.0.0.1:5500", "http://localhost:5500"} | {
    o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()}

FALLBACK_TEXT = "Maaf, saya belum memahami pertanyaan tersebut. Silakan hubungi admin prodi."

# Kasus sensitif dirutekan ke manusia (panduan bagian 9). Daftar ini DRAF: sepakati dengan Ketua/QA.
# Sengaja sempit: kata seperti "sakit" tidak dipakai karena "izin sakit saat ujian" adalah FAQ biasa.
KATA_SENSITIF = (
    "tidak mampu bayar", "tidak sanggup bayar", "kesulitan ekonomi", "depresi",
    "bunuh diri", "dilecehkan", "pelecehan", "kekerasan seksual",
)
PESAN_RUJUK_ADMIN = (
    "Pertanyaan ini sebaiknya dibahas langsung dengan manusia. Silakan hubungi admin prodi "
    "atau layanan konseling kampus. Chatbot ini tidak dapat membantu kasus pribadi seperti ini."
)


def call_llm(system: str, user: str) -> str | None:
    """Panggilan REST langsung (tanpa SDK) ke penyedia terpilih; semua galat penyedia dijadikan LLMError."""
    try:
        if PROVIDER == "gemini":
            return generate(system, user, model=MODEL, api_key=API_KEY, timeout=TIMEOUT)
        from .groq_rest import GroqRestError, generate as generate_groq   # impor malas: berkas hanya perlu bila dipakai
        try:
            return generate_groq(system, user, model=MODEL, api_key=API_KEY, timeout=TIMEOUT)
        except GroqRestError as exc:
            raise LLMError(str(exc)) from exc
    except GeminiRestError as exc:
        raise LLMError(str(exc)) from exc


def _galat(status: int, detail: str):
    return jsonify({"detail": detail}), status


def _balasan(answer, route, intent, score=0.0, sources=None, catatan=""):
    return jsonify({"answer": answer, "sources": sources or [], "route": route, "intent": intent,
                    "score": round(float(score), 3), "catatan": catatan})


@app.after_request
def _cors(resp):
    origin = request.headers.get("Origin")
    if origin in ALLOWED_ORIGINS:
        resp.headers["Access-Control-Allow-Origin"] = origin
        resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
        resp.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
        resp.headers["Vary"] = "Origin"
    return resp


@app.errorhandler(HTTPException)
def _http_galat(exc: HTTPException):
    pesan = {404: "Alamat tidak ditemukan.", 405: "Metode tidak diizinkan.",
             413: "Permintaan terlalu besar."}.get(exc.code, exc.description)
    return _galat(exc.code, pesan)


@app.errorhandler(Exception)
def _galat_tak_terduga(exc: Exception):
    log.exception("galat tak terduga")
    return _galat(500, "Terjadi kesalahan pada server. Silakan coba lagi.")


@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "framework": "flask", "kb_mode": config.KB_MODE.upper(),
                    "llm_provider": PROVIDER, "llm_configured": bool(API_KEY), "gemini_configured": PROVIDER == "gemini" and bool(API_KEY), "model": MODEL, "faq_entries": kb.report.faq_loaded,
                    "doc_chunks": kb.report.chunks, "retrieval": "tfidf",
                    "intent_model": classify is not None, "intents_loaded": len(intents),
                    "jawaban_dari_intent": JAWABAN_DARI_INTENT})


@app.route("/chat", methods=["POST"])       # nama sesuai panduan
@app.route("/api/chat", methods=["POST"])   # dipertahankan agar klien lama tetap jalan
def chat():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("message"), str):
        return _galat(400, 'Permintaan tidak valid. Kirim JSON {"message": "..."}.')
    pesan = data["message"].strip()
    if len(pesan) < MIN_CHARS:
        return _galat(400, "Pesan terlalu pendek atau kosong. Tuliskan pertanyaan Anda.")
    catatan = ""
    if len(pesan) > MAX_CHARS:
        pesan = pesan[:MAX_CHARS]
        catatan = f"Pesan dipotong menjadi {MAX_CHARS} karakter."

    aman = mask(pesan)  # masking SEBELUM klasifikasi, log, dan pengiriman ke LLM

    if any(k in aman.lower() for k in KATA_SENSITIF):
        log_chat("rujuk_admin", 0.0, "rujuk_admin", aman)
        return _balasan(PESAN_RUJUK_ADMIN, "rujuk_admin", "rujuk_admin", catatan=catatan)

    intent = skor = None
    if classify is not None:
        try:
            intent, skor = classify(aman)
        except Exception:  # klasifier rusak tidak boleh mematikan chatbot
            log.exception("classify() gagal; memakai route pipeline sebagai intent")

    # Opsional: jawaban dari intents.json berdasarkan intent (saklar JAWABAN_DARI_INTENT)
    if JAWABAN_DARI_INTENT and intent is not None:
        if intent == "fallback":
            log_chat(intent, skor, "refused", aman)
            return _balasan(FALLBACK_TEXT, "refused", intent, skor, catatan=catatan)
        dari_intent = jawaban_intent(intents, intent)
        if dari_intent:
            teks, sumber, cat_intent = dari_intent
            log_chat(intent, skor, "intent", aman)
            return _balasan(teks, "intent", intent, skor, sumber, " ".join(c for c in (catatan, cat_intent) if c))

    try:
        result = respond(aman, kb, call_llm if API_KEY else None)
    except LLMError as exc:
        # Skenario uji 6: LLM mati/key salah -> fallback lokal tetap menjawab, tidak crash.
        log.warning("Gemini gagal (%s); memakai jawaban lokal", exc)
        result = respond(aman, kb, None)
        catatan = (catatan + " " if catatan else "") + "Layanan LLM tidak tersedia; jawaban berasal dari data lokal."

    if intent is None:
        intent, skor = result.route, result.score
    log_chat(intent, skor, result.route, aman)
    return _balasan(result.answer, result.route, intent, skor, result.sources, catatan)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "8000")), debug=False)
