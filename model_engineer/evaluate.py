"""Evaluasi model, precision/recall, confusion matrix, dan analisis kesalahan."""
import csv
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import (
    accuracy_score, classification_report, confusion_matrix,
    f1_score, precision_score, recall_score
)
from sklearn.metrics.pairwise import cosine_similarity

from preprocessing import normalize, normalize_basic
from train import rule_predict

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
RESULTS = ROOT / "results"
RESULTS.mkdir(exist_ok=True)

bundle_path = ROOT / "artifacts" / "model_bundle.joblib"
if not bundle_path.exists():
    raise FileNotFoundError("Model belum ada. Jalankan train.py terlebih dahulu.")
b = joblib.load(bundle_path)

with (DATA / "uji.csv").open(encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))
if not rows:
    raise ValueError("data/uji.csv kosong.")
if not all("kalimat" in r and "intent" in r for r in rows):
    raise ValueError("uji.csv wajib memiliki kolom kalimat,intent.")

y_true = [r["intent"].strip() for r in rows]
questions = [r["kalimat"].strip() for r in rows]
labels = sorted(set(y_true) | set(b["intents"]) | {"fallback"})


def cosine_raw(vec, matrix, train_labels, q, normalizer):
    v = vec.transform([normalizer(q)])
    sims = cosine_similarity(v, matrix).ravel()
    i = int(np.argmax(sims))
    return train_labels[i], float(sims[i])


def lr_raw(clf, vec, classes, q, normalizer):
    p = clf.predict_proba(vec.transform([normalizer(q)]))[0]
    i = int(np.argmax(p))
    return classes[i], float(p[i])


def apply_threshold(raw, threshold):
    return [label if score >= threshold else "fallback" for label, score in raw]

# Model sebelum perbaikan: word TF-IDF + normalisasi dasar.
word_cos_raw = [
    cosine_raw(b["word_vectorizer"], b["word_matrix"], b["train_labels"], q, normalize_basic)
    for q in questions
]
word_lr_raw = [
    lr_raw(b["word_classifier"], b["word_vectorizer"], b["word_classes"], q, normalize_basic)
    for q in questions
]

# Model sesudah perbaikan: char_wb + normalisasi singkatan.
char_cos_raw = [
    cosine_raw(b["char_vectorizer"], b["char_matrix"], b["train_labels"], q, normalize)
    for q in questions
]
char_lr_raw = [
    lr_raw(b["classifier"], b["char_vectorizer"], b["classes"], q, normalize)
    for q in questions
]

word_cos_pred = apply_threshold(word_cos_raw, b["word_cosine_threshold"])
word_lr_pred = apply_threshold(word_lr_raw, b["word_logreg_threshold"])
char_cos_pred = apply_threshold(char_cos_raw, b["cosine_threshold"])
char_lr_pred = apply_threshold(char_lr_raw, b["logreg_threshold"])

predictions = {
    "Baseline Always Fallback": ["fallback"] * len(rows),
    "Rule-Based": [rule_predict(q, b["intents"]) for q in questions],
    "TF-IDF + Cosine (word, sebelum)": word_cos_pred,
    "TF-IDF + Logistic Regression (word, sebelum)": word_lr_pred,
    "TF-IDF + Cosine (char_wb, sesudah)": char_cos_pred,
    "TF-IDF + Logistic Regression (char_wb, sesudah)": char_lr_pred,
}

summary = []
detail = []
errors = []
comparison = []

