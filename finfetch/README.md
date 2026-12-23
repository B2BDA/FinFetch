# FinFetch

**Discover → download → parse → store.** FinFetch is a small, extensible Python data-ingestion toolkit. Its first source adapter collects HKMA payment-card statistics from public press-release annex PDFs. The source-adapter design keeps provider-specific work separate from shared ingestion and storage components, so additional sources can be added later.

> **Current support:** HKMA → payment-card statistics. The architecture is multi-source-ready, but RBI, World Bank and other providers are examples of possible future adapters, not currently implemented integrations.

## At a glance

```mermaid
flowchart TD
    A[Start FinFetch] --> B[Discover HKMA releases]
    B --> C{Release URL already
    processed successfully?}
    C -- Yes --> D[Skip release]
    C -- No / force --> E[Submit to worker pool]
    E --> F[Open release page]
    F --> G{PDF already cached?}
    G -- Yes --> H[Reuse saved PDF]
    G -- No --> I[Download PDF to pdfs/]
    H --> J[Extract PDF text]
    I --> J
    J --> K[Parse quarterly metrics]
    K --> L[Merge results in release order]
    L --> M[Write one dataset snapshot]
    M --> N[Update successful-release manifest]
    D --> O[Finish and show run summary]
    N --> O
```

### What happens, in plain language?

1. **Discover:** FinFetch asks the HKMA public API for recent press releases matching the payment-card statistics title.
2. **Check history:** A small JSON manifest records release URLs that were processed successfully. Successful, unchanged releases are skipped on normal runs.
3. **Work in parallel:** New or previously failed releases are assigned to a configurable number of worker threads.
4. **Keep source PDFs:** Each release page is checked for its annex PDF. A URL-derived filename lets FinFetch reuse a previously downloaded PDF.
5. **Extract:** `pdfplumber` reads the PDF text and the HKMA parser extracts the quarterly metrics.
6. **Combine:** Results are merged in discovery order, not worker completion order, so the newest release wins when releases overlap.
7. **Save:** The complete dataset is written once in the chosen format. The manifest is updated after the dataset write succeeds.

## Quick start

### 1. Install

Using **uv**:

```bash
uv venv
# Activate the environment, then:
uv pip install -e ".[notebook]"
```

Using **pip**:

```bash
python -m venv .venv
# Activate the environment, then:
python -m pip install --upgrade pip
python -m pip install -e ".[notebook]"
```

For terminal-only use, install `-e .` without the optional `[notebook]` extra.

### 2. Run once

```bash
finfetch
```

This uses the defaults: HKMA payment-card statistics, four workers, eight discovery pages, a progress bar, and Parquet output. Generated files are placed in the current working directory under `data/` and `pdfs/`.

### 3. Choose another output format

```bash
finfetch --format csv
finfetch --format excel
finfetch --format duckdb
```

Supported formats: `parquet` (default), `csv`, `excel`, `duckdb`.

### 4. Refresh everything

```bash
finfetch --force
```

`--force` reprocesses all discovered releases and bypasses the local PDF cache. Use it when you want to refresh historical values or suspect a source PDF has changed.

## Command-line parameter reference

| Option | Default | Description |
|---|---|---|
| `--source` | `hkma` | Data provider. Currently only `hkma` is implemented. |
| `--dataset` | `payment_cards` | Dataset within the provider. Currently only `payment_cards` is implemented for HKMA. |
| `--format` | `parquet` | Output type: `parquet`, `csv`, `excel` or `duckdb`. |
| `--workdir` | `.` | Root working directory. FinFetch creates `data/` and `pdfs/` inside it. |
| `--workers` | `4` | Maximum number of concurrent release download/parse tasks. Increase carefully; the source server may throttle frequent requests. |
| `--max-pages` | `8` | Maximum number of HKMA API pages checked during discovery. A larger value can find older releases but takes longer. |
| `--force` | off | Reprocess discovered releases, ignore the PDF cache and refresh overlapping quarters. |
| `--no-progress` | off | Hide the progress bar. Useful for quiet logs or scheduled jobs. |
| `--verbose`, `-v` | off | Enable debug-level logging. |
| `--help` | — | Show all available command options. |

Example with explicit settings:

```bash
finfetch --source hkma --dataset payment_cards \
  --format parquet --workdir ./hkma_output \
  --workers 6 --max-pages 12 --verbose
```

## Use FinFetch in a Jupyter notebook

The notebook API exposes a class so configuration can be reused across runs.

```python
from pathlib import Path
from finfetch import FinFetch

fetcher = FinFetch(
    source="hkma",
    dataset="payment_cards",
    workdir=Path("./hkma_output"),
    workers=4,
    max_pages=8,
    progress=True,
)

summary = fetcher.run(output_format="parquet", force=False)
summary
```

### `FinFetch(...)` constructor parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `source` | `str` | `"hkma"` | Provider adapter to use. Only `"hkma"` is implemented currently. |
| `dataset` | `str` | `"payment_cards"` | Dataset name supported by the provider. |
| `workdir` | `str \| Path` | `"."` | Root directory for generated data, manifest and downloaded PDFs. |
| `workers` | `int` | `4` | Maximum number of concurrent release processing tasks. Must be at least 1. |
| `max_pages` | `int` | `8` | Maximum HKMA API pages scanned to discover releases. Must be at least 1. |
| `progress` | `bool` | `True` | Show a `tqdm` progress bar in Jupyter or a terminal. |

