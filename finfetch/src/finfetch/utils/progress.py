"""Progress display helpers."""
from tqdm.auto import tqdm


def progress_iter(iterable, *, total: int, description: str, enabled: bool = True):
    """Wrap an iterable with a terminal- or notebook-aware progress bar."""
    return tqdm(iterable, total=total, desc=description, disable=not enabled)
