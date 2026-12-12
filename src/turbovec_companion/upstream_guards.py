"""Companion-side mitigations for open upstream turbovec issues.

We do not wait for the maintainer when a guard belongs in our layer:
- #561/#543/#568: only bit_width 2 or 4 (3 is a worse 4; 1 unsupported;
  invalid widths never reach the Rust search path).
- #309: reject weak-block dims (largest power-of-two divisor < 64),
  where sparse/hashing recall falls off a cliff; 256/384/512 are fine.
- #569/#336: serialize search() per index (concurrent search can
  deadlock on the staged 4-bit route; the rayon pool caps it anyway).
- #571: add in bounded chunks so retained scratch stays small.
- #425/#427/#572: metadata sidecar is ids + display metadata only,
  streamed gzip JSONL (never a whole-payload string in memory).
"""
from __future__ import annotations

import gzip
import hashlib
import json
import threading
from pathlib import Path

import numpy as np

SUPPORTED_BIT_WIDTHS = (2, 4)
MIN_BLOCK = 64
ADD_CHUNK_ROWS = 1024


def validate_index_params(dim: int, bit_width: int) -> None:
    # Types first: 2.0 == 2 would slip through `in`, and a float dim
    # would die later with a cryptic TypeError in the block arithmetic.
    for name, value in (("dim", dim), ("bit_width", bit_width)):
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"{name} debe ser entero, no {type(value).__name__}: {value!r}")
    if bit_width not in SUPPORTED_BIT_WIDTHS:
        raise ValueError(
            f"bit_width={bit_width} no soportado: usar 2 o 4 "
            "(3 ocupa como 4 con peor recall, upstream #561; "
            "1-bit no existe, upstream #568)")
    if dim <= 0 or dim % 8:
        raise ValueError("dim must be a positive multiple of 8")
    block = dim & -dim  # largest power-of-two divisor
    if block < MIN_BLOCK:
        raise ValueError(
            f"dim={dim} tiene bloque débil {block} (<{MIN_BLOCK}): "
            "recall cae en datos dispersos/hashing (upstream #309); "
            "usar 256, 384 o 512")


def validate_k(k: int, *, minimum: int = 0) -> None:
    """Reject negative/non-integer k here, with our message.

    Without this, search(k=-1) reached turbovec as k*oversample and the
    error leaked the internal oversample ("got -4") instead of naming
    the caller's mistake (own friction, reproduced 2026-12-12).
    """
    if isinstance(k, bool) or not isinstance(k, int) or k < minimum:
        raise ValueError(f"k debe ser entero >= {minimum}, no {k!r}")


def chunked_add(index, vectors: np.ndarray, ids: np.ndarray,
                chunk_rows: int = ADD_CHUNK_ROWS) -> None:
    """Bounded adds: retained add/scratch buffers stay chunk-sized (#571)."""
    if chunk_rows <= 0:
        raise ValueError("chunk_rows must be positive")
    for start in range(0, len(ids), chunk_rows):
        index.add_with_ids(
            np.ascontiguousarray(vectors[start:start + chunk_rows]),
            np.ascontiguousarray(ids[start:start + chunk_rows]))


class SerializedSearch:
    """One search at a time per index (#569 deadlock, #336 pool ceiling)."""

    def __init__(self, index):
        self._index = index
        self._lock = threading.Lock()

    def search(self, query, k: int, allowlist=None):
        with self._lock:
            if allowlist is not None:
                return self._index.search(query, k=k, allowlist=allowlist)
            return self._index.search(query, k=k)

    def sync(self, path: str) -> None:
        with self._lock:
            self._index.sync(path)


def write_metadata_gz(rows, directory: str | Path,
                      fields: tuple[str, ...]) -> Path:
    """Stream ids+metadata only, gzip JSONL; no full text, no 2x peak."""
    d = Path(directory)
    path = d / "metadata.jsonl.gz"
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps({f: row[f] for f in fields},
                                ensure_ascii=False) + "\n")
    return path


def load_metadata(directory: str | Path) -> list[dict]:
    """Read metadata.jsonl.gz (new) or metadata.jsonl (legacy), streamed."""
    d = Path(directory)
    gz, plain = d / "metadata.jsonl.gz", d / "metadata.jsonl"
    if gz.exists():
        with gzip.open(gz, "rt", encoding="utf-8") as fh:
            return [json.loads(ln) for ln in fh if ln.strip()]
    if plain.exists():
        with open(plain, encoding="utf-8") as fh:
            return [json.loads(ln) for ln in fh if ln.strip()]
    raise FileNotFoundError(f"sin sidecar de metadatos en {d}")


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()
