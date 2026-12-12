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
    def __init__(self, model: str | None = None, cache_dir: str | None = None,
                 disk_cache: str | None = None):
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
        # Optional persistent cache (friction 2026-12-12: in-memory only
        # meant re-embedding the whole catalog in every new process).
        # Stores model identity + hash->vector only, never the text;
        # file mode 0600. A cache written by another model is refused:
        # mixing vector spaces silently is worse than re-embedding.
        self._disk_cache = str(disk_cache) if disk_cache else None
        if self._disk_cache:
            import os
            if os.path.exists(self._disk_cache):
                with np.load(self._disk_cache) as data:
                    if "model" not in data or str(data["model"]) != self.name:
                        raise ValueError(
                            "disk_cache: modelo distinto o sin identidad, "
                            "fail closed (borrar y reconstruir)")
                    keys = [str(k) for k in data["keys"]]
                    vecs = np.asarray(data["vecs"], dtype=np.float64)
                if len(set(keys)) != len(keys):
                    raise ValueError("disk_cache: claves duplicadas, fail closed")
                if vecs.shape != (len(keys), self.dim) or not np.isfinite(vecs).all():
                    raise ValueError("disk_cache: forma o valores inválidos, fail closed")
                self._cache = dict(zip(keys, vecs))

    def _save_disk_cache(self) -> None:
        if not self._disk_cache or not self._cache:
            return
        import os, tempfile
        keys = sorted(self._cache)
        directory = os.path.dirname(os.path.abspath(self._disk_cache))
        fd, tmp = tempfile.mkstemp(dir=directory, prefix=".emb-cache-",
                                   suffix=".npz")
        try:
            os.fchmod(fd, 0o600)
            with os.fdopen(fd, "wb") as fh:
                np.savez_compressed(
                    fh, model=np.array(self.name), keys=np.array(keys),
                    vecs=np.array([self._cache[k] for k in keys],
                                  dtype=np.float32))
                fh.flush(); os.fsync(fh.fileno())
            os.replace(tmp, self._disk_cache)
        except BaseException:
            try: os.unlink(tmp)
            except OSError: pass
            raise

    def embed(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dim), dtype=np.float32)
        # Cache por hash del texto: reconstruir índices no re-embebe.
        keys = [hashlib.blake2b(t.encode(), digest_size=16).hexdigest()
                for t in texts]
        missing, seen = [], set()
        for t, k in zip(texts, keys):
            if k not in self._cache and k not in seen:
                seen.add(k); missing.append(t)
        fresh_by_key: dict[str, np.ndarray] = {}
        if missing:
            fresh = np.array(list(self._model.embed(missing)), dtype=np.float64)
            # Validate BEFORE caching/persisting: a NaN or wrong-dim
            # model must not poison the disk cache for every process.
            if fresh.shape != (len(missing), self.dim) or not np.isfinite(fresh).all():
                raise ValueError(
                    f"embedding shape/valores {fresh.shape}, esperado "
                    f"{(len(missing), self.dim)} finito, fail closed")
            fn = np.linalg.norm(fresh, axis=1, keepdims=True); fn[fn == 0] = 1.0
            added = 0
            for t, v in zip(missing, fresh / fn):
                k = hashlib.blake2b(t.encode(), digest_size=16).hexdigest()
                fresh_by_key[k] = v
                if len(self._cache) < 50000:
                    self._cache[k] = v; added += 1
            # Persist only batch builds, not single queries: rewriting
            # the whole cache per query is wasteful and would persist
            # query texts (as hashes) nobody asked to keep.
            if added >= 32:
                self._save_disk_cache()
        # Above the cache cap a vector may not be stored; serve it from
        # this call's fresh results instead of dying with KeyError.
        out = np.array([self._cache.get(k, fresh_by_key.get(k))
                        for k in keys], dtype=np.float64)
        if out.shape != (len(texts), self.dim) or not np.isfinite(out).all():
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
