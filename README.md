# Chatbot Layanan Akademik Prodi

Chatbot hybrid dengan dua lapisan. Backend Flask, frontend HTML/CSS/JavaScript, Google Gemini API.

```
Pertanyaan -> [Facets]    deteksi prodi/angkatan: ambigu -> minta klarifikasi, tidak tersedia -> ditolak
           -> [Lapisan 1] FAQ terverifikasi (TF-IDF + cosine, threshold + cakupan kata) -> jawaban langsung, LLM tidak dipanggil
           -> [Guard]     retrieval dokumen di bawah threshold -> pesan "informasi tidak ditemukan", LLM tidak dipanggil
           -> [Lapisan 2] RAG terbatas: LLM merangkum HANYA dari kutipan berlabel [S1], [S2]...
           -> [Validator] jawaban tanpa rujukan sah / "TIDAK_DITEMUKAN" ditolak
```
LLM bukan rule-based, tetapi dijalankan dalam pagar rule-based (router, guard, validator) di `backend/pipeline.py`.

## Peta repository
```
chatbot-akademik/
├── README.md              <- mulai dari sini
├── requirements.txt       dependensi Python
├── .env.example           contoh konfigurasi (salin ke .env, JANGAN upload .env)
├── .gitignore
│
├── backend/               KODE server (tidak berisi data)
│   ├── main.py            API Flask + pemanggilan Gemini
│   ├── masking.py         masking NIM, nomor HP, email
│   ├── log_db.py          log SQLite + retensi
│   ├── intents.py         pemuat data/intents.json
│   ├── pipeline.py        router, guard, prompt terbatas, validator   (inti Modul 3)
│   ├── gemini_rest.py     pemanggil Gemini lewat REST (retry, timeout)
│   ├── knowledge_base.py  memuat FAQ + dokumen, chunking, indeks TF-IDF
│   ├── preprocess.py      stopword, stemming, padanan istilah
│   ├── facets.py          pengenal prodi dan angkatan (data bertingkat)
│   ├── config.py          threshold dan pengaturan
│   └── ingest.py          pemeriksa isi knowledge base
│
├── frontend/              antarmuka chat (HTML, CSS, JS)
│
├── data/                  KNOWLEDGE BASE ASLI prodi (isi oleh Modul 1)
│   ├── faq.json
│   ├── dokumen/           dokumen resmi PDF/MD/TXT
│   └── eval_questions.json
│
├── demo/                  KNOWLEDGE BASE DUMMY (fiktif, untuk demo & uji)
│   ├── faq.json
│   ├── dokumen/
│   └── eval_questions.json
│
├── tests/
│   ├── test_pipeline.py   uji pagar LLM tanpa API key
│   ├── test_app.py        enam skenario uji aplikasi + sambungan klasifier
│   ├── test_masking_logdb.py  uji masking dan log SQLite
│   ├── test_intents.py    uji pemuat intents.json
│   └── run_eval.py        tabel uji coba routing
│
└── docs/
    ├── KB_GUIDE.md        cara mengisi knowledge base
    ├── DEMO_SCRIPT.md     skenario demo
    ├── PERUBAHAN.md       daftar perubahan dari versi awal + deskripsi Pull Request
    └── GITHUB.md          panduan upload + checklist
```

### Apa yang di-upload ke GitHub?
| Item | Upload? | Catatan |
|---|---|---|
| `README.md`, `requirements.txt`, `.gitignore`, `.env.example` | Ya | |
| `backend/`, `frontend/`, `tests/`, `docs/` | Ya | |
| `demo/` | Ya | data fiktif, setiap jawaban bertanda `[DATA DEMO]` |
| `data/` | Ya, bila boleh publik | pastikan tidak ada data pribadi atau dokumen terbatas |
| **`.env`** | **JANGAN** | berisi API key |
| `.venv/`, `__pycache__/`, `*.joblib` | **JANGAN** | sudah diabaikan `.gitignore` |

Detail dan perintah git: `docs/GITHUB.md`.

## Pembagian modul
| Modul | Fokus | File utama | Penanggung jawab |
|---|---|---|---|
| 1. Dataset & Knowledge Base | Pengumpulan dan pembersihan data | `data/`, `knowledge_base.py`, `preprocess.py` | [nama] |
| 2. Mesin TF-IDF | Pencocokan FAQ, threshold | `knowledge_base.py`, `config.py` | [nama] |
| 3. Integrasi LLM & RAG | Prompt terbatas, guard, validator | `pipeline.py`, `main.py` | [nama] |
| 4. Backend & Antarmuka | API dan tampilan chat | `main.py`, `frontend/` | [nama] |

