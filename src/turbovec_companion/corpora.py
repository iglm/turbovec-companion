"""Multi-corpus local search: libros, cerebro, distrito, GemBridge.

One index per corpus, never mixed. Privacy is a property of the corpus:
``privado`` indices stay on this machine (directory mode 0700) and the
export guard refuses to package them for publication. Chunks that look
like they carry a secret are rejected at ingest (fail closed, counted).
Metadata sidecar stores source + title + short excerpt only.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import time
from pathlib import Path

import numpy as np

from .embeddings import HashingEmbedder, embed
from .upstream_guards import (SerializedSearch, chunked_add, sha256_file,
                              validate_index_params, validate_k,
                              write_metadata_gz)

SECRET_RE = re.compile(
    r"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{20,}"
    r"|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{35}|xox[baprs]-[0-9A-Za-z-]{10,}"
    r"|eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|bearer\s+[A-Za-z0-9._-]{16,}"
    r"|://[^/\s:@]+:[^/\s:@]+@"
    r"|(?:api[_-]?key|token|password|contraseña|secret)\s*[:=]\s*\S{8,})",
    re.IGNORECASE,
)
# Columns never embedded nor stored for district/private tabular data.
DROP_COLS = re.compile(
    r"nombre|apellido|caficultor|propietario|titular|representante"
    r"|documento|cedula|cédula|nit|rut|telefono|teléfono|celular|whatsapp"
    r"|correo|email|direccion|dirección", re.IGNORECASE)


def _id(corpus: str, source: str, chunk: int) -> int:
    h = hashlib.blake2b(f"{corpus}|{source}|{chunk}".encode(), digest_size=8)
    return int.from_bytes(h.digest(), "little")


def chunk_text(text: str, size: int = 900, overlap: int = 120) -> list[str]:
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= size:
        return [text] if text else []
    out, i = [], 0
    while i < len(text):
        out.append(text[i:i + size])
        i += size - overlap
    return out


def ingest_markdown(paths: list[Path], corpus: str) -> tuple[list[dict], int]:
    docs, rejected = [], 0
    for p in sorted(paths):
        try:
            raw = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        title = next((ln.lstrip("# ").strip() for ln in raw.splitlines()
                      if ln.startswith("#")), p.stem)
        for n, ch in enumerate(chunk_text(raw)):
            if SECRET_RE.search(ch):
                rejected += 1
                continue
            docs.append({"id": _id(corpus, str(p), n), "fuente": str(p),
                         "titulo": title[:160], "texto": ch})
    return docs, rejected


def ingest_csv(path: Path, corpus: str, text_cols: list[str] | None = None,
               title_col: str | None = None) -> tuple[list[dict], int]:
    docs, rejected = [], 0
    with open(path, newline="", encoding="utf-8", errors="ignore") as fh:
        for n, row in enumerate(csv.DictReader(fh)):
            cols = text_cols or [c for c in row if not DROP_COLS.search(c or "")]
            text = " ".join(f"{c} {row[c]}" for c in cols
                            if row.get(c) and not DROP_COLS.search(c))
            if not text.strip():
                continue
            if SECRET_RE.search(text):
                rejected += 1
                continue
            title = (row.get(title_col) if title_col else None) or f"{path.stem} fila {n}"
            docs.append({"id": _id(corpus, f"{path}#{n}", 0),
                         "fuente": f"{path}#{n}", "titulo": str(title)[:160],
                         "texto": text[:1200]})
    return docs, rejected


class CorpusIndex:
    def __init__(self, corpus: str, privacy: str, docs: list[dict],
                 dim: int = 384, bit_width: int = 4, embedder=None,
                 oversample: int = 4):
        validate_index_params(dim, bit_width)
        if privacy not in ("publico", "privado"):
            raise ValueError("privacy must be publico|privado")
        self.embedder = embedder or HashingEmbedder(dim=dim)
        if privacy == "privado" and not getattr(self.embedder, "is_local", False):
            raise PermissionError(
                "corpus privado: embedder externo prohibido, fail closed")
        if getattr(self.embedder, "dim", dim) != dim:
            raise ValueError("dim del embedder != dim del índice")
        self.oversample = max(1, oversample)
        if not docs:
            raise ValueError(f"corpus {corpus}: no documents")
        ids = [d["id"] for d in docs]
        if len(set(ids)) != len(ids):
            raise ValueError(f"corpus {corpus}: duplicate ids, fail closed")
        from turbovec import IdMapIndex
        self.corpus, self.privacy, self.docs, self.dim = corpus, privacy, docs, dim
        self.bit_width = bit_width
        self.by_id = {d["id"]: d for d in docs}
        self._pos = {d["id"]: n for n, d in enumerate(docs)}
        self._pos = {d["id"]: n for n, d in enumerate(docs)}
        self.vectors = self.embedder.embed([d["texto"] for d in docs])
        if not np.isfinite(self.vectors).all():
            raise ValueError("non-finite embedding")
        raw = IdMapIndex(dim=dim, bit_width=bit_width)
        chunked_add(raw, self.vectors, np.array(ids, dtype=np.uint64))
        self.index = SerializedSearch(raw)

    def search(self, query: str, k: int = 5) -> list[dict]:
        """Oversample quantized candidates, rerank exact cosine.

        Quantization (4-bit) only shortlists; final order is exact, which
        lifts recall@k vs trusting quantized scores directly.
        """
        validate_k(k)
        q = self.embedder.embed([query])
        kk = min(k * self.oversample, len(self.docs))
        _scores, ids = self.index.search(q, k=kk)
        cand = [int(i) for i in ids[0]]
        exact = self.vectors[[self._pos[i] for i in cand]] @ q[0]
        order = np.argsort(-exact)[:k]
        return [{"id": cand[j], "score": round(float(exact[j]), 4),
                 "titulo": self.by_id[cand[j]]["titulo"],
                 "fuente": self.by_id[cand[j]]["fuente"],
                 "extracto": self.by_id[cand[j]]["texto"][:220]}
                for j in order]

    def audit(self, queries: list[str], k: int = 10) -> dict:
        validate_k(k, minimum=1)
        recalls, lat = [], []
        for query in queries:
            t0 = time.perf_counter()
            got = [r["id"] for r in self.search(query, k=k)]
            lat.append((time.perf_counter() - t0) * 1000)
            q = self.embedder.embed([query])[0]
            want = {self.docs[i]["id"] for i in np.argsort(-(self.vectors @ q))[:k]}
            recalls.append(len(want & set(got)) / k)
        return {"corpus": self.corpus, "privacidad": self.privacy,
                "n": len(self.docs), "recall_at_k": round(float(np.mean(recalls)), 4),
                "latency_ms_mean": round(float(np.mean(lat)), 3)}


    def save(self, directory: str | Path, rejected: int = 0) -> dict:
        d = Path(directory)
        d.mkdir(parents=True, exist_ok=True)
        if self.privacy == "privado":
            os.chmod(d, 0o700)
        self.index.sync(str(d / "index.tv"))
        meta = write_metadata_gz(self.docs, d, ("id", "fuente", "titulo"))
        manifest = {"corpus": self.corpus, "privacidad": self.privacy,
                    "n": len(self.docs), "dim": self.dim,
                    "bit_width": self.bit_width,
                    "metadata_format": "jsonl.gz ids+metadata",
                    "embedder": getattr(self.embedder, "name", "custom"),
                    "oversample_rerank": self.oversample,
                    "rechazados_secreto": rejected,
                    "index_bytes": (d / "index.tv").stat().st_size,
                    "index_sha256": sha256_file(d / "index.tv"),
                    "metadata_bytes": meta.stat().st_size,
                    "metadata_sha256": sha256_file(meta),
                    "float32_bytes": int(self.vectors.nbytes)}
        (d / "manifest.json").write_text(json.dumps(manifest, indent=2),
                                         encoding="utf-8")
        if self.privacy == "privado":
            for f in ("index.tv", "metadata.jsonl.gz", "manifest.json"):
                os.chmod(d / f, 0o600)
        return manifest


def export_guard(manifest: dict) -> None:
    """Refuse to publish a private corpus index. Fail closed."""
    if manifest.get("privacidad") != "publico":
        raise PermissionError(
            f"corpus {manifest.get('corpus')} es privado: no se publica")
