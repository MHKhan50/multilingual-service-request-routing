"""Does a request router trained on English work for Urdu, Arabic and Hindi speakers?

Data: MASSIVE (FitzGerald et al., 2022; CC BY 4.0), 60 intents of spoken requests to an assistant, with the same
utterances localised into many languages. Loaded from the MTEB copy `mteb/amazon_massive_intent`.

Routers: a multilingual sentence encoder (paraphrase-multilingual-MiniLM-L12-v2, run on CPU) with logistic regression
on top. Settings, scored on each language's test split:
  english-trained   trained on English training utterances only (what a team with English data would ship)
  in-language       trained on that language's own training utterances (an upper reference)
  tfidf in-language character n-gram TF-IDF + logistic regression on that language (no shared encoder)
Accuracy with 95% bootstrap intervals, and the gap between English-trained and in-language routing.
"""

from __future__ import annotations

import argparse
import json
import os

import numpy as np
import pandas as pd

LANGS = ("en", "ur", "ar", "hi", "fr", "de")
ENCODER = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
SEED = 0


def load(lang: str) -> dict:
    from datasets import load_dataset

    d = load_dataset("mteb/amazon_massive_intent", lang)
    out = {}
    for k in d:
        df = d[k].to_pandas()
        tcol = "text" if "text" in df else next(c for c in df.columns if df[c].dtype == object and "label" not in c)
        lcol = "label_text" if "label_text" in df else ("label" if "label" in df else "intent")
        out[k] = pd.DataFrame({"text": df[tcol].astype(str), "label": df[lcol].astype(str)})
    return out


def boot(y, p, n=2000):
    rng = np.random.default_rng(SEED)
    idx = np.arange(len(y))
    v = []
    for _ in range(n):
        s = rng.choice(idx, len(idx))
        v.append((y[s] == p[s]).mean())
    return [float(np.quantile(v, 0.025)), float(np.quantile(v, 0.975))]


def run(data: dict, embed, out: str) -> dict:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression

    os.makedirs(out, exist_ok=True)
    E = {g: {k: embed(list(v.text)) for k, v in s.items() if k in ("train", "test")} for g, s in data.items()}
    en = LogisticRegression(max_iter=3000, C=10.0).fit(E["en"]["train"], data["en"]["train"].label)
    res = {"encoder": ENCODER, "languages": {}}
    for g, s in data.items():
        y = s["test"].label.to_numpy()
        p_en = en.predict(E[g]["test"])
        own = LogisticRegression(max_iter=3000, C=10.0).fit(E[g]["train"], s["train"].label)
        p_own = own.predict(E[g]["test"])
        vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), min_df=2, sublinear_tf=True)
        tf = LogisticRegression(max_iter=3000, C=10.0).fit(vec.fit_transform(s["train"].text), s["train"].label)
        p_tf = tf.predict(vec.transform(s["test"].text))
        r = {"test": int(len(y))}
        for k, p in (("english_trained", p_en), ("in_language", p_own), ("tfidf_in_language", p_tf)):
            r[k] = {"accuracy": float((p == y).mean()), "ci": boot(y, p)}
        r["gap_in_language_minus_english"] = r["in_language"]["accuracy"] - r["english_trained"]["accuracy"]
        res["languages"][g] = r
        print(g, {k: round(v["accuracy"], 3) for k, v in r.items() if isinstance(v, dict)}, flush=True)
    with open(os.path.join(out, "summary.json"), "w") as fh:
        json.dump(res, fh, indent=1)
    return res


def figure(res: dict, path: str):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    L = list(res["languages"])
    x = np.arange(len(L))
    w = 0.26
    fig, ax = plt.subplots(figsize=(9, 4.3))
    for i, (k, c, lab) in enumerate(
        (
            ("english_trained", "#1f5fbf", "Trained on English only"),
            ("in_language", "#f2c12e", "Trained in the same language"),
            ("tfidf_in_language", "#7cc47c", "Word-piece TF-IDF, same language"),
        )
    ):
        v = np.array([res["languages"][g][k]["accuracy"] for g in L])
        ci = np.array([res["languages"][g][k]["ci"] for g in L])
        ax.bar(
            x + (i - 1) * w, v, w, color=c, label=lab, edgecolor="white", yerr=[v - ci[:, 0], ci[:, 1] - v], capsize=2
        )
    ax.set_xticks(x)
    ax.set_xticklabels(L)
    ax.set_ylim(0, 1)
    ax.set_ylabel("Requests routed to the right intent")
    ax.set_title("MASSIVE, 60 intents: routing requests in six languages")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.3)
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=160)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="massive_study/results")
    ap.add_argument("--langs", nargs="+", default=list(LANGS))
    a = ap.parse_args()
    from sentence_transformers import SentenceTransformer

    enc = SentenceTransformer(ENCODER, device="cpu")
    embed = lambda t: enc.encode(t, batch_size=128, show_progress_bar=False, normalize_embeddings=True)  # noqa: E731
    data = {}
    for g in a.langs:
        try:
            data[g] = load(g)
            print(g, {k: len(v) for k, v in data[g].items()}, flush=True)
        except Exception as e:  # noqa: BLE001
            print("skip", g, e, flush=True)
    res = run(data, embed, a.out)
    figure(res, os.path.join(a.out, "massive_routing.png"))


if __name__ == "__main__":
    main()
