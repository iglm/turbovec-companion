"""Catalog index: turbovec for vectors, JSONL sidecar for DOI metadata.

The sidecar stores only id + display metadata (title, DOI, topic, language),
never full document text. Ids are stable uint64 hashes of the DOI, so a
rebuilt index keeps the same ids and duplicate DOIs fail closed.
"""
from __future__ import annotations

import csv
import hashlib
import json
import time
from pathlib import Path

import numpy as np

from .embeddings import embed
from .upstream_guards import (SerializedSearch, chunked_add, sha256_file,
                              validate_index_params, validate_k,
                              write_metadata_gz)


def stable_id(doi: str) -> int:
    return int.from_bytes(hashlib.blake2b(doi.strip().lower().encode(), digest_size=8).digest(), "little")


def load_catalog(csv_path: str | Path) -> list[dict]:
    rows, seen = [], set()
    with open(csv_path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            doi = (r.get("doi") or "").strip()
            if not doi:
                continue
            # DOI is case-insensitive and stable_id lowercases it: compare
            # lowercased, or "10.1/X" and "10.1/x" collide on one id and
            # by_id silently keeps only the last row (friction 2026-12-12).
            if doi.lower() in seen:
                raise ValueError(f"duplicate DOI in catalog: {doi}")
            seen.add(doi.lower())
            rows.append({
                "id": stable_id(doi),
                "titulo": (r.get("titulo") or "").strip(),
                "doi": doi,
                "tema": (r.get("tema") or "").strip(),
                "idioma": (r.get("idioma") or "").strip(),
                "palabras_clave": (r.get("palabras_clave") or "").strip(),
            })
    return rows


class CatalogIndex:
    def __init__(self, rows: list[dict], dim: int = 384, bit_width: int = 4,
                 oversample: int = 4):
        from turbovec import IdMapIndex

        validate_index_params(dim, bit_width)
        if not rows:
            raise ValueError("catalog: no documents")
        if len({r["id"] for r in rows}) != len(rows):
            raise ValueError("catalog: duplicate ids, fail closed")
        self.rows = rows
        self.by_id = {r["id"]: r for r in rows}
        self._pos = {r["id"]: n for n, r in enumerate(rows)}
        self.dim, self.bit_width = dim, bit_width
        self.oversample = max(1, oversample)
        texts = [f"{r['titulo']} {r['palabras_clave']} {r['tema']}" for r in rows]
        self.vectors = embed(texts, dim=dim)
        if not np.isfinite(self.vectors).all():
            raise ValueError("non-finite embedding produced")
        raw = IdMapIndex(dim=dim, bit_width=bit_width)
        chunked_add(raw, self.vectors,
                    np.array([r["id"] for r in rows], dtype=np.uint64))
        self.index = SerializedSearch(raw)

    def search(self, query: str, k: int = 10, tema: str | None = None,
               idioma: str | None = None) -> list[dict]:
        validate_k(k)
        q = embed([query], dim=self.dim)
        allow = None
        pool = len(self.rows)
        if tema or idioma:
            ids = [r["id"] for r in self.rows
                   if (not tema or r["tema"] == tema) and (not idioma or r["idioma"] == idioma)]
            if not ids:
                return []
            allow = np.array(ids, dtype=np.uint64)
            pool = len(ids)
        # Oversample quantized candidates, rerank exact cosine: mitigates
        # LUT quantization recall loss (upstream #332/#310/#370).
        kk = min(k * self.oversample, pool)
        _scores, ids = self.index.search(q, k=kk, allowlist=allow)
        cand = [int(i) for i in ids[0]]
        exact = self.vectors[[self._pos[i] for i in cand]] @ q[0]
        order = np.argsort(-exact)[:k]
        return [{"score": round(float(exact[j]), 4), **self.by_id[cand[j]]}
                for j in order]

    def exact_topk(self, query: str, k: int = 10) -> list[int]:
        q = embed([query], dim=self.dim)[0]
        sims = self.vectors @ q
        order = np.argsort(-sims)[:k]
        return [self.rows[i]["id"] for i in order]

    def audit(self, queries: list[str], k: int = 10) -> dict:
        validate_k(k, minimum=1)
        recalls, lat = [], []
        for query in queries:
            t0 = time.perf_counter()
            got = [r["id"] for r in self.search(query, k=k)]
            lat.append((time.perf_counter() - t0) * 1000)
            want = set(self.exact_topk(query, k=k))
            recalls.append(len(want & set(got)) / k if k else 1.0)
        return {
            "n": len(self.rows), "dim": self.dim, "k": k,
            "recall_at_k_mean": round(float(np.mean(recalls)), 4),
            "latency_ms_mean": round(float(np.mean(lat)), 3),
            "float32_bytes": int(self.vectors.nbytes),
        }

    def save(self, directory: str | Path) -> dict:
        d = Path(directory)
        d.mkdir(parents=True, exist_ok=True)
        self.index.sync(str(d / "index.tv"))
        # ids + display metadata only (no keywords/text), streamed gzip:
        # upstream #425/#427/#572.
        meta = write_metadata_gz(
            self.rows, d, ("id", "titulo", "doi", "tema", "idioma"))
        manifest = {
            "n": len(self.rows), "dim": self.dim,
            "bit_width": self.bit_width, "oversample_rerank": self.oversample,
            "metadata_format": "jsonl.gz ids+metadata",
            "index_bytes": (d / "index.tv").stat().st_size,
            "index_sha256": sha256_file(d / "index.tv"),
            "metadata_bytes": meta.stat().st_size,
            "metadata_sha256": sha256_file(meta),
            "float32_bytes": int(self.vectors.nbytes),
        }
        (d / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        return manifest
