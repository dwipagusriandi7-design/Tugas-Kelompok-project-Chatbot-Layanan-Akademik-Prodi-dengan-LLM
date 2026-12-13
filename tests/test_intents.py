import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.intents import jawaban_intent, load_intents


def _tulis(tmp_path, isi):
    p = tmp_path / "intents.json"
    p.write_text(json.dumps(isi), encoding="utf-8")
    return str(p)


def test_berkas_tidak_ada(tmp_path):
    assert load_intents(str(tmp_path / "tidak_ada.json")) == {}


def test_berkas_rusak(tmp_path):
    p = tmp_path / "rusak.json"
    p.write_text("{bukan json", encoding="utf-8")
    assert load_intents(str(p)) == {}


def test_format_panduan_dan_daftar_respons(tmp_path):
    p = _tulis(tmp_path, {
        "krs": {"contoh": ["cara isi krs"], "respons": "KRS diisi di portal."},
        "cuti": {"contoh": ["cara cuti"], "respons": ["Ajukan ke prodi.", "Gunakan formulir cuti."], "sumber": "https://x.ac.id/cuti", "diperbarui": "7 Des 2026"},
    })
    d = load_intents(p)
    assert set(d) == {"krs", "cuti"}
    teks, sumber, catatan = jawaban_intent(d, "cuti")
    assert teks == "Ajukan ke prodi.\n\nGunakan formulir cuti." and sumber == ["https://x.ac.id/cuti"] and "7 Des 2026" in catatan


def test_intent_tanpa_respons_dilewati(tmp_path):
    p = _tulis(tmp_path, {"krs": {"contoh": ["x"]}, "ukt": {"respons": "  "}, "ok": {"respons": "Isi."}})
    assert set(load_intents(p)) == {"ok"}


def test_intent_tidak_ada():
    assert jawaban_intent({}, "krs") is None


def test_format_data_engineer_dan_respons_kosong(tmp_path):
    p = _tulis(tmp_path, {"intents": {
        "krs": {"patterns": ["cara isi krs"], "responses": ["KRS diisi di portal."]},
        "khs": {"patterns": ["khs cek dmn"], "responses": []},
    }})
    d = load_intents(p)
    assert set(d) == {"krs"} and jawaban_intent(d, "krs")[0] == "KRS diisi di portal."


def test_berkas_dengan_bom_terbaca(tmp_path):
    p = tmp_path / "intents.json"
    p.write_bytes(b"\xef\xbb\xbf" + json.dumps({"intents": {"krs": {"patterns": ["x"], "responses": ["Isi."]}}}).encode("utf-8"))
    assert set(load_intents(str(p))) == {"krs"}