### `fetcher.run(...)` parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `output_format` | `str` | `"parquet"` | Output format: `"parquet"`, `"csv"`, `"excel"` or `"duckdb"`. |
| `force` | `bool` | `False` | Reprocess every discovered release, bypass cached PDFs and refresh overlapping quarters. |

Example: save Excel instead, with a complete refresh:

```python
summary = fetcher.run(output_format="excel", force=True)
```

### Read the generated data

```python
from finfetch.storage import load

df = load(summary["output_path"], output_format="parquet")
df.head()
```

The returned `summary` dictionary includes `output_path`, `pdf_dir`, `manifest_path`, release counts, inserted/updated quarters and any release-level errors.

### Notebook dashboards

`run_scraper.ipynb` includes two data-driven Matplotlib dashboards:

1. **Payment-card trends (2×2):** cards in circulation, credit-card transaction volume/value, credit-card transaction mix, and debit-card transaction volume/value.
2. **Growth and composition (1×2):** quarter-on-quarter growth in cards and credit-card transactions, plus Hong Kong versus overseas credit-card transaction shares.

The charts use the downloaded dataset rather than hard-coded example values. QoQ growth for the first available quarter is left blank because there is no prior quarter to compare. The Hong Kong/overseas mix excludes cash advances and calculates each share against the sum of Hong Kong and overseas transaction counts. Both dashboards can optionally be saved as PNG files from the notebook.

## Output folders

```text
hkma_output/
├── data/
│   ├── payment_card_stats.parquet
│   └── release_manifest_parquet.json
└── pdfs/
    ├── <url-hash>.pdf
    └── ...
```

- **`data/payment_card_stats.*`** — consolidated dataset in the selected format.
- **`data/release_manifest_<format>.json`** — successful release URL, date, title, extracted quarters and processing timestamp. A separate manifest is maintained for each output format.
- **`pdfs/`** — retained source PDFs. Names are derived from the PDF URL so the same file can be reused.

## Incremental processing: what is skipped?

| Situation | Normal run | `force=True` / `--force` |
|---|---|---|
| Release URL is in manifest with successful status and same release date | Skip scraping | Reprocess |
| Release is new | Process | Process |
| Previous attempt failed | Retry | Retry |
| Release date changed | Reprocess | Reprocess |
| PDF file exists and is a valid PDF | Reuse local file | Download again |

Discovery still checks the configured number of API pages on each run. This intentionally avoids assuming that the first known release means all older releases have been processed. Only successful release runs are written to the manifest, and manifest updates happen after the dataset snapshot is saved.

## Project layout

```text
src/finfetch/
├── __init__.py              # Public imports and package version
├── __main__.py              # python -m finfetch entry point
├── api.py                   # FinFetch class used by notebooks
├── cli.py                   # Terminal interface
├── core/
│   ├── pipeline.py          # Orchestration and parallel execution
│   ├── models.py            # Shared data models
│   └── exceptions.py        # FinFetch exception types
├── sources/
│   └── hkma/
│       ├── adapter.py       # Connects HKMA source to the core pipeline
│       ├── client.py        # HTTP session and retry policy
│       ├── config.py        # API settings and PDF metric labels
│       ├── discovery.py     # Finds matching HKMA releases
│       ├── downloader.py    # Downloads and caches PDF files
│       └── parser.py        # Extracts quarterly metrics from PDFs
├── storage/
│   ├── manifest.py          # Reads/writes incremental processing history
│   ├── reader.py            # Loads generated datasets
│   └── writers.py           # Parquet, CSV, Excel and DuckDB support
└── utils/
    ├── logging.py           # Shared logging configuration
    └── progress.py          # tqdm progress helper
```

Provider-specific logic belongs in `sources/<provider>/`. Shared orchestration, caching/manifest handling, storage and user interfaces live outside provider folders. To add a new provider, implement an adapter with `discover()` and `scrape()` methods, then register its provider/dataset pair in the core source resolver.

## Logging and progress

```bash
finfetch --verbose
finfetch --no-progress
```

FinFetch uses Python's standard `logging` package. The progress bar uses `tqdm.auto`, which selects a suitable display for a terminal or notebook.

## Tests

```bash
python -m pip install -e ".[test]"
pytest
```

The parser tests are offline and do not contact HKMA. A live end-to-end scrape requires network access to HKMA and has not been part of the offline test suite.

## Notes and limitations

- Only the HKMA payment-card source adapter is implemented at present; the multi-source structure is an extension point, not a claim that other providers already work.
- PDF extraction is based on text labels in the HKMA annex. A material change to the PDF layout may require parser updates.
- The thread pool is intended for I/O-heavy downloading and independent PDF parsing. Dataset merging and writing are deliberately sequential to keep output deterministic and avoid concurrent file writes.
- Respect the provider's published terms and avoid excessive request concurrency.
