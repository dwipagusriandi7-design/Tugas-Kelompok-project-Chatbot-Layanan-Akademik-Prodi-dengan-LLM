"""Log percakapan ke SQLite dengan prinsip minimal data.

Yang disimpan: waktu (UTC), intent, skor, route. Isi pesan TIDAK disimpan secara bawaan;
aktifkan dengan LOG_SIMPAN_PESAN=1 hanya jika perlu analisis kesalahan (pesan akan
di-masking lagi di sini sebagai lapis kedua). Data lebih tua dari LOG_RETENSI_HARI dihapus.
"""
import logging
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone

from .masking import mask

log = logging.getLogger("chatbot.logdb")

DB_PATH = os.getenv("LOG_DB_PATH", "data/chat_log.db")
RETENSI_HARI = int(os.getenv("LOG_RETENSI_HARI", "30"))
SIMPAN_PESAN = os.getenv("LOG_SIMPAN_PESAN", "0") == "1"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS chat_log (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    waktu        TEXT NOT NULL,
    intent       TEXT NOT NULL,
    skor         REAL NOT NULL,
    route        TEXT NOT NULL DEFAULT '',
    pesan_masked TEXT
)
"""


def _connect(path: str | None = None) -> sqlite3.Connection:
    path = path or DB_PATH
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    return sqlite3.connect(path, timeout=5)


def init_db(path: str | None = None) -> None:
    with closing(_connect(path)) as con, con:
        con.execute(_SCHEMA)
    purge_old(path=path)


def log_chat(intent: str, skor: float, route: str = "", pesan: str | None = None,
             path: str | None = None, simpan_pesan: bool | None = None) -> None:
    """Simpan satu baris log. Tidak pernah melempar galat ke pemanggil."""
    simpan = SIMPAN_PESAN if simpan_pesan is None else simpan_pesan
    isi = mask(pesan) if (simpan and pesan) else None
    try:
        with closing(_connect(path)) as con, con:
            con.execute(_SCHEMA)
            con.execute(
                "INSERT INTO chat_log (waktu, intent, skor, route, pesan_masked) VALUES (?,?,?,?,?)",
                (datetime.now(timezone.utc).isoformat(timespec="seconds"),
                 intent or "", float(skor), route or "", isi),
            )
    except sqlite3.Error as exc:  # log gagal tidak boleh membuat chatbot gagal
        log.warning("gagal menulis log: %s", exc)


def purge_old(days: int | None = None, path: str | None = None) -> int:
    """Hapus baris lebih tua dari `days` hari; kembalikan jumlah baris terhapus."""
    days = RETENSI_HARI if days is None else days
    batas = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="seconds")
    try:
        with closing(_connect(path)) as con, con:
            con.execute(_SCHEMA)
            return con.execute("DELETE FROM chat_log WHERE waktu < ?", (batas,)).rowcount
    except sqlite3.Error as exc:
        log.warning("gagal purge log: %s", exc)
        return 0
