"""Masking data pribadi sebelum pesan diproses, dikirim ke LLM, atau disimpan ke log.

Aturan (panduan Kelompok 3, skenario uji 4): NIM diganti ********.
Catatan: regex panduan menyebut 10 digit, tetapi NIM UNP bisa 8 digit (mis. 25343041),
jadi pola dibuat 8-10 digit. Konsekuensi: angka 8-10 digit lain (mis. tanggal 07122026)
juga tersamar. Untuk chatbot layanan akademik ini risikonya kecil dan lebih aman.
"""
import re

MASK = "********"

# Nomor HP Indonesia: 08xx..., +628xx..., 628xx... (10-13 digit total)
_PHONE = re.compile(r"(?<!\d)(?:\+?62|0)8\d{8,11}(?!\d)")
# NIM: 8-10 digit berdiri sendiri (tidak bagian dari angka yang lebih panjang)
_NIM = re.compile(r"(?<!\d)\d{8,10}(?!\d)")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def mask(text: str) -> str:
    """Kembalikan teks dengan NIM, nomor HP, dan email diganti ********."""
    if not text:
        return text
    text = _EMAIL.sub(MASK, text)
    text = _PHONE.sub(MASK, text)   # HP dulu, supaya tidak terpotong oleh pola NIM
    text = _NIM.sub(MASK, text)
    return text
