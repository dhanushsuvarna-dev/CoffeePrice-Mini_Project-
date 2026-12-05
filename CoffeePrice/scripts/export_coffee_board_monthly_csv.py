"""Rebuild the monthly Coffee Board snapshot CSV from MySQL market prices."""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from services.monthly_market_csv import (  # noqa: E402
    OUTPUT_PATH,
    rebuild_monthly_market_csv,
)


if __name__ == "__main__":
    count = rebuild_monthly_market_csv()
    print(f"Monthly Coffee Board CSV refreshed: {count} category/month snapshots.")
    print(f"File: {OUTPUT_PATH}")
