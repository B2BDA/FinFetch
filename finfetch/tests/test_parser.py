"""Offline tests for parser behaviour and the public FinFetch API."""
import pytest

from finfetch import FinFetch
from finfetch.sources.hkma.parser import parse_annex


def test_missing_headers():
    """Text without quarter headers must fail clearly."""
    with pytest.raises(ValueError, match="quarter"):
        parse_annex("No data")


def test_missing_metric():
    """Quarter headers without metric rows must not produce partial output."""
    with pytest.raises(ValueError, match="Missing metric"):
        parse_annex("Q1 26 Q4 25 Q3 25")


def test_public_class_defaults():
    """The public class should expose stable, documented defaults."""
    client = FinFetch()
    assert client.source == "hkma"
    assert client.dataset == "payment_cards"
    assert client.workers == 4
    assert client.max_pages == 8
    assert client.progress is True


def test_invalid_source_is_rejected():
    """Unknown providers should fail at configuration time."""
    with pytest.raises(ValueError, match="Currently supported"):
        FinFetch(source="unknown")


def test_invalid_worker_count_is_rejected():
    """Worker count must be positive."""
    with pytest.raises(ValueError, match="positive"):
        FinFetch(workers=0)
