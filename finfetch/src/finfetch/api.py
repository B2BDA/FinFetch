"""Public Python interface for configuring and running FinFetch jobs."""
from pathlib import Path
from typing import Any

from .core.pipeline import run as _run


class FinFetch:
    """Configure and execute a FinFetch data-ingestion job.

    Parameters
    ----------
    source : str, default="hkma"
        Provider adapter to use. Only ``"hkma"`` is implemented currently.
    dataset : str, default="payment_cards"
        Dataset exposed by the selected provider. Currently HKMA supports
        ``"payment_cards"``.
    workdir : str or pathlib.Path, default="."
        Root working directory. FinFetch creates ``data/`` and ``pdfs/`` here.
    workers : int, default=4
        Maximum number of concurrent release download/parse tasks. Must be >= 1.
    max_pages : int, default=8
        Maximum number of HKMA API pages scanned during release discovery.
    progress : bool, default=True
        Display a tqdm progress bar in a terminal or notebook.

    Notes
    -----
    The package separates source adapters from the shared pipeline so new
    providers can be added without moving or duplicating storage components.
    """

    def __init__(
        self,
        source: str = "hkma",
        dataset: str = "payment_cards",
        workdir: str | Path = ".",
        workers: int = 4,
        max_pages: int = 8,
        progress: bool = True,
    ) -> None:
        self.source = str(source).lower().strip()
        self.dataset = str(dataset).lower().strip()
        self.workdir = Path(workdir)
        self.workers = workers
        self.max_pages = max_pages
        self.progress = progress

        if workers < 1 or max_pages < 1:
            raise ValueError("workers and max_pages must be positive")
        if self.source != "hkma" or self.dataset != "payment_cards":
            raise ValueError(
                "Currently supported source/dataset: hkma/payment_cards"
            )

    def run(self, output_format: str = "parquet", force: bool = False) -> dict[str, Any]:
        """Execute the configured ingestion job.

        Parameters
        ----------
        output_format : str, default="parquet"
            Dataset format: ``"parquet"``, ``"csv"``, ``"excel"`` or ``"duckdb"``.
        force : bool, default=False
            Reprocess every discovered release, bypass the local PDF cache and
            refresh overlapping quarter values in the saved dataset.

        Returns
        -------
        dict[str, Any]
            Summary containing output paths, release/quarter counts and errors.
        """
        return _run(
            format=output_format,
            workdir=self.workdir,
            workers=self.workers,
            max_pages=self.max_pages,
            force=force,
            progress=self.progress,
            source=self.source,
            dataset=self.dataset,
        )
