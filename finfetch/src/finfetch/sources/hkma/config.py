"""Shared HKMA endpoint and metric definitions."""
from pathlib import Path

HEADERS = {"User-Agent": "Mozilla/5.0 (research / payment-card-stats script)"}
PRESS_API = "https://api.hkma.gov.hk/public/press-releases"
TITLE_FILTER = "Statistics of Payment Cards"

# Row labels in the annex PDF → column names
LABELS = {
    "cards_k":            r"Total number of credit cards in circulation",
    "cc_txn_k":           r"Total number of credit card transactions",
    "cc_retail_txn_k":    r"of which\s+Retail sales",
    "cc_hk_txn_k":        r"Hong Kong spending",
    "cc_overseas_txn_k":  r"Overseas spending",
    "cash_adv_txn_k":     r"Cash advances",
    "cc_value_hkd_mn":    r"Total value of credit card transactions",
    "dc_txn_k":           r"Total number of debit card transactions",
    "dc_value_hkd_mn":    r"Total value of debit card transactions",
}


METRIC_COLS = list(LABELS)
COLUMNS = ["quarter", *METRIC_COLS, "source_url", "updated_at"]
