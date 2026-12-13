"""Adaptor antara aplikasi dan model Model Engineer (folder model_engineer/).

classify(teks) -> (intent, skor). `TERSEDIA` False bila model belum bisa dipakai (folder model_engineer/ tidak ada,
model belum dilatih dengan `python model_engineer/train.py`, atau berkas model tidak cocok dengan versi scikit-learn);
dalam kasus itu aplikasi tetap jalan dan intent sementara diambil dari route pipeline.
Berkas model (*.joblib) tidak di-commit; setiap komputer melatihnya sendiri.
"""
import logging
import os

log = logging.getLogger("chatbot.intent_model")

METODE = os.getenv("INTENT_METHOD", "logreg")   # logreg | cosine | rule | baseline
TERSEDIA = False
_predict = None

try:
    from model_engineer.predict import load_model, predict_intent as _predict
    load_model()
    TERSEDIA = True
    log.info("model intent dimuat (metode=%s)", METODE)
except FileNotFoundError:
    log.warning("model intent belum dilatih; jalankan: python model_engineer/train.py")
except ModuleNotFoundError:
    log.info("folder model_engineer/ tidak ditemukan; intent memakai route pipeline")
except Exception:  # model rusak atau beda versi scikit-learn: jangan mematikan aplikasi
    log.exception("model intent gagal dimuat; intent memakai route pipeline")


def classify(teks: str) -> tuple[str, float]:
    hasil = _predict(teks, method=METODE)
    return str(hasil["intent"]), float(hasil["score"])
