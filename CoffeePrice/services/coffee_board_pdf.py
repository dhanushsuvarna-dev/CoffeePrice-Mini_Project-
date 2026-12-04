"""Download the Coffee Board daily report and extract its price tables."""

from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from html.parser import HTMLParser
from io import BytesIO
import re

import pdfplumber
import requests


MARKET_INFO_URL = "https://coffeeboard.gov.in/Market_Info.aspx"
SOURCE_LOCAL = "Coffee Board Daily Market Report - Karnataka raw coffee"
SOURCE_ICO = "Coffee Board Daily Market Report - ICO indicator"
RAW_FORMS = (
    ("Arabica", "Parchment", "Arabica Parchment"),
    ("Arabica", "Cherry", "Arabica Cherry"),
    ("Robusta", "Parchment", "Robusta Parchment"),
    ("Robusta", "Cherry", "Robusta Cherry"),
)


class _HiddenFieldsParser(HTMLParser):
    """Collect ASP.NET hidden form values needed to request the daily PDF."""

    def __init__(self):
        super().__init__()
        self.fields = {}

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "input":
            return
        values = dict(attrs)
        if values.get("type", "").lower() == "hidden" and values.get("name"):
            self.fields[values["name"]] = values.get("value", "")


def download_report_pdf():
    """Submit the Coffee Board page's PDF button and return the PDF bytes."""
    session = requests.Session()
    response = session.get(MARKET_INFO_URL, timeout=30)
    response.raise_for_status()

    hidden_fields = _HiddenFieldsParser()
    hidden_fields.feed(response.text)
    form_data = hidden_fields.fields
    form_data["pdf_click"] = "Click here to view Daily report"

    pdf_response = session.post(MARKET_INFO_URL, data=form_data, timeout=45)
    pdf_response.raise_for_status()
    if not pdf_response.content.startswith(b"%PDF-"):
        raise ValueError(
            "Coffee Board did not return a PDF. Its Market Info form may have changed."
        )
    return pdf_response.content


def _cell_text(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


def _parse_report_date(text, label_pattern, label):
    match = re.search(label_pattern, text, re.IGNORECASE)
    if not match:
        raise ValueError(f"Could not find the {label} date in the Coffee Board PDF.")
    return datetime.strptime(match.group(1), "%d.%m.%Y").date()


def _tables_from_pdf(pdf_bytes):
    with pdfplumber.open(BytesIO(pdf_bytes)) as pdf:
        text_parts = []
        tables = []
        for page in pdf.pages:
            text_parts.append(page.extract_text() or "")
            tables.extend(page.extract_tables() or [])
    return "\n".join(text_parts), tables


def _extract_local_ranges(tables):
    wanted_headers = {label: index for index, (_, _, label) in enumerate(RAW_FORMS)}
    for table in tables:
        for row_index, row in enumerate(table):
            headers = {_cell_text(cell).casefold(): index for index, cell in enumerate(row)}
            if not all(label.casefold() in headers for label in wanted_headers):
                continue

            columns = {label: headers[label.casefold()] for label in wanted_headers}
            for values_row in table[row_index + 1:]:
                if max(columns.values()) >= len(values_row):
                    continue
                ranges = {}
                try:
                    for coffee_type, product_form, label in RAW_FORMS:
                        ranges[(coffee_type, product_form)] = _parse_price_range(
                            values_row[columns[label]]
                        )
                except ValueError:
                    continue
                return ranges
    raise ValueError("Could not find the four Karnataka raw coffee price ranges in the PDF.")


def _parse_price_range(value):
    match = re.search(
        r"([\d,]+(?:\.\d+)?)\s*[-–]\s*([\d,]+(?:\.\d+)?)",
        _cell_text(value),
    )
    if not match:
        raise ValueError(f"Invalid Coffee Board price range: {value!r}")
    low = Decimal(match.group(1).replace(",", ""))
    high = Decimal(match.group(2).replace(",", ""))
    if low <= 0 or high < low:
        raise ValueError(f"Invalid Coffee Board price range: {value!r}")
    return low, high


def _parse_current_value(value):
    match = re.search(r"[\d,]+(?:\.\d+)?", _cell_text(value))
    if not match:
        raise ValueError(f"Invalid Coffee Board indicator value: {value!r}")
    price = Decimal(match.group(0).replace(",", ""))
    if price <= 0:
        raise ValueError(f"Invalid Coffee Board indicator value: {value!r}")
    return price


def _extract_ico_prices(tables):
    for table in tables:
        table_text = " ".join(_cell_text(cell).casefold() for row in table for cell in row)
        if "other mild arabica" not in table_text or "robusta" not in table_text:
            continue
        for row_index, row in enumerate(table):
            units = [_cell_text(cell).casefold().replace(" ", "") for cell in row]
            inr_columns = [
                index for index, unit in enumerate(units)
                if "₹" in unit and "/kg" in unit
            ]
            if len(inr_columns) < 2:
                continue
            for values_row in table[row_index + 1:]:
                if max(inr_columns) >= len(values_row):
                    continue
                try:
                    return {
                        "Arabica": _parse_current_value(values_row[inr_columns[0]]),
                        "Robusta": _parse_current_value(values_row[inr_columns[1]]),
                    }
                except ValueError:
                    continue
    raise ValueError("Could not find ICO indicator prices quoted in INR/kg in the PDF.")


def extract_market_prices(pdf_bytes):
    """Return six normalized INR/kg observations with their own quote dates."""
    text, tables = _tables_from_pdf(pdf_bytes)
    local_date = _parse_report_date(
        text,
        r"Raw\s+Coffee\s+Price\s*\(Karnataka\)\s+as\s+on\s+(\d{2}\.\d{2}\.\d{4})",
        "Karnataka raw coffee",
    )
    ico_date = _parse_report_date(
        text,
        r"ICO\s+Group\s+Indicator\s+price\s+on\s+(\d{2}\.\d{2}\.\d{4})",
        "ICO indicator",
    )

    local_ranges = _extract_local_ranges(tables)
    ico_prices = _extract_ico_prices(tables)
    observations = []
    for (coffee_type, product_form), (low_per_bag, high_per_bag) in local_ranges.items():
        low_per_kg = (low_per_bag / Decimal("50")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        high_per_kg = (high_per_bag / Decimal("50")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        observations.append((
            "KARNATAKA_RAW", coffee_type, product_form,
            low_per_kg, high_per_kg, "INR/kg", SOURCE_LOCAL, local_date,
        ))

    for coffee_type, price_per_kg in ico_prices.items():
        observations.append((
            "ICO_INDICATOR", coffee_type, "International indicator",
            price_per_kg, price_per_kg, "INR/kg", SOURCE_ICO, ico_date,
        ))
    return observations


def fetch_market_prices():
    """Download today's report and parse local and ICO coffee prices."""
    return extract_market_prices(download_report_pdf())
