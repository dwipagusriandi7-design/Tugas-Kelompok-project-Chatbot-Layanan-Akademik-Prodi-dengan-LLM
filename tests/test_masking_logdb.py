import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # sama seperti test_pipeline.py, agar `pytest` biasa juga menemukan paket backend

import sqlite3

from backend.log_db import init_db, log_chat, purge_old
from backend.masking import MASK, mask


def test_nim_10_digit_skenario_4():
    assert mask("nilai saya 2310001234 belum keluar") == f"nilai saya {MASK} belum keluar"


def test_nim_8_digit_unp():
    assert mask("NIM saya 25343041") == f"NIM saya {MASK}"


def test_hp_dan_email():
    assert MASK in mask("hubungi 081234567890") and "0812" not in mask("hubungi 081234567890")
    assert "@" not in mask("email saya budi@gmail.com")


def test_angka_biasa_tidak_tersamar():
    for s in ["angkatan 2025", "krs semester 5 maksimal 24 sks", "ukt golongan 3"]:
        assert mask(s) == s


def test_teks_kosong():
    assert mask("") == ""


def test_log_tanpa_pesan_bawaan(tmp_path):
    db = str(tmp_path / "t.db")
    init_db(db)
    log_chat("krs", 0.8, "faq", pesan="nim 2310001234", path=db, simpan_pesan=False)
    row = sqlite3.connect(db).execute("SELECT intent, skor, route, pesan_masked FROM chat_log").fetchone()
    assert row == ("krs", 0.8, "faq", None)


def test_log_pesan_dimasking(tmp_path):
    db = str(tmp_path / "t.db")
    init_db(db)
    log_chat("krs", 0.8, "faq", pesan="nim 2310001234 krs?", path=db, simpan_pesan=True)
    pesan = sqlite3.connect(db).execute("SELECT pesan_masked FROM chat_log").fetchone()[0]
    assert "2310001234" not in pesan and MASK in pesan


def test_retensi_menghapus_data_lama(tmp_path):
    db = str(tmp_path / "t.db")
    init_db(db)
    log_chat("krs", 0.8, "faq", path=db)
    con = sqlite3.connect(db)
    con.execute("INSERT INTO chat_log (waktu,intent,skor,route) VALUES ('2020-01-01T00:00:00+00:00','x',0,'')")
    con.commit(); con.close()
    assert purge_old(days=30, path=db) == 1
    assert sqlite3.connect(db).execute("SELECT COUNT(*) FROM chat_log").fetchone()[0] == 1


def test_berkas_log_bisa_dihapus_setelah_dipakai(tmp_path):
    # Windows menolak menghapus berkas yang masih dibuka; koneksi harus sudah ditutup
    import os
    db = str(tmp_path / "t.db")
    init_db(db)
    log_chat("krs", 0.8, "faq", pesan="halo", path=db, simpan_pesan=True)
    purge_old(days=30, path=db)
    os.remove(db)
    assert not os.path.exists(db)
