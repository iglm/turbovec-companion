"""turbovec-companion — búsqueda semántica local del catálogo de la casa."""

from .catalog import CatalogIndex, load_catalog, stable_id
from .corpora import CorpusIndex, export_guard, ingest_csv, ingest_markdown
from .embeddings import FastEmbedEmbedder, HashingEmbedder, embed, get_embedder, tokens
from .hybrid import HybridIndex, rrf_fuse, score_fuse
from .upstream_guards import load_metadata, validate_index_params

__all__ = ["CatalogIndex", "CorpusIndex", "HybridIndex", "rrf_fuse", "score_fuse", "export_guard", "ingest_csv", "ingest_markdown", "load_catalog", "stable_id", "embed", "tokens", "HashingEmbedder", "FastEmbedEmbedder", "get_embedder", "load_metadata", "validate_index_params"]
__version__ = "0.5.0"
