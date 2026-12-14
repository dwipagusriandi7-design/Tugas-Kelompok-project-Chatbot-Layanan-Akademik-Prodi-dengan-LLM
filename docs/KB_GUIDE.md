# Panduan Mengisi Knowledge Base (untuk Modul 1)

## 1. FAQ terverifikasi: `data/faq.json`
Dipakai Lapisan 1 (jawaban cepat tanpa LLM). Satu entri = satu pertanyaan umum.

| Field | Wajib | Keterangan |
|---|---|---|
| `id` | ya | unik, mis. `krs-cara` |
| `question` | ya | pertanyaan utama, bahasa mahasiswa |
| `variants` | disarankan | 3-5 cara lain menanyakan hal yang sama (inilah yang menaikkan akurasi TF-IDF) |
| `answer` | ya | salin dari dokumen resmi, jangan diparafrase dari ingatan |
| `source` | ya | nama dokumen + halaman |
| `status` | ya | `verified` hanya setelah dicek orang yang berwenang; selain itu tidak dipakai |
| `verified_by`, `verified_at` | disarankan | jejak verifikasi untuk laporan |

### Data bertingkat: Departemen → Prodi → Angkatan → Mata kuliah
Untuk informasi yang berbeda per prodi/angkatan (mis. mata kuliah semester ini), beri entri dua field tambahan:
`"prodi": "Informatika"` (pilihan: Informatika, PTI, PTE, TRSE) dan `"angkatan": 2025`. Entri tanpa field itu dianggap umum.
Perilaku sistem:
- Pertanyaan yang menyebut prodi/angkatan hanya dicocokkan dengan entri yang cakupannya sama.
- Pertanyaan yang **tidak** menyebutnya padahal jawabannya berbeda-beda dijawab dengan permintaan klarifikasi.
- Angkatan yang disebut eksplisit ("angkatan 2023") tetapi tidak ada di data ditolak, bukan dijawab dengan angkatan lain.
- Nama lengkap prodi dikenali ("Pendidikan Teknik Informatika" = PTI). Singkatan lain ditambahkan di `backend/facets.py`.

Entri yang `status`-nya bukan `verified`, atau jawabannya masih `[ISI ...]`, otomatis dilewati.

## 2. Dokumen resmi: `data/dokumen/` (PDF sebagai sumber RAG)
Dipakai Lapisan 2 (RAG). Agar retrieval bagus:
- Letakkan PDF resmi yang bisa diseleksi teksnya di `data/dokumen/`. PDF scan harus melalui OCR terlebih dahulu.
- Jika PDF punya cakupan khusus, letakkan sidecar dengan nama yang sama, mis. `data_kurikulum.meta.json` untuk `data_kurikulum.pdf`:
  ```json
  {"prodi": "Informatika", "angkatan": 2025}
  ```
- PDF diindeks per halaman dan dipotong menjadi chunk. Nomor halaman disimpan sebagai sumber jawaban.
- Nama topik pada nama file (mis. `data_kurikulum.pdf`) ikut membantu memilih dokumen yang sesuai dengan pertanyaan.
- Pertanyaan daftar mata kuliah akan memprioritaskan potongan tabel kurikulum yang berisi baris mata kuliah.
- Markdown/TXT masih didukung untuk korpus lama dan folder demo. Jika ada PDF dengan nama dasar yang sama, hanya PDF yang diindeks agar isinya tidak rangkap.
- Satu topik per bagian, beri **heading** yang jelas (`## Syarat Seminar Proposal`). Heading ikut diindeks dan ikut dikutip.
- Tulis istilah lengkap sekaligus singkatannya: "Kartu Rencana Studi (KRS)".
- Pakai satu istilah baku untuk satu konsep; tambahkan padanannya di `EXPANSIONS` (`backend/preprocess.py`).
- Untuk tabel PDF, gunakan tabel sederhana dengan teks yang dapat diseleksi; tabel hasil scan atau tata letak kompleks sulit diekstrak.
- Dokumen Markdown bisa memakai front matter `prodi` dan `angkatan`; untuk PDF gunakan sidecar JSON seperti di atas. Dokumen tanpa metadata cakupan berlaku untuk semua prodi/angkatan.
- File berawalan `contoh` atau `_` tidak diindeks. Teks yang mengandung `[Isi ...]` dibuang.

Dokumen yang saat ini disediakan sebagai PDF dibuat dari transkripsi Markdown di folder yang sama. Jika memperbarui informasi, perbarui PDF yang diindeks dan transkripsi Markdown secara bersamaan agar keduanya tetap konsisten.

## 3. Cek hasilnya
```
python -m backend.ingest          # data asli
python -m backend.ingest --demo   # data demo
```
