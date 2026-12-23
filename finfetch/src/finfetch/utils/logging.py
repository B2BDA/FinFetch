"""Consistent logging configuration for CLI and notebook sessions."""
import logging


def configure_logging(level=logging.INFO):
    """Configure the standard FinFetch console log format."""
    logging.basicConfig(level=level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
