"""Typed data models shared by FinFetch components."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Release:
    """Normalized release metadata from a data provider."""
    title: str | None
    url: str
    date: str | None
