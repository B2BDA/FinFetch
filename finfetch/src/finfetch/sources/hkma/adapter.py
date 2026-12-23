"""HKMA payment-card source adapter used by the core pipeline."""
from .discovery import discover_releases
from .parser import scrape_release


class HKMAPaymentCardsSource:
    """Provide discovery and parsing operations for the HKMA payment-card dataset."""
    name = "hkma"
    dataset = "payment_cards"

    def discover(self, max_pages):
        """Discover matching press releases."""
        return discover_releases(max_pages=max_pages)

    def scrape(self, release_url, pdf_dir, force=False):
        """Download/cache and parse one release."""
        return scrape_release(release_url, pdf_dir, force=force)