Alur kerja tim: satu branch per modul (`modul-1-kb`, `modul-2-tfidf`, ...), digabung ke `main` lewat pull request.

## Persyaratan
- Python 3.10+
- Git
- API key Gemini dari Google AI Studio (opsional untuk mencoba mode demo)

## Instalasi (Windows PowerShell)
```powershell
git clone https://github.com/USERNAME/chatbot-akademik-prodi.git
cd chatbot-akademik-prodi

py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

Copy-Item .env.example .env
notepad .env
```
Isi `GEMINI_API_KEY` pada `.env`. Jangan pernah mengunggah `.env` ke GitHub.

## Menjalankan
**Mode demo** (data fiktif, langsung bisa dicoba):
```powershell
$env:KB_MODE="demo"
python -m backend.main
```
**Mode asli** (data resmi di `data/`): jalankan tanpa baris `KB_MODE`.

Server: `http://127.0.0.1:8000`, status: `/api/health`
(menampilkan `kb_mode`, jumlah FAQ dan chunk). Respons `/chat` (alias `/api/chat`) memuat `answer`, `sources`, `route`, `intent`, `score`, `catatan`; lihat bagian Aplikasi chat.
Tanpa `GEMINI_API_KEY`, FAQ tetap berfungsi dan jalur RAG menampilkan kutipan dokumen.

Frontend, di terminal kedua:
```powershell
python -m http.server 5500 --directory frontend
```
Buka `http://127.0.0.1:5500`. Skenario demonstrasi: `docs/DEMO_SCRIPT.md`.

## Aplikasi chat: endpoint, privasi, dan log

### Menjalankan (Flask)
```powershell
$env:KB_MODE="demo"
python -m backend.main
```
Alternatif dengan auto-reload: `python -m flask --app backend.main run --debug --port 8000`.
Frontend: `python -m http.server 5500 --directory frontend` lalu buka `http://127.0.0.1:5500`.

### Endpoint
| Metode dan alamat | Fungsi |
|---|---|
| `POST /chat` (alias `/api/chat`) | kirim pertanyaan, terima jawaban |
| `GET /api/health` | status: `kb_mode`, jumlah FAQ dan chunk, apakah `intent_model` dan `intents.json` termuat |

Permintaan: `{"message": "bagaimana cara mengisi krs"}`

Respons:
```json
{"answer": "...", "sources": ["FAQ krs-cara"], "route": "faq", "intent": "faq", "score": 0.82, "catatan": ""}
```
| Field | Arti |
|---|---|
| `route` | `faq`, `rag`, `extractive`, `clarify`, `refused`, `intent`, atau `rujuk_admin` |
| `intent` | hasil `classify()` bila `backend/intent_model.py` tersedia; bila belum, sama dengan `route` |
| `catatan` | keterangan untuk pengguna, mis. pesan dipotong atau LLM tidak tersedia |

Perilaku penting:
- **JSON tidak valid, `message` bukan teks, atau pesan kosong atau kurang dari 2 karakter** menghasilkan HTTP 400 berisi `{"detail": "..."}`. Badan permintaan lebih dari 64 KB menghasilkan HTTP 413.
- **Pesan lebih dari 2.000 karakter** dipotong, dan `catatan` memberi tahu pengguna.
- **LLM tidak tersedia** (key salah, jaringan mati): chatbot tetap menjawab dari data lokal dan mengisi `catatan`; tidak ada HTTP 502. Percobaan ulang ke Gemini membuat jawaban pada kasus ini bisa terlambat beberapa detik.
- **Kata kunci sensitif** (keuangan pribadi, kesehatan mental, pelecehan; daftar `KATA_SENSITIF` di `backend/main.py`) dijawab dengan arahan ke admin atau layanan konseling. Daftar ini masih draf dan perlu disetujui Ketua/QA.
- **Penyedia LLM:** `LLM_PROVIDER=gemini` (bawaan) atau `groq` (kunci `GROQ_API_KEY`). Keduanya memakai fallback lokal yang sama bila gagal.
- **Model klasifikasi intent:** `backend/intent_model.py` memuat model Model Engineer dari `model_engineer/` (metode `INTENT_METHOD`, bawaan `logreg`). Berkas model `*.joblib` **tidak di-commit** (diabaikan git dan bergantung pada versi scikit-learn), jadi setiap komputer melatihnya sendiri: `python model_engineer/train.py`. Bila model belum dilatih, aplikasi tetap jalan dan `intent` sama dengan `route`; `GET /api/health` menampilkan `intent_model: true/false`. Bila `classify()` gagal saat dipakai, chatbot tetap menjawab dari pipeline.
- **Jawaban dari `intents.json`** (opsional): set `JAWABAN_DARI_INTENT=1`. Format panduan: `{"krs": {"contoh": [...], "respons": "..." atau ["...", "..."], "sumber": "https://...", "diperbarui": "7 Des 2026"}}`; format Data Engineer `{"intents": {"krs": {"patterns": [...], "responses": [...]}}}` juga diterima. `sumber` dan `diperbarui` opsional; intent dengan respons kosong dilewati. Intent `fallback` dijawab dengan arahan ke admin; intent yang tidak ada di berkas jatuh ke pipeline.

