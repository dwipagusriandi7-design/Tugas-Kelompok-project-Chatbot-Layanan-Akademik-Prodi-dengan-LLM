# DOKUMENTASI TUGAS DATA ENGINEER
## Proyek Chatbot Layanan Akademik Program Studi Informatika (S1) Universitas Negeri Padang

### 1. Pendahuluan

Data Engineer bertanggung jawab dalam menyiapkan, mengelola, memproses, dan mengevaluasi data yang digunakan sebagai basis pengetahuan chatbot. Data yang dikelola difokuskan pada informasi akademik Program Studi Informatika (S1), Universitas Negeri Padang.

Sistem menggunakan pendekatan Retrieval-Augmented Generation (RAG), yaitu mengambil informasi relevan dari dokumen lokal sebelum menghasilkan jawaban menggunakan Large Language Model (LLM).

### 2. Ruang Lingkup Pekerjaan

Pekerjaan Data Engineer meliputi:

1. Pengumpulan dan pengelolaan dokumen akademik.
2. Pemrosesan dokumen menjadi potongan teks (*chunking*).
3. Pengelolaan basis pengetahuan dan indeks TF-IDF.
4. Perbaikan proses pengambilan informasi (*retrieval*).
5. Evaluasi hasil retrieval dan jawaban LLM.
6. Penyusunan dokumentasi hasil pengujian.

### 3. Pengelolaan Basis Pengetahuan

Basis pengetahuan menggunakan dokumen Markdown yang disimpan dalam direktori `data/`.

Dokumen yang dikelola terdiri dari:

1. `informasi_prodi.md`
2. `data_dosen.md`
3. `data_kurikulum.md`
4. `data_kalender_akademik.md`
5. `data_krs_khs_nilai.md`
6. `data_praktikum.md`
7. `data_magang.md`
8. `data_tugas_akhir.md`
9. `data_administrasi.md`

Seluruh dokumen difokuskan pada Program Studi Informatika (S1) UNP. Informasi yang belum terverifikasi tidak boleh diperlakukan sebagai ketentuan resmi.

### 4. Perbaikan Chunking

Chunking merupakan proses membagi dokumen menjadi bagian-bagian kecil agar informasi dapat diindeks dan ditemukan oleh sistem retrieval.

Perbaikan yang dilakukan:

- Mempertahankan struktur paragraf dan bagian dokumen.
- Mempertahankan isi tabel Markdown agar informasi tidak terpisah dari konteksnya.
- Mengulang bagian header tabel pada potongan tabel berikutnya agar hubungan antara kolom dan isi tetap jelas.
- Menggabungkan potongan teks sesuai batas karakter yang ditentukan.
- Memastikan informasi penting seperti nama kegiatan, tanggal, dan jumlah SKS tetap terbaca.

Hasil pemeriksaan menunjukkan bahwa tabel Kalender Akademik UNP Tahun Akademik 2025/2026 berhasil diproses menjadi beberapa chunk tanpa menghilangkan struktur utama tabel.

### 5. Perbaikan Retrieval

Retrieval menggunakan metode TF-IDF untuk menghitung tingkat relevansi antara pertanyaan pengguna dan potongan dokumen.

Perbaikan yang dilakukan:

1. Meningkatkan jumlah kandidat dokumen yang dapat diambil (*TOP_K*) dari 8 menjadi 12.
2. Mempertahankan penyaringan berdasarkan cakupan program studi dan angkatan.
3. Menyaring potongan yang hanya berisi judul atau informasi sumber tanpa isi yang memadai.
4. Mengecualikan bagian sumber dan tautan dari pertanyaan umum, tetapi tetap memungkinkan pengambilannya ketika pengguna meminta sumber atau tautan.
5. Mempertahankan ambang DOC_THRESHOLD sebesar 0,10.

Perbaikan tersebut membantu mengurangi masuknya potongan dokumen yang tidak relevan dan meningkatkan kemungkinan informasi utama ditemukan.

### 6. Evaluasi Sistem

