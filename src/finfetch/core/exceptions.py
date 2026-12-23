"""FinFetch domain exceptions."""
class FinFetchError(Exception):
    """Base exception for errors raised by FinFetch."""


class UnsupportedSourceError(FinFetchError, ValueError):
    """Raised when no adapter exists for a requested source or dataset."""
