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

from .embeddings import embed, validate_index_params


def stable_id(doi: str) -> int:
    return int.from_bytes(hashlib.blake2b(doi.strip().lower().encode(), digest_size=8).digest(), "little")


def load_catalog(csv_path: str | Path) -> list[dict]:
    rows, seen = [], set()
    with open(csv_path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            doi = (r.get("doi") or "").strip()
            if not doi:
                continue
            if doi in seen:
                raise ValueError(f"duplicate DOI in catalog: {doi}")
            seen.add(doi)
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
    def __init__(self, rows: list[dict], dim: int = 384, bit_width: int = 4):
        validate_index_params(dim, bit_width)
        from turbovec import IdMapIndex

        self.rows = rows
        self.by_id = {r["id"]: r for r in rows}
        self.dim = dim
        texts = [f"{r['titulo']} {r['palabras_clave']} {r['tema']}" for r in rows]
        self.vectors = embed(texts, dim=dim)
        if not np.isfinite(self.vectors).all():
            raise ValueError("non-finite embedding produced")
        self.index = IdMapIndex(dim=dim, bit_width=bit_width)
        self.index.add_with_ids(
            self.vectors, np.array([r["id"] for r in rows], dtype=np.uint64)
        )

    def search(self, query: str, k: int = 10, tema: str | None = None,
               idioma: str | None = None) -> list[dict]:
        q = embed([query], dim=self.dim)
        allow = None
        if tema or idioma:
            ids = [r["id"] for r in self.rows
                   if (not tema or r["tema"] == tema) and (not idioma or r["idioma"] == idioma)]
            if not ids:
                return []
            allow = np.array(ids, dtype=np.uint64)
        scores, ids = self.index.search(q, k=k, allowlist=allow) if allow is not None \
            else self.index.search(q, k=k)
        return [{"score": float(s), **self.by_id[int(i)]} for s, i in zip(scores[0], ids[0])]

    def exact_topk(self, query: str, k: int = 10) -> list[int]:
        q = embed([query], dim=self.dim)[0]
        sims = self.vectors @ q
        order = np.argsort(-sims)[:k]
        return [self.rows[i]["id"] for i in order]

    def audit(self, queries: list[str], k: int = 10) -> dict:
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
        with open(d / "metadata.jsonl", "w", encoding="utf-8") as fh:
            for r in self.rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        manifest = {
            "n": len(self.rows), "dim": self.dim,
            "index_bytes": (d / "index.tv").stat().st_size,
            "metadata_bytes": (d / "metadata.jsonl").stat().st_size,
            "float32_bytes": int(self.vectors.nbytes),
        }
        (d / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        return manifest
