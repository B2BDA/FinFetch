"""Convenience reader for FinFetch output datasets."""
from pathlib import Path
from .writers import load_dataset


def load(path, output_format="parquet"):
    """Load a FinFetch output file as a pandas DataFrame.

    Parameters
    ----------
    path : str or pathlib.Path
        Output file path, typically ``summary["output_path"]``.
    output_format : str, default="parquet"
        One of parquet, csv, excel or duckdb.
    """
    return load_dataset(Path(path), output_format)
