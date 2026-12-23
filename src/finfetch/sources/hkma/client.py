"""Retry-enabled HTTP session factory for HKMA requests."""
from requests import Session
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from .config import HEADERS


def create_session() -> Session:
    """Create a per-worker HTTP session with transient-error retries."""
    session = Session()
    session.headers.update(HEADERS)
    retry = Retry(total=3, backoff_factor=1,
                  status_forcelist=(429, 500, 502, 503, 504),
                  allowed_methods=frozenset({"GET"}),
                  respect_retry_after_header=True)
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.mount("http://", HTTPAdapter(max_retries=retry))
    return session
