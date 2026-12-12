"""Hybrid search: lexical hashing + real semantic model, RRF fusion.

Measured motivation (labeled evaluation 2026-12-12, 14.842 catalog
articles, 70 Spanish agronomic queries): the real multilingual model
wins on topic/semantic queries (P@10 0,3958 vs 0,2667) while hashing
wins on entity/proper-name queries (P@10 0,4174 vs 0,3739, MRR 0,699
vs 0,540). Neither replaces the other; reciprocal-rank fusion of both
rankings is the measured fix: RRF equal weights, pool 400 per side,
P@10 0,5043 vs 0,3814 (real) and 0,3643 (hashing), tema 0,4250 and
entidad 0,5457, MRR 0,7566, top-1 0,6571 (exact-fusion ceiling
0,5200). Deeper pools help because each side also oversamples deeper.
Each side keeps its own turbovec index
(4-bit, oversample x4, exact-cosine rerank); fusion only merges the
two shortlists, so quantization behavior is unchanged.
"""
from __future__ import annotations

import math

import numpy as np

from .corpora import CorpusIndex
from .embeddings import HashingEmbedder
from .upstream_guards import validate_k


def _check_weights(weights, n: int) -> list[float]:
    if weights is None:
        return [1.0] * n
    if isinstance(weights, (str, bytes)):
        raise ValueError("weights: un peso positivo y finito por sistema")
    try:
        w = [float(x) for x in weights]
    except (TypeError, ValueError) as e:
        raise ValueError("weights: un peso positivo y finito por sistema") from e
    if any(isinstance(x, bool) for x in weights):
        raise ValueError("weights: un peso positivo y finito por sistema")
    if len(w) != n or any(not math.isfinite(x) or x <= 0 for x in w):
        raise ValueError("weights: un peso positivo y finito por sistema")
    return w


def rrf_fuse(rankings: list[list[int]], weights=None, k: int = 60) -> list[int]:
    """Weighted reciprocal-rank fusion; ties keep first-seen order."""
    if not rankings:
        raise ValueError("rrf_fuse: sin rankings")
    if not isinstance(k, int) or isinstance(k, bool) or k <= 0:
        raise ValueError("rrf_fuse: k debe ser entero positivo")
    w = _check_weights(weights, len(rankings))
    scores: dict[int, float] = {}
    for weight, ranking in zip(w, rankings):
        seen: set[int] = set()
        for rank, doc_id in enumerate(ranking):
            if doc_id in seen:  # a system votes once per document
                continue
            seen.add(doc_id)
            scores[doc_id] = scores.get(doc_id, 0.0) + weight / (k + rank + 1)
    return sorted(scores, key=lambda d: -scores[d])


def score_fuse(scored: list[dict[int, float]], weights=None,
               normalize: str = "minmax") -> list[int]:
    """Weighted fusion of raw scores after per-system normalization.

    Cosine distributions differ between embedders, so raw scores are
    never summed directly: each system is min-max (or z-score)
    normalized over its own candidate pool first. Documents missing
    from a pool score 0 in that system.
    """
    if not scored:
        raise ValueError("score_fuse: sin sistemas")
    if normalize not in ("minmax", "zscore"):
        raise ValueError("score_fuse: normalize debe ser minmax|zscore")
    w = _check_weights(weights, len(scored))
    all_ids = {d for pool in scored for d in pool}
    total: dict[int, float] = {}
    for weight, pool in zip(w, scored):
        if not pool:
            continue
        vals = np.array(list(pool.values()), dtype=np.float64)
        if not np.isfinite(vals).all():
            raise ValueError("score_fuse: score no finito, fail closed")
        if normalize == "minmax":
            lo, hi = float(vals.min()), float(vals.max())
            norm = {d: (1.0 if hi == lo else (s - lo) / (hi - lo))
                    for d, s in pool.items()}
        else:
            mu, sd = float(vals.mean()), float(vals.std())
            norm = {d: (0.0 if sd == 0 else (s - mu) / sd)
                    for d, s in pool.items()}
        floor = min(norm.values()) if norm else 0.0
        for doc_id in all_ids:
            # Absent from a pool = worst present in it, in both
            # normalizations (never better than showing up last).
            total[doc_id] = total.get(doc_id, 0.0) + weight * norm.get(doc_id, floor)
    return sorted(total, key=lambda d: -total[d])


class HybridIndex:
    """Two (or more) CorpusIndex sides fused by weighted RRF.

    Default sides: hashing (lexical, entity/proper names) + real local
    model (semantic, topic). Privacy is inherited: a ``privado``
    corpus refuses any non-local embedder on either side, fail closed.
    ``pool`` is how deep each side's shortlist goes before fusion;
    deeper pools let a document ranked 30th by one side and 1st by the
    other still surface.
    """

    def __init__(self, corpus: str, privacy: str, docs: list[dict],
                 embedders=None, weights=None, pool: int = 400,
                 dim: int = 384, bit_width: int = 4, oversample: int = 4,
                 rrf_k: int = 60):
        if embedders is None:
            from .embeddings import FastEmbedEmbedder
            embedders = [HashingEmbedder(dim=dim), FastEmbedEmbedder()]
        embedders = list(embedders)
        if len(embedders) < 2:
            raise ValueError("HybridIndex: se necesitan >=2 embedders")
        self.weights = _check_weights(weights, len(embedders))
        if not isinstance(rrf_k, int) or isinstance(rrf_k, bool) or rrf_k <= 0:
            raise ValueError("HybridIndex: rrf_k debe ser entero positivo")
        if not isinstance(pool, int) or isinstance(pool, bool) or pool <= 0:
            raise ValueError("HybridIndex: pool debe ser entero positivo")
        self.pool = pool
        self.rrf_k = rrf_k
        self.corpus, self.privacy, self.docs = corpus, privacy, docs
        self.by_id = {d["id"]: d for d in docs}
        self.sides = [
            CorpusIndex(corpus, privacy, docs, dim=dim,
                        bit_width=bit_width, embedder=emb,
                        oversample=oversample)
            for emb in embedders
        ]

    def rankings(self, query: str, pool: int | None = None) -> list[list[int]]:
        if pool is not None and (not isinstance(pool, int)
                                 or isinstance(pool, bool) or pool <= 0):
            raise ValueError("rankings: pool debe ser entero positivo")
        depth = min(pool if pool is not None else self.pool, len(self.docs))
        return [[r["id"] for r in side.search(query, k=depth)]
                for side in self.sides]

    def search(self, query: str, k: int = 10) -> list[dict]:
        validate_k(k)
        if k == 0:
            return []
        ranks = self.rankings(query, pool=max(self.pool, k))
        fused = rrf_fuse(ranks, weights=self.weights, k=self.rrf_k)
        rank_of = [{doc_id: r + 1 for r, doc_id in enumerate(ranking)}
                   for ranking in ranks]
        out = []
        for doc_id in fused[:k]:
            doc = self.by_id[doc_id]
            out.append({
                "id": doc_id,
                "score": round(sum(
                    w / (self.rrf_k + rank_of[s][doc_id])
                    for s, w in enumerate(self.weights)
                    if doc_id in rank_of[s]), 6),
                "titulo": doc["titulo"],
                "fuente": doc["fuente"],
                "extracto": doc["texto"][:220],
                "rangos": [rank_of[s].get(doc_id) for s in range(len(ranks))],
            })
        return out
