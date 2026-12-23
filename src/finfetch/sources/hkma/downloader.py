"""Find, download and cache HKMA annex PDFs."""
import logging
import re
from pathlib import Path
from urllib.parse import urljoin, urlparse
from hashlib import sha256
from tempfile import NamedTemporaryFile
from bs4 import BeautifulSoup
from .client import create_session

log = logging.getLogger(__name__)

def find_pdf_url(html: str, page_url: str) -> str:
    """Select the annex PDF link from a release page, preferring annex/a1 names."""
    soup = BeautifulSoup(html, "html.parser")
    links = [urljoin(page_url, a["href"]) for a in soup.find_all("a", href=True)
             if urlparse(a["href"]).path.lower().endswith(".pdf")]
    if not links:
        raise ValueError(f"No PDF link found: {page_url}")
    preferred = [u for u in links if re.search(r"a1\.pdf|annex", u, re.I)]
    return (preferred or links)[0]

def download_pdf(page_url: str, pdf_dir: Path, force: bool = False) -> Path:
    """Download an annex into pdf_dir, using a URL hash to avoid filename collisions."""
    pdf_dir.mkdir(parents=True, exist_ok=True)
    with create_session() as s:
        r = s.get(page_url, timeout=30)
        r.raise_for_status()
        url = find_pdf_url(r.text, r.url)
        name = sha256(url.encode()).hexdigest()[:20] + ".pdf"
        path = pdf_dir / name
        if not force and path.exists():
            with path.open("rb") as cached:
                if b"%PDF-" in cached.read(1024):
                    log.debug("Reusing cached PDF %s", path)
                    return path
        r = s.get(url, timeout=60)
        r.raise_for_status()
        data = r.content
        if b"%PDF-" not in data[:1024]:
            raise ValueError(f"Response is not a PDF: {url}")
        # Write to a temporary file before replacing, so failures do not leave partial PDFs.
        with NamedTemporaryFile(dir=pdf_dir, delete=False) as tmp:
            tmp.write(data)
            tmp_path = Path(tmp.name)
        try:
            tmp_path.replace(path)
        finally:
            tmp_path.unlink(missing_ok=True)
    log.debug("Saved %s from %s", path, url)
    return path
