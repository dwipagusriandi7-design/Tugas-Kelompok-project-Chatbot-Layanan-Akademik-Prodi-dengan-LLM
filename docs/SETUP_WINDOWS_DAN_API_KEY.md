# Setup Windows dan API Key Gemini

1. Install Python 3.10 atau lebih baru.
2. Buka PowerShell di folder utama proyek (folder yang berisi `backend`, `frontend`, dan `requirements.txt`).
3. Buat dan aktifkan virtual environment:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Jika aktivasi diblokir untuk sesi PowerShell saat ini:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

4. Pasang dependensi:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

5. Buat konfigurasi lokal dan isi API key:

```powershell
Copy-Item .env.example .env
notepad .env
```

Ganti `MASUKKAN_API_KEY_GEMINI_DI_SINI` dengan kunci dari Google AI Studio. Jangan menambahkan tanda kutip. Jangan membagikan `.env`.

6. Jalankan backend:

```powershell
python -m uvicorn backend.main:app --reload
```

7. Jalankan frontend di terminal PowerShell kedua:

```powershell
python -m http.server 5500 --directory frontend
```

Buka `http://127.0.0.1:5500`. Status backend: `http://127.0.0.1:8000/api/health`. Dokumentasi API: `http://127.0.0.1:8000/docs`.

## Catatan
- Tanpa API key, jalur FAQ masih bisa berjalan dan jalur dokumen dapat menampilkan kutipan secara ekstraktif; jawaban Gemini untuk RAG tidak aktif.
- `KB_MODE=demo` menggunakan data contoh. Jangan menganggap data demo sebagai kebijakan resmi prodi.
- Jika muncul 401/403, periksa key dan akses API; jika 429, periksa kuota/batas penggunaan.
- Jangan pernah commit `.env`. Jika key terlanjur terunggah, segera cabut/revoke key tersebut dan buat yang baru. Pembuatan key: https://aistudio.google.com/app/apikey.
