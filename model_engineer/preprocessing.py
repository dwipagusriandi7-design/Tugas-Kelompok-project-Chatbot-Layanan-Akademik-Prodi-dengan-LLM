"""Normalisasi teks untuk klasifikasi intent chatbot akademik."""
import re

# Normalisasi dilakukan pada token utuh agar singkatan tidak mengubah bagian kata lain.
KAMUS = {
    "blm": "belum", "gmn": "bagaimana", "gmna": "bagaimana",
    "gimana": "bagaimana", "dmn": "di mana", "dimana": "di mana",
    "kpn": "kapan", "min": "admin", "acc": "disetujui",
    "disetujuin": "disetujui", "smpro": "seminar proposal",
    "sempro": "seminar proposal", "ta": "tugas akhir",
    "krs": "kartu rencana studi", "khs": "kartu hasil studi",
    "ukt": "uang kuliah tunggal", "pa": "pembimbing akademik",
    "pkl": "praktik kerja lapangan", "matkul": "mata kuliah",
    "mk": "mata kuliah", "makasih": "terima kasih",
    "makasi": "terima kasih", "thx": "terima kasih",
    "thanks": "terima kasih", "tdk": "tidak", "gak": "tidak",
    "ga": "tidak", "nggak": "tidak", "udh": "sudah",
    "sdh": "sudah", "blm": "belum", "bsk": "besok",
}

def normalize_basic(text: str) -> str:
    """Pembersihan dasar tanpa ekspansi singkatan; dipakai sebagai pembanding awal."""
    text = str(text).lower().strip()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()

def normalize(text: str) -> str:
    """Pembersihan + normalisasi singkatan akademik dan bahasa santai."""
    tokens = normalize_basic(text).split()
    normalized = []
    for token in tokens:
        normalized.extend(KAMUS.get(token, token).split())
    return re.sub(r"\s+", " ", " ".join(normalized)).strip()