### Privasi dan log
- **Masking** (`backend/masking.py`) dijalankan **sebelum** pesan diklasifikasi, dikirim ke LLM, atau disimpan. Yang disamarkan menjadi `********`: deretan 8 sampai 10 digit tanpa spasi (NIM), nomor HP Indonesia (08..., +628..., 628...), dan alamat email.
- **Yang tidak tersamar:** NIM yang ditulis dengan spasi atau tanda hubung, nama orang, dan data pribadi lain dalam kalimat. Karena itu antarmuka meminta pengguna tidak menulis data pribadi.
- **Log** (`data/chat_log.db`, SQLite) menyimpan waktu (UTC), intent, skor, dan route. **Isi pesan tidak disimpan secara bawaan.** Pesan (yang sudah disamarkan) hanya disimpan bila `LOG_SIMPAN_PESAN=1`.
- **Retensi:** baris lebih tua dari `LOG_RETENSI_HARI` (bawaan 30) dihapus **saat server dijalankan**. Server yang menyala terus tidak membersihkan sendiri sampai di-restart.
- **LLM pihak ketiga:** bila `GEMINI_API_KEY` diisi, pesan (yang sudah disamarkan) dikirim ke Google Gemini. Hal ini diberitahukan kepada pengguna di spanduk antarmuka.
- `*.db` diabaikan oleh `.gitignore`; jangan pernah meng-commit file log atau `.env`.

Variabel `.env` tambahan: `LLM_PROVIDER`, `GROQ_API_KEY`, `GROQ_MODEL`, `LOG_DB_PATH`, `LOG_RETENSI_HARI`, `LOG_SIMPAN_PESAN`, `INTENTS_PATH`, `JAWABAN_DARI_INTENT`, `INTENT_METHOD`, `CORS_ORIGINS`, `PORT` (lihat `.env.example`).

Memeriksa isi log:
```powershell
python -c "import sqlite3;[print(r) for r in sqlite3.connect('data/chat_log.db').execute('select waktu,intent,skor,route,pesan_masked from chat_log order by id desc limit 10')]"
```

### Menjalankan tes
```powershell
python -m pytest tests -q
```
Peringatan `DeprecationWarning` dari pustaka Sastrawi bisa diabaikan (`-W ignore::DeprecationWarning`).

### Skenario uji aplikasi
| No | Skenario | Tes di `tests/test_app.py` | Catatan |
|---|---|---|---|
| 1 | Pertanyaan baku | `test_1_pertanyaan_baku` | |
| 2 | Bahasa santai atau typo | `test_2_bahasa_santai` | Baru memeriksa ada jawaban; penilaian intent menunggu n-gram karakter dari Model Engineer |
| 3 | Di luar cakupan | `test_3_di_luar_cakupan` | |
| 4 | Pesan memuat NIM | `test_4_nim_tersamar_di_log`, `test_4b_...` | NIM tidak ada di log; dengan `LOG_SIMPAN_PESAN=1` tampil `********` |
| 5 | Pesan kosong atau 2.000+ karakter | `test_5_...`, `test_5b_...`, `test_5c_...` | HTTP 400, pemotongan, HTTP 413 |
| 6 | API LLM mati | `test_6_llm_mati_fallback_lokal` | Memastikan jalur LLM benar-benar dicoba, lalu fallback lokal menjawab |

