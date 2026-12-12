"""Deterministic Spanish/English hashing embeddings.

No model download and no external service: word unigrams + bigrams are
hashed (signed) into a fixed dimension, accent-folded and stopword-filtered.
This is a reproducible baseline for the pilot; a real embedding model can
replace it later without changing the index or metadata layers.
"""
from __future__ import annotations

import hashlib
import re
import unicodedata

import numpy as np

STOP = set(
    "de la el en y a los del las un una unos unas con por para que es se su al lo como mas pero sus le ya o este si porque esta entre cuando muy sin sobre tambien me hasta hay donde quien desde todo nos durante uno les ni contra otros ese eso ante ellos esto mi antes algunos que unos yo otro otras otra el tanto esa estos mucho quienes nada muchos cual poco ella estar estas algunas algo nosotros "
    "the of and in to a is for on with as by an be are from or at this that it its into using use used based between under over after before during".split()
)
TOKEN = re.compile(r"[a-z0-9]{2,}")


def fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def tokens(text: str) -> list[str]:
    return [t for t in TOKEN.findall(fold(text)) if t not in STOP]


def validate_index_params(dim: int, bit_width: int) -> None:
    """Fail closed on index params upstream shows are harmful or invalid.

    bit_width=3 is stored in 4-bit fields upstream (same size, worse
    recall: RyanCodrai/turbovec#561), invalid widths reach a search path
    with a reported division-by-zero risk (#543), and 1-bit is not
    supported upstream (#568). Only the widths measured in this house
    (2 and 4) are accepted. Dim guidance: avoid weak-block dims
    (8*odd / 16*odd, #309); the house default 384 (block 128) is safe.
    """
    if dim <= 0 or dim % 8:
        raise ValueError("dim must be a positive multiple of 8")
    if bit_width not in (2, 4):
        raise ValueError(
            "bit_width must be 2 or 4 (3 is a worse 4-bit upstream; "
            "other widths are unsupported)"
        )


def embed(texts: list[str], dim: int = 384) -> np.ndarray:
    if dim <= 0 or dim % 8:
        raise ValueError("dim must be a positive multiple of 8")
    out = np.zeros((len(texts), dim), dtype=np.float64)
    for row, text in enumerate(texts):
        toks = tokens(text)
        feats = toks + [f"{a}_{b}" for a, b in zip(toks, toks[1:])]
        for feat in feats:
            h = hashlib.blake2b(feat.encode(), digest_size=8).digest()
            idx = int.from_bytes(h[:4], "little") % dim
            sign = 1.0 if h[4] & 1 else -1.0
            out[row, idx] += sign
    norms = np.linalg.norm(out, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return np.ascontiguousarray(out / norms, dtype=np.float32)
