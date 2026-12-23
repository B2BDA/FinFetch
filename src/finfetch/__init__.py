"""FinFetch: an extensible public-data ingestion toolkit."""
from .api import FinFetch
from .core.pipeline import run

__version__ = "0.4.0"
__all__ = ["FinFetch", "run"]
