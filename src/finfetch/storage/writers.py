"""Read and write the selected dataset format."""
import logging
from pathlib import Path
from uuid import uuid4

import pandas as pd

from ..sources.hkma.config import COLUMNS

log = logging.getLogger(__name__)
FORMATS = {"parquet": ".parquet", "csv": ".csv", "excel": ".xlsx", "duckdb": ".duckdb"}


def load_dataset(path: Path, fmt: str) -> pd.DataFrame:
    """Read the selected output, or return an empty frame if it does not exist."""
    if not path.exists():
        return pd.DataFrame(columns=COLUMNS)
    if fmt == "parquet":
        df = pd.read_parquet(path)
    elif fmt == "csv":
        df = pd.read_csv(path)
    elif fmt == "excel":
        df = pd.read_excel(path)
    elif fmt == "duckdb":
        import duckdb
        con = duckdb.connect(str(path), read_only=True)
        try:
            df = con.execute("SELECT * FROM payment_card_stats").fetchdf()
        finally:
            con.close()
    else:
        raise ValueError(f"Unknown format: {fmt}")
    if not set(COLUMNS).issubset(df.columns):
        raise ValueError(f"Missing columns in {path}")
    return df[COLUMNS]


def save_dataset(df: pd.DataFrame, path: Path, fmt: str) -> None:
    """Write a full snapshot via a temporary file in the destination directory."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.stem}-{uuid4().hex}{path.suffix}")
    try:
        if fmt == "parquet":
            df.to_parquet(tmp, index=False, compression="zstd")
        elif fmt == "csv":
            df.to_csv(tmp, index=False)
        elif fmt == "excel":
            df.to_excel(tmp, index=False, engine="openpyxl")
        elif fmt == "duckdb":
            import duckdb
            con = duckdb.connect(str(tmp))
            try:
                con.register("incoming", df)
                con.execute("CREATE TABLE payment_card_stats AS SELECT * FROM incoming")
            finally:
                con.close()
        else:
            raise ValueError(f"Unknown format: {fmt}")
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)
    log.info("Saved %d rows to %s", len(df), path)
