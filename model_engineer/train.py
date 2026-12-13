"""Training model sebelum/sesudah perbaikan dan pemilihan threshold dari data validasi."""
import csv
import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.model_selection import train_test_split

from preprocessing import normalize, normalize_basic

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
ART = ROOT / "artifacts"
ART.mkdir(exist_ok=True)
FALLBACK = "fallback"


def read_csv(path):
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def rule_predict(text, intents):
    t = normalize(text)
    rules = {
        "jadwal": ["jadwal", "perkuliahan", "kelas"],
        "krs": ["kartu rencana studi", "pengisian rencana studi"],
        "ukt": ["uang kuliah tunggal", "biaya kuliah", "tagihan", "pembayaran kuliah"],
        "cuti": ["cuti"],
        "skripsi": ["skripsi", "tugas akhir", "seminar proposal", "sidang", "sempro"],
        "beasiswa": ["beasiswa", "kip kuliah"],
        "transkrip": ["transkrip", "kartu hasil studi", "hasil studi", "legalisir nilai"],
        "kontak": ["kontak", "email", "nomor", "alamat kantor", "admin prodi", "sekretariat"],
        "salam": ["halo", "hai", "assalamualaikum", "selamat pagi", "selamat siang", "selamat sore", "permisi"],
        "terima_kasih": ["terima kasih", "thanks"],
        "wisuda": ["wisuda", "ijazah"],
        "pkl": ["praktik kerja lapangan", "magang"],
        "surat_aktif": ["surat aktif", "mahasiswa aktif", "keterangan aktif"],
        "perwalian": ["perwalian", "pembimbing akademik", "dosen wali"],
    }
    for label, keywords in rules.items():
        if label in intents and any(k in t for k in keywords):
            return label
    return FALLBACK


def raw_cosine(vec, matrix, train_labels, texts, normalizer):
    results = []
    for text in texts:
        q = vec.transform([normalizer(text)])
        sims = cosine_similarity(q, matrix).ravel()
        i = int(np.argmax(sims))
        results.append((train_labels[i], float(sims[i])))
    return results


def raw_lr(clf, vec, texts, normalizer):
    probs = clf.predict_proba(vec.transform([normalizer(t) for t in texts]))
    classes = list(clf.classes_)
    return [(classes[int(np.argmax(row))], float(np.max(row))) for row in probs]


def choose_threshold(raw_predictions, y_true, labels):
    """Pilih ambang dengan Macro F1; fallback harus ada di y_true validasi."""
    thresholds = [round(float(x), 2) for x in np.arange(0.10, 0.91, 0.02)]
    best = (-1.0, 0.50)
    for threshold in thresholds:
        pred = [label if score >= threshold else FALLBACK for label, score in raw_predictions]
        score = f1_score(y_true, pred, labels=labels, average="macro", zero_division=0)
        # Jika seri, pilih threshold lebih tinggi untuk mengutamakan prediksi hati-hati.
        if score > best[0] or (score == best[0] and threshold > best[1]):
            best = (score, threshold)
    return best