Pengujian dilakukan menggunakan:

- Basis pengetahuan: `data/`
- Jumlah FAQ: 0
- Jumlah chunk: 73
- Metode retrieval: TF-IDF
- Model LLM: `openai/gpt-oss-20b`
- Mode pengujian: menggunakan LLM
- Jeda permintaan: 15 detik

Pengujian dijalankan menggunakan perintah:

`python tests/run_eval.py --with-llm --jeda 15`

Sebanyak 13 pertanyaan digunakan untuk menguji berbagai kategori informasi akademik dan pertanyaan di luar cakupan sistem.

### 7. Hasil Evaluasi

| No. | Kategori Pengujian | Hasil |
|---|---|---|
| 1 | Profil program studi | Berhasil |
| 2 | Informasi dosen | Berhasil |
| 3 | Kurikulum | Berhasil |
| 4 | Kalender akademik | Berhasil |
| 5 | KRS dan KHS | Berhasil |
| 6 | Nilai dan hasil studi | Berhasil |
| 7 | Mata kuliah praktikum | Berhasil |
| 8 | Magang dan praktik industri | Berhasil |
| 9 | Tugas akhir dan skripsi | Berhasil |
| 10 | Administrasi akademik | Berhasil |
| 11 | Bidang keilmuan | Berhasil |
| 12 | Fasilitas laboratorium | Berhasil |
| 13 | Pertanyaan di luar cakupan | Berhasil ditolak |

**Rekapitulasi hasil pengujian:**

- Pertanyaan sesuai jalur yang diharapkan: 13 dari 13.
- Akurasi routing: 100%.
- Pertanyaan terlewat: 0.
- Kesalahan eksekusi/API: 0.

Hasil tersebut menunjukkan bahwa seluruh pertanyaan pada dataset evaluasi berhasil diarahkan ke jalur yang diharapkan, termasuk pertanyaan di luar cakupan yang berhasil ditolak.

Catatan: angka 100% merupakan akurasi routing pada 13 pertanyaan pengujian, bukan ukuran menyeluruh atas kebenaran faktual seluruh jawaban LLM.

### 8. Kendala dan Perbaikan

Beberapa kendala yang ditemukan selama pengerjaan:

1. Struktur tabel berpotensi terpisah ketika dokumen diproses menjadi chunk.
2. Potongan dokumen yang hanya berisi judul atau sumber dapat memperoleh skor retrieval tinggi.
3. Pertanyaan kalender akademik awalnya gagal diarahkan ke RAG karena tingkat relevansi hasil retrieval belum memadai.
4. Pengujian LLM dapat mengalami pembatasan permintaan API (*rate limit*).

Perbaikan dilakukan melalui penyempurnaan chunking, penyaringan hasil retrieval, penyesuaian pertanyaan evaluasi, dan pengaturan jeda permintaan API.

### 9. Kesimpulan

Berdasarkan pekerjaan yang telah dilakukan, pengelolaan basis pengetahuan, perbaikan chunking, dan penyempurnaan retrieval telah dilaksanakan. Basis pengetahuan berhasil memuat 73 chunk dari dokumen akademik yang digunakan.

Evaluasi terhadap 13 pertanyaan menghasilkan akurasi routing sebesar 100%, tanpa pertanyaan terlewat dan tanpa kesalahan API.

Dengan demikian, pekerjaan utama Data Engineer dalam pengelolaan data, pemrosesan dokumen, perbaikan retrieval, serta evaluasi sistem telah diselesaikan berdasarkan ruang lingkup tugas yang ditetapkan.

### 10. Batasan Pekerjaan

Dokumentasi ini hanya mencakup tanggung jawab Data Engineer. Pengembangan antarmuka pengguna, pengelolaan API aplikasi, integrasi frontend-backend, dan pengembangan fitur lainnya berada di luar ruang lingkup dokumentasi ini.

---

**Dokumentasi Pekerjaan Data Engineer**  
Proyek Chatbot Layanan Akademik Program Studi Informatika (S1)  
Universitas Negeri Padang