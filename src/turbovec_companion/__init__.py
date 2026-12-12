"""turbovec-companion — búsqueda semántica local del catálogo de la casa."""

from .catalog import CatalogIndex, load_catalog, stable_id
from .embeddings import embed, tokens

__all__ = ["CatalogIndex", "load_catalog", "stable_id", "embed", "tokens"]
__version__ = "0.1.0"