def main():
    intents_path = DATA / "intents.json"
    if not intents_path.exists():
        raise FileNotFoundError(f"File tidak ditemukan: {intents_path}")
    data = json.loads(intents_path.read_text(encoding="utf-8-sig"))

    # Contoh tambahan ditulis manual setelah intent lemah teridentifikasi.
    extra_path = DATA / "intent_tambahan.json"
    if extra_path.exists():
        extras = json.loads(extra_path.read_text(encoding="utf-8-sig"))
        for label, examples in extras.items():
            if label not in data:
                data[label] = []
            data[label].extend(examples)

    X_raw, y = [], []
    for label, examples in data.items():
        for sentence in examples:
            if str(sentence).strip():
                X_raw.append(str(sentence).strip())
                y.append(label)

    counts = {label: y.count(label) for label in set(y)}
    too_small = [label for label, count in counts.items() if count < 2]
    if too_small:
        raise ValueError(f"Setiap intent perlu minimal 2 contoh untuk split validasi. Periksa: {too_small}")

    # Satu split yang sama dipakai agar perbandingan word vs char adil.
    indices = np.arange(len(X_raw))
    idx_train, idx_val = train_test_split(
        indices, test_size=0.25, random_state=42, stratify=y
    )
    Xtr_raw = [X_raw[i] for i in idx_train]
    Xval_raw = [X_raw[i] for i in idx_val]
    ytr = [y[i] for i in idx_train]
    yval_known = [y[i] for i in idx_val]

    # Tambahkan contoh fallback validasi yang terpisah dari uji.csv.
    validation_rows = read_csv(DATA / "validasi.csv")
    fallback_rows = [r for r in validation_rows if r.get("intent", "").strip() == FALLBACK and r.get("kalimat", "").strip()]
    if not fallback_rows:
        raise ValueError(
            "validasi.csv belum berisi contoh berlabel fallback. Isi minimal 12 kalimat fallback "
            "yang berbeda dari uji.csv; jangan gunakan data uji akhir untuk memilih threshold."
        )
    Xval_raw += [r["kalimat"].strip() for r in fallback_rows]
    yval = yval_known + [FALLBACK] * len(fallback_rows)
    all_labels = sorted(set(y) | {FALLBACK})

    # SEBELUM: word n-gram + normalisasi dasar.
    word_vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
    Xtr_word = word_vec.fit_transform([normalize_basic(t) for t in Xtr_raw])
    word_clf = LogisticRegression(max_iter=2000, class_weight="balanced", random_state=42)
    word_clf.fit(Xtr_word, ytr)

    # SESUDAH: character n-gram char_wb + normalisasi singkatan.
    char_vec = TfidfVectorizer(
        analyzer="char_wb", ngram_range=(2, 5), min_df=1, sublinear_tf=True
    )
    Xtr_char = char_vec.fit_transform([normalize(t) for t in Xtr_raw])
    char_clf = LogisticRegression(max_iter=2000, class_weight="balanced", random_state=42)
    char_clf.fit(Xtr_char, ytr)

    # Kalibrasi empat threshold menggunakan validation set yang sama + fallback.
    word_cos_raw = raw_cosine(word_vec, Xtr_word, ytr, Xval_raw, normalize_basic)
    char_cos_raw = raw_cosine(char_vec, Xtr_char, ytr, Xval_raw, normalize)
    word_lr_raw = raw_lr(word_clf, word_vec, Xval_raw, normalize_basic)
    char_lr_raw = raw_lr(char_clf, char_vec, Xval_raw, normalize)

    word_cos_score, word_cos_th = choose_threshold(word_cos_raw, yval, all_labels)
    char_cos_score, char_cos_th = choose_threshold(char_cos_raw, yval, all_labels)
    word_lr_score, word_lr_th = choose_threshold(word_lr_raw, yval, all_labels)
    char_lr_score, char_lr_th = choose_threshold(char_lr_raw, yval, all_labels)

    bundle = {
        "word_vectorizer": word_vec,
        "word_matrix": Xtr_word,
        "word_classifier": word_clf,
        "char_vectorizer": char_vec,
        "char_matrix": Xtr_char,
        "classifier": char_clf,
        "classes": list(char_clf.classes_),
        "word_classes": list(word_clf.classes_),
        "train_labels": ytr,
        "cosine_threshold": float(char_cos_th),
        "logreg_threshold": float(char_lr_th),
        "word_cosine_threshold": float(word_cos_th),
        "word_logreg_threshold": float(word_lr_th),
        "intents": list(data.keys()),
        "training_examples": len(X_raw),
        "validation_fallback_examples": len(fallback_rows),
    }
    joblib.dump(bundle, ART / "model_bundle.joblib")

    report = {
        "catatan": "Threshold dikalibrasi pada validation split intent + validasi fallback terpisah; uji.csv hanya untuk evaluasi akhir.",
        "jumlah_intent": len(data),
        "jumlah_contoh_latih": len(X_raw),
        "jumlah_contoh_validasi_dikenal": len(yval_known),
        "jumlah_contoh_validasi_fallback": len(fallback_rows),
        "sebelum_word_cosine_threshold": word_cos_th,
        "sesudah_char_cosine_threshold": char_cos_th,
        "sebelum_word_logreg_threshold": word_lr_th,
        "sesudah_char_logreg_threshold": char_lr_th,
        "validation_macro_f1_word_cosine": round(word_cos_score, 4),
        "validation_macro_f1_char_cosine": round(char_cos_score, 4),
        "validation_macro_f1_word_logreg": round(word_lr_score, 4),
        "validation_macro_f1_char_logreg": round(char_lr_score, 4),
        "kelas": list(data.keys()),
    }
    (ART / "training_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print("Training selesai.")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print("Model tersimpan di artifacts/model_bundle.joblib")


if __name__ == "__main__":
    main()
