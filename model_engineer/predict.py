"""API prediksi intent yang dapat dipanggil backend aplikasi."""
from pathlib import Path
import joblib, numpy as np
from sklearn.metrics.pairwise import cosine_similarity
try:
    from .preprocessing import normalize
except ImportError:
    from preprocessing import normalize

ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT/"artifacts"/"model_bundle.joblib"
_bundle = None

def load_model():
    global _bundle
    if _bundle is None:
        if not MODEL_PATH.exists():
            raise FileNotFoundError("Model belum dilatih. Jalankan: python model_engineer/train.py")
        _bundle = joblib.load(MODEL_PATH)
    return _bundle

def predict_intent(message: str, method: str = "logreg") -> dict:
    b = load_model()
    text = normalize(message)
    if not text:
        return {"intent":"fallback","score":0.0,"method":method}
    if method == "rule":
        try:
            from .train import rule_predict
        except ImportError:
            from train import rule_predict
        intent = rule_predict(message, b["intents"])
        return {"intent":intent,"score":1.0 if intent!="fallback" else 0.0,"method":method}
    if method == "cosine":
        q = b["char_vectorizer"].transform([text])
        sims = cosine_similarity(q, b["char_matrix"]).ravel()
        idx = int(np.argmax(sims)); score = float(sims[idx])
        intent = b["train_labels"][idx] if score >= b["cosine_threshold"] else "fallback"
        return {"intent":intent,"score":round(score,4),"method":method}
    if method == "logreg":
        probs = b["classifier"].predict_proba(b["char_vectorizer"].transform([text]))[0]
        idx = int(np.argmax(probs)); score = float(probs[idx])
        intent = b["classes"][idx] if score >= b["logreg_threshold"] else "fallback"
        return {"intent":intent,"score":round(score,4),"method":method}
    if method == "baseline":
        return {"intent":"fallback","score":1.0,"method":method}
    raise ValueError("method harus baseline, rule, cosine, atau logreg")
