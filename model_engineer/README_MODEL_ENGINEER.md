# Modul Model Engineer – Kelompok 3

Modul ini ditambahkan di samping proyek awal (FastAPI + RAG + LLM). Modul ini memenuhi eksperimen klasifikasi intent yang diminta panduan Kelompok 3.

## Isi
- `data/intents.json`: 14 intent, masing-masing 8 contoh kalimat (DATA LATIH AWAL/CONTOH).
- `data/uji.csv`: lebih dari 60 kalimat uji contoh, termasuk 12+ fallback.
- `preprocessing.py`: normalisasi singkatan/typo umum.
- `train.py`: split data latih menjadi train/validasi, latih TF-IDF + char n-gram dan Logistic Regression, kalibrasi threshold pada validasi.
- `evaluate.py`: bandingkan baseline, rule-based, TF-IDF cosine, dan TF-IDF Logistic Regression pada uji.csv.
- `predict.py`: fungsi prediksi yang dapat dipanggil aplikasi.
- `chat_test.py`: uji manual melalui terminal.

## Instalasi (dari folder utama repository)
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```
Jika PowerShell menolak aktivasi:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## Menjalankan modul
Jalankan perintah dari folder utama proyek:
```powershell
python model_engineer/train.py
python model_engineer/evaluate.py
python model_engineer/chat_test.py
```
Hasil evaluasi muncul di terminal dan tersimpan di `model_engineer/results/`. Model tersimpan di `model_engineer/artifacts/model_bundle.joblib`.

## Pemanggilan dari backend
Setelah training, backend Python dapat memanggil:
```python
from model_engineer.predict import predict_intent
hasil = predict_intent("min krs blm di acc", method="logreg")
print(hasil)
# contoh struktur: {'intent': 'krs', 'score': 0.8, 'method': 'logreg'}
```
Untuk integrasi ke FastAPI, endpoint dapat memanggil `predict_intent(payload.message)`. Jangan mengganti endpoint RAG lama sebelum tim menyepakati integrasi.

## PENTING: validitas data
Data di folder ini adalah contoh sintetis agar program dapat langsung dijalankan dan alurnya bisa didemonstrasikan. Panduan proyek meminta kalimat uji dikumpulkan dari minimal 10 mahasiswa, sedikitnya 60 kalimat, dan tidak boleh sama dengan data latih. Ganti/tambah `uji.csv` dengan data nyata yang dikumpulkan QA; jangan melaporkan hasil contoh sintetis sebagai hasil penelitian final. Verifikasi jawaban chatbot dengan sumber resmi prodi. Jangan memasukkan NIM, nomor telepon, atau data pribadi ke dataset.

## Catatan metode
- Baseline selalu memprediksi `fallback`.
- Rule-Based memakai aturan kata kunci.
- TF-IDF cosine menggunakan character n-gram (`char_wb`) sebagai perbaikan untuk typo.
- Logistic Regression juga memakai TF-IDF character n-gram.
- Threshold dipilih dari validation split data latih, bukan dari data uji akhir.
- Nilai metrik bisa berubah setelah data diganti atau ditambah.


## Pembaruan evaluasi lengkap

File tambahan/perubahan:
- `data/validasi.csv`: contoh fallback untuk kalibrasi threshold. Baris saat ini adalah data contoh/sintetis; ganti dengan kalimat validasi yang dikumpulkan terpisah dari `uji.csv`. Jangan gunakan data uji akhir untuk memilih threshold.
- `data/intent_tambahan.json`: tempat menambahkan contoh baru pada intent yang lemah setelah melihat `results/intent_lemah.csv`. Format: `{ "nama_intent": ["contoh kalimat 1", "contoh kalimat 2"] }`.
- `preprocessing.py`: normalisasi singkatan akademik dan bahasa santai.
- `train.py`: melatih pembanding word n-gram dan model char_wb, lalu memilih threshold dengan data validasi termasuk fallback.
- `evaluate.py`: menghasilkan Macro F1, precision/recall tiap intent, precision fallback, confusion matrix, analisis kalimat salah, intent lemah, dan tabel sebelum-sesudah.

Jalankan dari folder `model_engineer`:
```powershell
py train.py
py evaluate.py
```

Setelah melihat `intent_lemah.csv`, tambahkan contoh relevan yang benar-benar ditulis/diverifikasi tim ke `intent_tambahan.json`, lalu jalankan ulang `py train.py` dan `py evaluate.py`. Jangan mengarang data sebagai hasil pengumpulan mahasiswa.
