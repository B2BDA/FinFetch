"""Discover HKMA payment-card press releases."""
import logging
from .client import create_session
from .config import PRESS_API, TITLE_FILTER

log = logging.getLogger(__name__)

def discover_releases(max_pages: int = 8, pagesize: int = 50) -> list[dict]:
    """Fetch up to max_pages of English releases; return matching records newest first."""
    if max_pages < 1 or pagesize < 1:
        raise ValueError("max_pages and pagesize must be positive")
    results = []
    with create_session() as s:
        for page in range(max_pages):
            r = s.get(PRESS_API, params={"lang": "en", "offset": page * pagesize,
                                          "pagesize": pagesize}, timeout=30)
            r.raise_for_status()
            payload = r.json()
            if not payload.get("header", {}).get("success"):
                raise RuntimeError(f"HKMA API error: {payload.get('header')}")
            records = payload.get("result", {}).get("records", [])
            for rec in records:
                if TITLE_FILTER in (rec.get("title") or ""):
                    results.append({k: rec.get(k) for k in ("title", "link", "date")})
            if len(records) < pagesize:
                break
        else:
            log.warning("Reached max_pages=%d; older releases may be missing", max_pages)
    return sorted(results, key=lambda x: x["date"] or "", reverse=True)
