"""Pemuat intents.json (disusun Data Engineer). Dua bentuk diterima:
  panduan   : {intent: {"contoh": [...], "respons": "..." | [...]}}
  Data Eng. : {"intents": {intent: {"patterns": [...], "responses": [...]}}}
Intent tanpa respons terisi dilewati (dengan peringatan), supaya jawaban kosong tidak pernah dikirim ke pengguna.

Kolom opsional per intent: "sumber" (tautan resmi) dan "diperbarui" (tanggal pembaruan informasi),
sesuai ketentuan etika panduan (jawaban dari sumber resmi, dengan tanggal pembaruan).
Berkas tidak ada atau rusak -> {} (aplikasi tetap jalan memakai pipeline).
"""
import json
import logging
import os
from pathlib import Path

log = logging.getLogger("chatbot.intents")

DEFAULT_PATH = os.getenv("INTENTS_PATH", "data/intents.json")


def _respons(value) -> str | None:
    if isinstance(value, str):
        value = [value]
    if isinstance(value, list):
        bagian = [v.strip() for v in value if isinstance(v, str) and v.strip()]
        if bagian:
            return "\n\n".join(bagian)
    return None


def load_intents(path: str | None = None) -> dict[str, dict]:
    p = Path(path or DEFAULT_PATH)
    if not p.exists():
        return {}
    try:
        raw = json.loads(p.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        log.warning("intents.json tidak terbaca (%s); dilewati", exc)
        return {}
    if not isinstance(raw, dict):
        log.warning("intents.json harus berupa objek {intent: {...}}; dilewati")
        return {}
    if isinstance(raw.get("intents"), dict):          # bentuk Data Engineer
        raw = raw["intents"]
    hasil, kosong = {}, []
    for nama, isi in raw.items():
        isi = isi if isinstance(isi, dict) else {}
        teks = _respons(isi.get("respons", isi.get("responses")))
        if teks is None:
            kosong.append(nama)
            continue
        hasil[nama] = {"respons": teks, "sumber": isi.get("sumber"), "diperbarui": isi.get("diperbarui")}
    if kosong:
        log.warning("%d intent dilewati karena respons kosong: %s", len(kosong), ", ".join(kosong))
    return hasil


def jawaban_intent(intents: dict[str, dict], intent: str):
    """Kembalikan (teks, sumber:list[str], catatan:str) atau None bila intent tidak ada."""
    isi = intents.get(intent)
    if not isi:
        return None
    sumber = [isi["sumber"]] if isinstance(isi.get("sumber"), str) and isi["sumber"].strip() else []
    catatan = f"Informasi diperbarui: {isi['diperbarui']}." if isinstance(isi.get("diperbarui"), str) and isi["diperbarui"].strip() else ""
    return isi["respons"], sumber, catatan
