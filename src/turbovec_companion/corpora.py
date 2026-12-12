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

from .embeddings import embed, validate_index_params

SECRET_RE = re.compile(
    r"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{20,}"
    r"|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|(?:api[_-]?key|token|password|contraseña)\s*[:=]\s*\S{8,})",
    re.IGNORECASE,
)
# Columns never embedded nor stored for district/private tabular data.
DROP_COLS = re.compile(
    r"nombre|apellido|caficultor|documento|cedula|cédula|telefono|teléfono"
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
                 dim: int = 384, bit_width: int = 4):
        if privacy not in ("publico", "privado"):
            raise ValueError("privacy must be publico|privado")
        if not docs:
            raise ValueError(f"corpus {corpus}: no documents")
        ids = [d["id"] for d in docs]
        if len(set(ids)) != len(ids):
            raise ValueError(f"corpus {corpus}: duplicate ids, fail closed")
        validate_index_params(dim, bit_width)
        from turbovec import IdMapIndex
        self.corpus, self.privacy, self.docs, self.dim = corpus, privacy, docs, dim
        self.by_id = {d["id"]: d for d in docs}
        self.vectors = embed([d["texto"] for d in docs], dim=dim)
        if not np.isfinite(self.vectors).all():
            raise ValueError("non-finite embedding")
        self.index = IdMapIndex(dim=dim, bit_width=bit_width)
        self.index.add_with_ids(self.vectors, np.array(ids, dtype=np.uint64))

    def search(self, query: str, k: int = 5) -> list[dict]:
        q = embed([query], dim=self.dim)
        scores, ids = self.index.search(q, k=min(k, len(self.docs)))
        return [{"id": int(i), "score": round(float(s), 4), "titulo": self.by_id[int(i)]["titulo"],
                 "fuente": self.by_id[int(i)]["fuente"],
                 "extracto": self.by_id[int(i)]["texto"][:220]}
                for s, i in zip(scores[0], ids[0])]

    def audit(self, queries: list[str], k: int = 10) -> dict:
        recalls, lat = [], []
        for query in queries:
            t0 = time.perf_counter()
            got = [r["id"] for r in self.search(query, k=k)]
            lat.append((time.perf_counter() - t0) * 1000)
            q = embed([query], dim=self.dim)[0]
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
        with open(d / "metadata.jsonl", "w", encoding="utf-8") as fh:
            for doc in self.docs:
                fh.write(json.dumps({k: doc[k] for k in ("id", "fuente", "titulo")},
                                    ensure_ascii=False) + "\n")
        manifest = {"corpus": self.corpus, "privacidad": self.privacy,
                    "n": len(self.docs), "dim": self.dim,
                    "rechazados_secreto": rejected,
                    "index_bytes": (d / "index.tv").stat().st_size,
                    "metadata_bytes": (d / "metadata.jsonl").stat().st_size,
                    "float32_bytes": int(self.vectors.nbytes)}
        (d / "manifest.json").write_text(json.dumps(manifest, indent=2),
                                         encoding="utf-8")
        return manifest


def export_guard(manifest: dict) -> None:
    """Refuse to publish a private corpus index. Fail closed."""
    if manifest.get("privacidad") != "publico":
        raise PermissionError(
            f"corpus {manifest.get('corpus')} es privado: no se publica")