### Keterbatasan yang diketahui
- `intent` sementara sama dengan `route` bila model belum dilatih. Nama intent model (`model_engineer/data/intents.json`) harus sama dengan kunci di `data/intents.json` (Data Engineer) agar `JAWABAN_DARI_INTENT=1` berfungsi.
- Pola masking tidak mengenali NIM bertanda baca atau berspasi.
- Tes otomatis memakai LLM tiruan; uji dengan Gemini sungguhan dilakukan manual.
- Server pengembangan Flask tidak untuk produksi.

## Mengisi knowledge base asli
Baca `docs/KB_GUIDE.md`. Ringkasnya: FAQ terverifikasi di `data/faq.json`, dokumen resmi di `data/dokumen/`.
Indeks dibangun otomatis saat server start (tidak ada file indeks yang perlu di-commit). Cek isi KB:
```powershell
python -m backend.ingest
```
Dokumen resmi diletakkan di `data/dokumen/` dalam format PDF yang teksnya bisa diseleksi (PDF hasil scan harus di-OCR dulu).
Cakupan prodi/angkatan per PDF diatur lewat berkas pendamping dengan nama sama, mis. `data_kurikulum.meta.json: {"prodi": "Informatika", "angkatan": 2025}`.
Bila ada PDF dan MD/TXT dengan nama dasar yang sama, hanya PDF yang diindeks (isi tidak rangkap).
Data PDF hanya dipakai pada `KB_MODE=real`. `KB_MODE=demo` memakai korpus fiktif di folder `demo/`.
Pengaturan pencarian (opsional di `.env`): `EXTRACTIVE_THRESHOLD`, `DOC_SOURCE_BOOST`, `DOC_LIST_BOOST`.
Memeriksa hasil pengindeksan: `python -m backend.ingest` (menampilkan berkas yang diindeks, dilewati, dan peringatan).

## Pengujian
```powershell
python -m pytest tests -q                  # uji pagar Modul 3 (tanpa API key)
python tests/run_eval.py --demo            # tabel uji routing dengan data demo
python tests/run_eval.py                   # data asli: isi data/eval_questions.json
python tests/run_eval.py --demo --with-llm # termasuk panggilan Gemini (butuh API key)
```
Menyimpan hasil untuk laporan (Markdown dan CSV, UTF-8; folder dibuat otomatis):
```powershell
python tests/run_eval.py --demo --with-llm --jeda 1 --out docs/hasil_uji/uji_demo_llm.md --csv docs/hasil_uji/uji_demo_llm.csv
python tests/run_eval.py --demo --out docs/hasil_uji/uji_demo_tanpa_llm.md   # tanpa API key
```
`--jeda 1` memberi jeda 1 detik antar panggilan Gemini agar tidak kena batas kuota. Bila satu pertanyaan error,
proses tetap lanjut dan hasil lainnya tetap tersimpan. File `.md` memuat tanggal, model, ambang, tabel, dan cuplikan jawaban;
file `.csv` bisa dibuka di Excel.
Threshold (`FAQ_THRESHOLD`, `DOC_THRESHOLD`, `EXTRACTIVE_THRESHOLD`, `FAQ_MIN_COVERAGE`) adalah nilai awal.
Kalibrasi dengan data prodi asli sebelum dilaporkan sebagai hasil akhir.

Uji tambahan (set independen, 34 pertanyaan) untuk evaluasi Modul 7:
```powershell
python tests/run_eval.py --demo --questions demo/eval_questions_heldout.json --out docs/hasil_uji/uji_tambahan.md --csv docs/hasil_uji/uji_tambahan.csv
python tests/run_eval.py --demo --with-llm --jeda 1 --questions demo/eval_questions_heldout.json --out docs/hasil_uji/uji_tambahan_llm.md --csv docs/hasil_uji/uji_tambahan_llm.csv
```
`demo/eval_questions_heldout.json` disusun setelah ambang ditetapkan dan **tidak boleh dipakai untuk menyetel ambang**. Bila dipakai menyetel, set ini menjadi in-sample dan perlu diganti dengan set baru.
```powershell
$env:KB_MODE="demo"
python -m uvicorn backend.main:app --reload
```
**Mode asli** (data resmi di `data/`): jalankan tanpa baris `KB_MODE`.

