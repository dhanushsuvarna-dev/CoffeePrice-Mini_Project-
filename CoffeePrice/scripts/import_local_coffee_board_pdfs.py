"""Import manually downloaded Coffee Board PDFs from a local folder."""

import argparse
from datetime import date
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from database import get_db_connection  # noqa: E402
from services.coffee_board_pdf import extract_market_prices  # noqa: E402
from services.monthly_market_csv import (  # noqa: E402
    rebuild_monthly_local_training_csv,
    rebuild_monthly_market_csv,
)


DEFAULT_PDF_FOLDER = PROJECT_ROOT / "data" / "coffee_board_manual_pdfs"


def _report_date_from_filename(pdf_path):
    """Require a YYYY-MM-DD filename so publication dates are not guessed."""
    try:
        return date.fromisoformat(pdf_path.stem)
    except ValueError as exc:
        raise ValueError("PDF filename must be the report date, e.g. 2026-12-04.pdf") from exc


def _save_observations(connection, cursor, observations):
    if not observations:
        return
    cursor.executemany(
        """INSERT INTO coffee_market_prices
               (market_type, coffee_type, product_form, price_low, price_high,
                unit, source, recorded_at, report_date)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
           ON DUPLICATE KEY UPDATE
               price_low=VALUES(price_low),
               price_high=VALUES(price_high),
               unit=VALUES(unit),
               source=VALUES(source),
               recorded_at=VALUES(recorded_at)""",
        observations,
    )
    connection.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Parse manually downloaded Coffee Board PDFs and import them into MySQL."
    )
    parser.add_argument(
        "--folder",
        type=Path,
        default=DEFAULT_PDF_FOLDER,
        help=f"Folder to scan recursively (default: {DEFAULT_PDF_FOLDER})",
    )
    args = parser.parse_args()

    if not args.folder.is_dir():
        parser.error(f"PDF folder does not exist: {args.folder}")
    pdf_files = sorted(args.folder.rglob("*.pdf"))
    if not pdf_files:
        parser.error(f"No PDF files found under: {args.folder}")

    imported_files = 0
    imported_rows = 0
    errors = []
    pending_observations = []
    pending_files = 0
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        for index, pdf_path in enumerate(pdf_files, start=1):
            try:
                report_date = _report_date_from_filename(pdf_path)
                observations = extract_market_prices(
                    pdf_path.read_bytes(), report_date, include_ico=False
                )
                if len(observations) < 4:
                    print(
                        f"Warning: {pdf_path.name} has only {len(observations)} valid "
                        "Karnataka product categories; invalid/missing ranges are skipped.",
                        flush=True,
                    )
                pending_observations.extend(observations)
                pending_files += 1
                imported_files += 1
                imported_rows += len(observations)
            except Exception as exc:
                errors.append(f"{pdf_path}: {exc}")

            # Commit every 25 parsed PDFs so a stopped run can safely resume.
            if pending_files >= 25:
                _save_observations(connection, cursor, pending_observations)
                pending_observations.clear()
                pending_files = 0
            if index % 25 == 0 or index == len(pdf_files):
                print(
                    f"Processed {index}/{len(pdf_files)} PDFs; "
                    f"parsed {imported_files}, errors {len(errors)}.",
                    flush=True,
                )

        _save_observations(connection, cursor, pending_observations)
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()

    snapshots = rebuild_monthly_market_csv()
    training_rows = rebuild_monthly_local_training_csv()
    print(f"PDF files imported/refreshed: {imported_files}")
    print(f"Database rows imported/refreshed: {imported_rows}")
    print(f"Monthly snapshot rows refreshed: {snapshots}")
    print(f"Monthly local training rows refreshed: {training_rows}")
    print(f"PDF folder scanned: {args.folder.resolve()}")
    if errors:
        print(f"PDF files skipped due to errors: {len(errors)}")
        for error in errors[:25]:
            print(f"- {error}")
        if len(errors) > 25:
            print(f"... plus {len(errors) - 25} more errors.")


if __name__ == "__main__":
    main()
