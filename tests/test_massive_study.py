import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "massive_study"))
import massive_study as ms  # noqa: E402


def _embed(texts):
    out = np.zeros((len(texts), 64))
    for i, t in enumerate(texts):
        for w in t.split():
            out[i, hash(w.strip("?!").lower()) % 64] += 1
    return out


def _split(n, seed, words):
    rng = np.random.default_rng(seed)
    lab = rng.choice(list(words), n)
    return pd.DataFrame({"text": [f"{words[l]} {i}" for i, l in enumerate(lab)], "label": lab})


def test_run(tmp_path):
    en = {"alarm": "set alarm", "weather": "weather today"}
    data = {
        "en": {"train": _split(200, 0, en), "test": _split(80, 1, en)},
        "xx": {"train": _split(200, 2, en), "test": _split(80, 3, en)},
    }
    res = ms.run(data, _embed, str(tmp_path))
    assert res["languages"]["xx"]["english_trained"]["accuracy"] > 0.95
    ms.figure(res, str(tmp_path / "f.png"))
