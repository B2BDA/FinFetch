from finfetch.sources.hkma.downloader import find_pdf_url


def test_find_pdf_url_prefers_annex_link():
    html = """
    <html><body>
      <a href="/files/press-release.pdf">Press release</a>
      <a href="/files/annex/a1.pdf">Annex</a>
    </body></html>
    """
    assert find_pdf_url(html, "https://example.com/release/") == (
        "https://example.com/files/annex/a1.pdf"
    )


def test_find_pdf_url_raises_when_no_pdf_exists():
    import pytest

    with pytest.raises(ValueError, match="No PDF link found"):
        find_pdf_url("<html><body>No files</body></html>", "https://example.com/release/")
