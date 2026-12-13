# Panduan Data Model Engineer — Wajib Dibaca

## Status dataset dalam paket

- `data/intents.json`: 14 intent, masing-masing memiliki minimal 8 contoh awal.
- `data/intent_tambahan.json`: contoh tambahan untuk beberapa intent. Periksa relevansi dan validitasnya bersama Data Engineer.
- `data/uji.csv`: 68 baris **data contoh/sintetis untuk demonstrasi kode**, bukan bukti pengumpulan dari mahasiswa.
- `data/validasi.csv`: 12 contoh fallback **data contoh/sintetis** untuk mendemonstrasikan pemilihan threshold.
- `data/uji_template.csv`: template pengumpulan data uji baru.
- `data/validasi_template.csv`: template pengumpulan data validasi baru.

Jangan menyebut metrik dari data contoh sebagai hasil evaluasi final.

## Pengumpulan data uji sesuai panduan proyek

1. Minta QA & Ethics mengumpulkan sedikitnya 60 kalimat dari minimal 10 mahasiswa yang berbeda dari penulis data latih.
2. Sertakan sedikitnya 12 pertanyaan di luar cakupan dengan label `fallback`.
3. Label intent harus disepakati Data Engineer/QA. Jangan menebak label; klarifikasi kalimat ambigu.
4. Jangan masukkan nama, NIM, nomor telepon, email pribadi, atau data sensitif. `kode_responden` gunakan kode anonim seperti R01–R10.
5. Pastikan kalimat uji tidak disalin dari `intents.json` atau `intent_tambahan.json`.
6. Setelah data terkumpul, salin baris yang sudah disepakati dari `uji_template.csv` ke `data/uji.csv`. Kolom tambahan `kode_responden` boleh tetap ada; evaluator hanya membaca `kalimat` dan `intent`.
7. Simpan bukti proses pengumpulan secara terpisah sesuai arahan dosen; jangan unggah informasi identitas responden ke repository publik.

## Validasi threshold

`data/validasi.csv` digunakan untuk memilih threshold dan harus terpisah dari `uji.csv`. Ganti contoh sintetis dengan data validasi yang dikumpulkan/ditetapkan khusus untuk validasi. Minimal 12 contoh fallback disarankan untuk menjaga jalur penolakan tetap terukur. Jangan pernah memakai `uji.csv` untuk memilih threshold.

Untuk mengganti file: gunakan `validasi_template.csv`, isi label `fallback` untuk pertanyaan di luar cakupan, lalu simpan sebagai `validasi.csv`. Data intent yang dikenal berasal dari split validasi internal data latih pada `train.py`.

## Menjalankan ulang

Dari folder utama proyek:

```powershell
python model_engineer/train.py
python model_engineer/evaluate.py
```

Hasil berada di `model_engineer/results/`. Evaluasi final baru sah dilaporkan setelah `uji.csv` diganti dengan data independen sesuai panduan dan seluruh label diperiksa.
