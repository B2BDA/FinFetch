"""Extract quarterly metrics from HKMA payment-card annex PDFs."""
import logging
import re
from pathlib import Path
import pdfplumber
from .config import LABELS
from .downloader import download_pdf

log = logging.getLogger(__name__)
NUM = re.compile(r"(?<![\w.+\-'(/])\d{1,3}(?:,\d{3})*(?:\.\d+)?(?![\d%])")

def parse_annex(text: str) -> dict[str, dict]:
    """Extract up to three quarter columns using the original label-based approach.

    Raises ValueError if a metric or quarter header cannot be identified.
    """
    quarters = []
    for q, yy in re.findall(r"Q([1-4])\s?(\d{2})", text):
        key = f"20{yy}Q{q}"
        if key not in quarters:
            quarters.append(key)
        if len(quarters) == 3:
            break
    if not quarters:
        raise ValueError("No quarter headers found")
    out = {q: {} for q in quarters}
    lines = text.splitlines()
    for metric, pattern in LABELS.items():
        for i, line in enumerate(lines):
            if not re.search(pattern, line):
                continue
            def numbers(s: str) -> list[float]:
                """Read numeric tokens, correcting spaced thousands separators."""
                s = re.sub(r"(\d) ,(\d)", r"\1,\2", s)
                return [float(m.group().replace(",", "")) for m in NUM.finditer(s)]
            vals = numbers(line)
            if len(vals) < len(quarters) and i + 1 < len(lines):
                vals = numbers(line + " " + lines[i + 1])
            if len(vals) >= len(quarters):
                for q, v in zip(quarters, vals):
                    out[q][metric] = v
                break
        else:
            raise ValueError(f"Missing metric: {metric}")
    return out

def scrape_release(page_url: str, pdf_dir: Path, force: bool = False) -> dict[str, dict]:
    """Save the release annex and extract its quarterly metrics."""
    path = download_pdf(page_url, pdf_dir, force=force)
    with pdfplumber.open(path) as pdf:
        text = "\n".join(p.extract_text() or "" for p in pdf.pages)
    return parse_annex(text)