Server: `http://127.0.0.1:8000`, dokumentasi API: `http://127.0.0.1:8000/docs`, status: `/api/health`
(menampilkan `kb_mode`, jumlah FAQ dan chunk). Respons `/api/chat` memuat `route` (faq / rag / extractive / clarify / refused) dan `score`.
Tanpa `GEMINI_API_KEY`, FAQ tetap berfungsi dan jalur RAG menampilkan kutipan dokumen.

Frontend, di terminal kedua:
```powershell
python -m http.server 5500 --directory frontend
```
Buka `http://127.0.0.1:5500`. Skenario demonstrasi: `docs/DEMO_SCRIPT.md`.

## Mengisi knowledge base asli
Baca `docs/KB_GUIDE.md`. Ringkasnya: FAQ terverifikasi di `data/faq.json`, dokumen resmi di `data/dokumen/`.
Indeks dibangun otomatis saat server start (tidak ada file indeks yang perlu di-commit). Cek isi KB:
```powershell
python -m backend.ingest
```
Dokumen resmi diletakkan di `data/dokumen/` dalam format PDF yang teksnya bisa diseleksi (PDF hasil scan harus di-OCR dulu).
Cakupan prodi/angkatan per PDF diatur lewat berkas pendamping dengan nama sama, mis. `data_kurikulum.meta.json: {"prodi": "Informatika", "angkatan": 2025}`.
Bila ada PDF dan MD/TXT dengan nama dasar yang sama, hanya PDF yang diindeks (isi tidak rangkap).
Data PDF hanya dipakai pada `KB_MODE=real`. `KB_MODE=demo` memakai korpus fiktif di folder demo/.
Pengaturan pencarian (opsional di .env): `EXTRACTIVE_THRESHOLD`, `DOC_SOURCE_BOOST`, `DOC_LIST_BOOST`.
Memeriksa hasil pengindeksan: 
```powershell
python -m backend.ingest "(menampilkan berkas yang diindeks, dilewati, dan peringatan)".
```

## Pengujian
```powershell
python -m pytest tests -q                  # uji pagar Modul 3 (tanpa API key)
python tests/run_eval.py --demo            # tabel uji routing dengan data demo
python tests/run_eval.py                   # data asli: isi data/eval_questions.json
python tests/run_eval.py --demo --with-llm # termasuk panggilan Gemini (butuh API key)
```
Menyimpan hasil untuk laporan (Markdown dan CSV, UTF-8; folder dibuat otomatis):
```powershell
python tests/run_eval.py --demo --with-llm --jeda 1 --out docs/hasil_uji/uji_demo_llm.md --csv docs/hasil_uji/uji_demo_llm.csv
python tests/run_eval.py --demo --out docs/hasil_uji/uji_demo_tanpa_llm.md   # tanpa API key
```
`--jeda 1` memberi jeda 1 detik antar panggilan Gemini agar tidak kena batas kuota. Bila satu pertanyaan error,
proses tetap lanjut dan hasil lainnya tetap tersimpan. File `.md` memuat tanggal, model, ambang, tabel, dan cuplikan jawaban;
file `.csv` bisa dibuka di Excel.
Threshold (`FAQ_THRESHOLD`, `DOC_THRESHOLD`, `EXTRACTIVE_THRESHOLD`, `FAQ_MIN_COVERAGE`) adalah nilai awal.
Kalibrasi dengan data prodi asli sebelum dilaporkan sebagai hasil akhir.

## Catatan keamanan dan kualitas
- API key hanya disimpan di `.env`.
- Jangan masukkan data pribadi mahasiswa atau data akademik terbatas ke knowledge base publik.
- Data di `demo/` dan `data/dokumen/CONTOH_*` bukan kebijakan resmi kampus.
- Pertanyaan yang kata-katanya mirip dokumen tetapi jawabannya tidak ada (mis. biaya UKT saat dokumen hanya membahas
  semester) hanya bisa ditolak di tahap LLM + validator. Uji dengan `--with-llm`.
- TF-IDF mencocokkan kata. Istilah berbeda yang bermakna sama harus ditambahkan ke `EXPANSIONS` di `backend/preprocess.py`.
- Jawaban chatbot perlu diverifikasi dan dokumen harus selalu diperbarui.
