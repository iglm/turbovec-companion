"""Embedding backends: hashing baseline + real local model (fastembed).

Hashing: deterministic ES/EN unigrams+bigrams, no download, no service.
Real model: paraphrase-multilingual-MiniLM-L12-v2 (384d, ONNX) via
fastembed, runs fully locally after a one-time model download; private
corpora never leave the machine. Both expose embed(texts)->float32
L2-normalized and ``is_local`` so privacy guards can refuse external
embedders for private corpora (fail closed).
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


class HashingEmbedder:
    name = "hashing-es-en-v1"
    is_local = True
    def __init__(self, dim: int = 384):
        self.dim = dim
    def embed(self, texts: list[str]) -> np.ndarray:
        return embed(texts, dim=self.dim)


class FastEmbedEmbedder:
    """Real multilingual embeddings, local ONNX inference (fastembed)."""
    name = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    is_local = True
    dim = 384
    def __init__(self, model: str | None = None, cache_dir: str | None = None):
        try:
            from fastembed import TextEmbedding
        except ImportError as e:
            raise ImportError(
                "fastembed no instalado: pip install 'turbovec-companion[real]'"
            ) from e
        if model:
            self.name = model
        self._model = TextEmbedding(self.name, cache_dir=cache_dir)
        self._cache: dict[str, np.ndarray] = {}
    def embed(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dim), dtype=np.float32)
        # Cache por hash del texto: reconstruir índices no re-embebe.
        keys = [hashlib.blake2b(t.encode(), digest_size=16).hexdigest()
                for t in texts]
        missing = [t for t, k in zip(texts, keys) if k not in self._cache]
        if missing:
            fresh = np.array(list(self._model.embed(missing)), dtype=np.float64)
            fn = np.linalg.norm(fresh, axis=1, keepdims=True); fn[fn == 0] = 1.0
            for t, v in zip(missing, fresh / fn):
                k = hashlib.blake2b(t.encode(), digest_size=16).hexdigest()
                if len(self._cache) < 50000:
                    self._cache[k] = v
        out = np.array([self._cache[k] for k in keys], dtype=np.float64)
        if out.shape != (len(texts), self.dim):
            raise ValueError(f"embedding shape {out.shape}, esperado {(len(texts), self.dim)}")
        norms = np.linalg.norm(out, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return np.ascontiguousarray(out / norms, dtype=np.float32)


def get_embedder(kind: str = "hashing", **kw):
    if kind == "hashing":
        return HashingEmbedder(**kw)
    if kind in ("real", "fastembed"):
        return FastEmbedEmbedder(**kw)
    raise ValueError(f"embedder desconocido: {kind} (hashing|real)")
