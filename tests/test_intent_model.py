import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pytest

from backend import intent_model


def test_adaptor_model_asli():
    if not intent_model.TERSEDIA:
        pytest.skip("model belum dilatih atau folder model_engineer/ tidak ada (python model_engineer/train.py)")
    intent, skor = intent_model.classify("min krs ku blm di acc pa")
    assert isinstance(intent, str) and isinstance(skor, float) and 0.0 <= skor <= 1.0
    assert intent_model.classify("")[0] == "fallback"