for method, y_pred in predictions.items():
    report = classification_report(
        y_true, y_pred, labels=labels, output_dict=True, zero_division=0
    )
    row = {
        "metode": method,
        "accuracy": round(accuracy_score(y_true, y_pred), 4),
        "macro_f1": round(f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0), 4),
        "precision_fallback": round(precision_score(y_true, y_pred, labels=["fallback"], average=None, zero_division=0)[0], 4),
        "recall_fallback": round(recall_score(y_true, y_pred, labels=["fallback"], average=None, zero_division=0)[0], 4),
    }
    summary.append(row)

    for intent in labels:
        detail.append({
            "metode": method,
            "intent": intent,
            "precision": round(report[intent]["precision"], 4),
            "recall": round(report[intent]["recall"], 4),
            "f1_score": round(report[intent]["f1-score"], 4),
            "support": int(report[intent]["support"]),
        })

    cm = confusion_matrix(y_true, y_pred, labels=labels)
    safe_name = (method.lower().replace(" ", "_").replace("+", "dan")
                 .replace("(", "").replace(")", "").replace(",", ""))
    with (RESULTS / f"confusion_{safe_name}.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["aktual/prediksi"] + labels)
        for label, cm_row in zip(labels, cm):
            writer.writerow([label] + list(cm_row))

    for idx, (actual, predicted) in enumerate(zip(y_true, y_pred)):
        if actual != predicted:
            errors.append({
                "metode": method,
                "kalimat": questions[idx],
                "intent_sebenarnya": actual,
                "intent_prediksi": predicted,
            })

# Tabel perbandingan sebelum dan sesudah: dua model word vs char.
for before_name, after_name in [
    ("TF-IDF + Cosine (word, sebelum)", "TF-IDF + Cosine (char_wb, sesudah)"),
    ("TF-IDF + Logistic Regression (word, sebelum)", "TF-IDF + Logistic Regression (char_wb, sesudah)"),
]:
    before = next(x for x in summary if x["metode"] == before_name)
    after = next(x for x in summary if x["metode"] == after_name)
    comparison.append({
        "keluarga_model": "Cosine Similarity" if "Cosine" in before_name else "Logistic Regression",
        "macro_f1_sebelum": before["macro_f1"],
        "macro_f1_sesudah": after["macro_f1"],
        "selisih_macro_f1": round(after["macro_f1"] - before["macro_f1"], 4),
        "precision_fallback_sebelum": before["precision_fallback"],
        "precision_fallback_sesudah": after["precision_fallback"],
        "recall_fallback_sebelum": before["recall_fallback"],
        "recall_fallback_sesudah": after["recall_fallback"],
    })

# Intent lemah berdasarkan F1 Logistic Regression char_wb pada data uji.
weak_rows = []
char_lr_report = classification_report(
    y_true, char_lr_pred, labels=labels, output_dict=True, zero_division=0
)
for intent in labels:
    if intent == "fallback":
        continue
    weak_rows.append({
        "intent": intent,
        "precision": round(char_lr_report[intent]["precision"], 4),
        "recall": round(char_lr_report[intent]["recall"], 4),
        "f1_score": round(char_lr_report[intent]["f1-score"], 4),
        "support": int(char_lr_report[intent]["support"]),
        "status": "perlu ditinjau" if char_lr_report[intent]["f1-score"] < 0.70 else "cukup baik",
    })
weak_rows.sort(key=lambda x: (x["f1_score"], x["intent"]))


def save_csv(filename, data, fields):
    with (RESULTS / filename).open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(data)

save_csv("perbandingan_model.csv", summary,
         ["metode", "accuracy", "macro_f1", "precision_fallback", "recall_fallback"])
save_csv("precision_recall_per_intent.csv", detail,
         ["metode", "intent", "precision", "recall", "f1_score", "support"])
save_csv("analisis_kalimat_salah.csv", errors,
         ["metode", "kalimat", "intent_sebenarnya", "intent_prediksi"])
save_csv("perbandingan_sebelum_sesudah.csv", comparison,
         ["keluarga_model", "macro_f1_sebelum", "macro_f1_sesudah", "selisih_macro_f1",
          "precision_fallback_sebelum", "precision_fallback_sesudah",
          "recall_fallback_sebelum", "recall_fallback_sesudah"])
save_csv("intent_lemah.csv", weak_rows,
         ["intent", "precision", "recall", "f1_score", "support", "status"])

print("\nRINGKASAN EVALUASI")
for item in summary:
    print(item)
print("\nHASIL TERSIMPAN DI:", RESULTS)
for filename in ["perbandingan_model.csv", "precision_recall_per_intent.csv",
                 "analisis_kalimat_salah.csv", "perbandingan_sebelum_sesudah.csv",
                 "intent_lemah.csv"]:
    print("-", filename)
print("- confusion matrix CSV untuk setiap metode")
print("\nCatatan: gunakan data uji QA yang independen dan bukan data sintetis untuk laporan akhir.")
