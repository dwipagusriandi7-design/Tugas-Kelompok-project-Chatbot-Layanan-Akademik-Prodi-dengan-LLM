"""Uji aplikasi Flask: enam skenario panduan (bagian 8) + sambungan klasifier, intents.json, CORS.
Jalankan: python -m pytest tests -q"""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # sama seperti test_pipeline.py, agar `pytest` biasa juga menemukan paket backend

import pytest

from backend import log_db, main
from backend.knowledge_base import KnowledgeBase
from backend.pipeline import LLMError

KB_DEMO = KnowledgeBase.load(ROOT / "demo" / "faq.json", ROOT / "demo" / "dokumen")


@pytest.fixture()
def env(tmp_path, monkeypatch):
    db = str(tmp_path / "log.db")
    monkeypatch.setattr(log_db, "DB_PATH", db)
    monkeypatch.setattr(main, "kb", KB_DEMO)          # data demo agar hasil tidak bergantung pada isi data/
    monkeypatch.setattr(main, "API_KEY", None)        # tanpa panggilan LLM sungguhan
    log_db.init_db(db)
    return main.app.test_client(), db, monkeypatch


def _log(db):
    return sqlite3.connect(db).execute("SELECT waktu, intent, skor, route, pesan_masked FROM chat_log").fetchall()


def test_1_pertanyaan_baku(env):
    c, _, _ = env
    r = c.post("/chat", json={"message": "bagaimana cara mengisi krs"})
    assert r.status_code == 200 and r.get_json()["route"] == "faq"


def test_2_bahasa_santai(env):
    c, _, _ = env
    r = c.post("/chat", json={"message": "min krs ku blm di acc pa"})
    assert r.status_code == 200 and r.get_json()["answer"]   # intent krs dinilai setelah n-gram karakter dari Model Engineer


def test_3_di_luar_cakupan(env):
    c, _, _ = env
    r = c.post("/chat", json={"message": "rekomendasi warung bakso"})
    assert r.status_code == 200 and r.get_json()["route"] in ("refused", "clarify")


def test_4_nim_tersamar_di_log(env):
    c, db, mp = env
    mp.setattr(log_db, "SIMPAN_PESAN", True)           # aktifkan penyimpanan pesan agar masking benar-benar terlihat
    r = c.post("/chat", json={"message": "nilai saya 2310001234 belum keluar"})
    assert r.status_code == 200
    isi = json.dumps(_log(db))
    assert "2310001234" not in isi and "********" in isi


def test_4b_pesan_tidak_disimpan_secara_bawaan(env):
    c, db, _ = env
    c.post("/chat", json={"message": "nilai saya 2310001234 belum keluar"})
    assert all(row[4] is None for row in _log(db))


def test_5_kosong_dan_tidak_valid(env):
    c, _, _ = env
    assert c.post("/chat", json={"message": ""}).status_code == 400
    assert c.post("/chat", json={"message": "a"}).status_code == 400
    assert c.post("/chat", json={}).status_code == 400
    assert c.post("/chat", data="bukan json", content_type="text/plain").status_code == 400
    assert c.post("/chat", json={"message": 123}).status_code == 400
    assert "detail" in c.post("/chat", json={}).get_json()


def test_5b_pesan_panjang_dipotong(env):
    c, _, _ = env
    r = c.post("/chat", json={"message": "krs " * 700})   # 2.800 karakter
    assert r.status_code == 200 and "dipotong" in r.get_json()["catatan"]


def test_5c_badan_terlalu_besar_ditolak(env):
    c, _, _ = env
    assert c.post("/chat", json={"message": "x" * 100_000}).status_code == 413


def test_6_llm_mati_fallback_lokal(env):
    c, _, mp = env
    panggilan = {"n": 0}

    def mati(system, user):
        panggilan["n"] += 1
        raise LLMError("key salah")

    mp.setattr(main, "API_KEY", "salah")
    mp.setattr(main, "call_llm", mati)
    r = c.post("/chat", json={"message": "Bagaimana skema penilaian seminar hasil?"})
    assert panggilan["n"] >= 1, "tes ini hanya bermakna bila jalur LLM benar-benar dicoba"
    assert r.status_code == 200 and r.get_json()["answer"]
    assert "LLM tidak tersedia" in r.get_json()["catatan"]


