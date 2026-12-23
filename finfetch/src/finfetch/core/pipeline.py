"""Orchestrate incremental discovery, parallel extraction and storage."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import logging
from pathlib import Path

import pandas as pd

from ..sources.hkma.adapter import HKMAPaymentCardsSource
from ..sources.hkma.config import COLUMNS, METRIC_COLS
from ..storage.manifest import load_manifest, save_manifest
from ..storage.writers import FORMATS, load_dataset, save_dataset
from ..utils.progress import progress_iter

log = logging.getLogger(__name__)


def _get_source(source: str, dataset: str):
    """Resolve a configured source and dataset to an adapter instance."""
    if source == "hkma" and dataset == "payment_cards":
        return HKMAPaymentCardsSource()
    raise ValueError(
        f"Unsupported source/dataset combination: {source!r}/{dataset!r}. "
        "Currently supported: hkma/payment_cards."
    )


def run(
    format: str = "parquet",
    workdir: str | Path = ".",
    workers: int = 4,
    max_pages: int = 8,
    force: bool = False,
    progress: bool = True,
    source: str = "hkma",
    dataset: str = "payment_cards",
) -> dict:
    """Run an incremental data-ingestion job and return a summary dictionary.

    Parameters
    ----------
    format : str, default="parquet"
        Output format: parquet, csv, excel or duckdb.
    workdir : str or pathlib.Path, default="."
        Root folder for generated ``data/`` and ``pdfs/`` directories.
    workers : int, default=4
        Maximum concurrent release download/parse tasks.
    max_pages : int, default=8
        Maximum HKMA API pages to inspect during release discovery.
    force : bool, default=False
        Reprocess all discovered releases and bypass PDF caching.
    progress : bool, default=True
        Display a tqdm progress bar when true.
    source : str, default="hkma"
        Provider identifier. Currently only ``hkma`` is supported.
    dataset : str, default="payment_cards"
        Dataset identifier supported by the selected provider.

    Returns
    -------
    dict
        Run summary containing output paths, counts, touched quarters and errors.
    """
    if format not in FORMATS:
        raise ValueError(f"Unsupported format {format!r}; choose from {tuple(FORMATS)}")
    if workers < 1 or max_pages < 1:
        raise ValueError("workers and max_pages must be positive")

    adapter = _get_source(source, dataset)
    base_dir = Path(workdir)
    data_path = base_dir / "data" / ("payment_card_stats" + FORMATS[format])
    pdf_dir = base_dir / "pdfs"
    manifest_path = base_dir / "data" / f"release_manifest_{format}.json"

    previous = load_dataset(data_path, format)
    rows_by_quarter = {row["quarter"]: row for row in previous.to_dict("records")}
    known_quarters = set(rows_by_quarter)
    manifest = load_manifest(manifest_path) if data_path.exists() and manifest_path.exists() else {}

    releases = adapter.discover(max_pages=max_pages)
    pending_indices: list[int] = []
    seen_urls: set[str] = set()
    skipped = 0
    for index, release in enumerate(releases):
        url = release["link"]
        if url in seen_urls:
            continue
        seen_urls.add(url)
        cached = manifest.get(url, {})
        if (
            not force
            and cached.get("status") == "success"
            and cached.get("date") == release.get("date")
        ):
            skipped += 1
        else:
            pending_indices.append(index)

    log.info(
        "Discovered %d unique releases: %d cached, %d pending; workers=%d",
        len(seen_urls), skipped, len(pending_indices), workers,
    )
    results: dict[int, dict] = {}
    errors: list[str] = []
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {
            executor.submit(adapter.scrape, releases[index]["link"], pdf_dir, force=force): index
            for index in pending_indices
        }
        for future in progress_iter(
            as_completed(futures), total=len(futures),
            description="Processing releases", enabled=progress,
        ):
            index = futures[future]
            try:
                results[index] = future.result()
            except Exception as exc:  # Keep failures out of the manifest so they retry next run.
                message = f"{releases[index]['link']}: {exc}"
                errors.append(message)
                log.exception("Release processing failed: %s", message)

    # Deterministic merge: newest discovered release wins when quarters overlap.
    touched: list[str] = []
    inserted = updated = 0
    processed_at = datetime.now(timezone.utc).isoformat()
    seen_quarters: set[str] = set()
    for index in sorted(results):
        for quarter, metrics in results[index].items():
            if quarter in seen_quarters:
                continue
            seen_quarters.add(quarter)
            if quarter in known_quarters and not force:
                continue
            if quarter in known_quarters:
                updated += 1
            else:
                inserted += 1
            rows_by_quarter[quarter] = {
                "quarter": quarter,
                **{metric: metrics.get(metric) for metric in METRIC_COLS},
                "source_url": releases[index]["link"],
                "updated_at": processed_at,
            }
            touched.append(quarter)

    frame = pd.DataFrame(
        [rows_by_quarter[key] for key in sorted(rows_by_quarter)], columns=COLUMNS
    )
    if touched or not data_path.exists():
        save_dataset(frame, data_path, format)

    # Mark only successful jobs, and only after the data snapshot has been written.
    if results:
        for index, metrics in results.items():
            release = releases[index]
            manifest[release["link"]] = {
                "status": "success",
                "date": release.get("date"),
                "title": release.get("title"),
                "quarters": sorted(metrics),
                "processed_at": processed_at,
            }
        save_manifest(manifest_path, manifest)

    return {
        "releases_found": len(seen_urls),
        "releases_skipped": skipped,
        "releases_processed": len(results),
        "quarters_inserted": inserted,
        "quarters_updated": updated,
        "quarters_touched": sorted(touched),
        "errors": errors,
        "output_path": str(data_path),
        "pdf_dir": str(pdf_dir),
        "manifest_path": str(manifest_path),
        "source": source,
        "dataset": dataset,
    }
