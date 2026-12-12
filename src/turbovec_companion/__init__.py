"""turbovec-companion — búsqueda semántica local del catálogo de la casa."""

from .catalog import CatalogIndex, load_catalog, stable_id
from .corpora import CorpusIndex, export_guard, ingest_csv, ingest_markdown
from .embeddings import embed, tokens

__all__ = ["CatalogIndex", "CorpusIndex", "export_guard", "ingest_csv", "ingest_markdown", "load_catalog", "stable_id", "embed", "tokens"]
__version__ = "0.2.0"