def test_7_rujuk_admin(env):
    c, db, _ = env
    r = c.post("/chat", json={"message": "saya depresi dan tidak sanggup bayar ukt"})
    assert r.get_json()["route"] == "rujuk_admin" and "admin" in r.get_json()["answer"]
    assert _log(db)[-1][1] == "rujuk_admin"


def test_8_izin_sakit_bukan_sensitif(env):
    c, _, _ = env
    r = c.post("/chat", json={"message": "kalau tidak ikut ujian karena sakit prosedurnya bagaimana"})
    assert r.get_json()["route"] != "rujuk_admin"


def test_9_sambungan_classify(env):
    c, db, mp = env
    mp.setattr(main, "classify", lambda teks: ("krs", 0.91))
    r = c.post("/chat", json={"message": "bagaimana cara mengisi krs"}).get_json()
    assert r["intent"] == "krs" and r["score"] == 0.91
    assert _log(db)[-1][1:3] == ("krs", 0.91)


def test_9b_classify_rusak_tidak_mematikan_chatbot(env):
    c, _, mp = env

    def rusak(teks):
        raise RuntimeError("model belum dimuat")

    mp.setattr(main, "classify", rusak)
    r = c.post("/chat", json={"message": "bagaimana cara mengisi krs"})
    assert r.status_code == 200 and r.get_json()["intent"] == r.get_json()["route"]


def test_10_jawaban_dari_intents_json(env):
    c, db, mp = env
    mp.setattr(main, "intents", {"krs": {"respons": "KRS diisi di portal. ", "sumber": "https://contoh.ac.id/krs", "diperbarui": "7 Des 2026"}})
    mp.setattr(main, "classify", lambda teks: ("krs", 0.9))
    mp.setattr(main, "JAWABAN_DARI_INTENT", True)
    r = c.post("/chat", json={"message": "min krs ku blm di acc pa"}).get_json()
    assert r["route"] == "intent" and r["answer"].startswith("KRS diisi") and r["sources"] == ["https://contoh.ac.id/krs"]
    assert "7 Des 2026" in r["catatan"]
    mp.setattr(main, "classify", lambda teks: ("fallback", 0.1))
    r = c.post("/chat", json={"message": "rekomendasi warung bakso"}).get_json()
    assert r["route"] == "refused" and "admin" in r["answer"]
    mp.setattr(main, "classify", lambda teks: ("intent_tak_dikenal", 0.5))   # tidak ada di intents.json -> pipeline
    assert c.post("/chat", json={"message": "bagaimana cara mengisi krs"}).get_json()["route"] == "faq"


def test_11_health_dan_cors(env):
    c, _, _ = env
    h = c.get("/api/health")
    assert h.status_code == 200 and h.get_json()["framework"] == "flask"
    ok = c.options("/chat", headers={"Origin": "http://127.0.0.1:5500", "Access-Control-Request-Method": "POST"})
    assert ok.headers.get("Access-Control-Allow-Origin") == "http://127.0.0.1:5500"
    asing = c.post("/chat", json={"message": "halo semua"}, headers={"Origin": "http://situs-lain.example"})
    assert "Access-Control-Allow-Origin" not in asing.headers


def test_12_alamat_tak_dikenal_json(env):
    c, _, _ = env
    r = c.get("/tidak-ada")
    assert r.status_code == 404 and "detail" in r.get_json()
    assert c.get("/chat").status_code == 405


def test_13_provider_groq_gagal_tetap_fallback(env):
    from backend import groq_rest
    c, _, mp = env

    def gagal(*a, **k):
        raise groq_rest.GroqRestError("HTTP 401")

    mp.setattr(groq_rest, "generate", gagal)
    mp.setattr(main, "PROVIDER", "groq")
    mp.setattr(main, "API_KEY", "salah")
    r = c.post("/chat", json={"message": "Bagaimana skema penilaian seminar hasil?"})
    assert r.status_code == 200 and "LLM tidak tersedia" in r.get_json()["catatan"]


def test_14_health_memuat_penyedia_llm(env):
    h = env[0].get("/api/health").get_json()
    assert h["llm_provider"] in ("gemini", "groq") and "intent_model" in h
