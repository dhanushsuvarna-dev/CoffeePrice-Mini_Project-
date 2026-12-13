"""Download the Coffee Board daily report and extract its price tables."""

from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from html import unescape
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path
import re
import time

import pdfplumber
import requests


MARKET_INFO_URL = "https://coffeeboard.gov.in/Market_Info.aspx"
ARCHIVES_URL = "https://coffeeboard.gov.in/Market_Info_Archives.aspx"
SOURCE_LOCAL = "Coffee Board Daily Market Report - Karnataka raw coffee"
SOURCE_ICO = "Coffee Board Daily Market Report - ICO indicator"
PROJECT_ROOT = Path(__file__).resolve().parents[1]
PDF_ARCHIVE_DIR = PROJECT_ROOT / "data" / "coffee_board_pdfs"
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


class _PostbackLinksParser(HTMLParser):
    """Collect visible ASP.NET postback links from Coffee Board archive pages."""

    def __init__(self):
        super().__init__()
        self.links = []
        self.current = None

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            values = dict(attrs)
            self.current = {"href": values.get("href", ""), "text": []}

    def handle_data(self, data):
        if self.current is not None:
            self.current["text"].append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "a" and self.current is not None:
            self.current["text"] = " ".join(self.current["text"]).strip()
            self.links.append(self.current)
            self.current = None


def download_report_pdf():
    """Submit the Coffee Board page's PDF button and return the PDF bytes."""
    pdf_bytes, _ = download_report_pdf_with_date()
    return pdf_bytes


def _report_date_from_market_page(page_text):
    visible_text = unescape(re.sub(r"<[^>]+>", " ", page_text))
    match = re.search(
        r"\b(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\s+"
        r"([A-Za-z]+\s+\d{1,2},\s+\d{4})\b",
        visible_text,
        re.IGNORECASE,
    )
    if not match:
        raise ValueError("Could not find the current report date on Coffee Board's Market Info page.")
    return datetime.strptime(match.group(1), "%B %d, %Y").date()


def download_report_pdf_with_date():
    """Download the current PDF and capture its publication date from the official page."""
    session = requests.Session()
    response = session.get(MARKET_INFO_URL, timeout=30)
    response.raise_for_status()
    report_date = _report_date_from_market_page(response.text)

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
    return pdf_response.content, report_date


def _hidden_form_fields(page_text):
    parser = _HiddenFieldsParser()
    parser.feed(page_text)
    return parser.fields


def _postback_links(page_text):
    parser = _PostbackLinksParser()
    parser.feed(page_text)
    links = []
    for link in parser.links:
        match = re.search(r"__doPostBack\('([^']+)'", unescape(link["href"]))
        if match:
            links.append((link["text"], match.group(1)))
    return links


def _postback(session, response, target):
    fields = _hidden_form_fields(response.text)
    fields["__EVENTTARGET"] = target
    fields["__EVENTARGUMENT"] = ""
    return session.post(response.url, data=fields, timeout=45)


def _month_number(month_name):
    try:
        return datetime.strptime(month_name[:3].title(), "%b").month
    except ValueError:
        return None


def _months_in_range(start_date, end_date):
    current = date(start_date.year, start_date.month, 1)
    final = date(end_date.year, end_date.month, 1)
    while current <= final:
        yield current.year, current.month
        if current.month == 12:
            current = date(current.year + 1, 1, 1)
        else:
            current = date(current.year, current.month + 1, 1)


def _archive_pdf_path(report_date, archive_dir=PDF_ARCHIVE_DIR):
    return Path(archive_dir) / f"{report_date.year:04d}" / f"{report_date.month:02d}" / f"{report_date.isoformat()}.pdf"


def save_report_pdf(pdf_bytes, report_date, archive_dir=PDF_ARCHIVE_DIR):
    """Save a verified report PDF under YYYY/MM/YYYY-MM-DD.pdf atomically."""
    if not pdf_bytes.startswith(b"%PDF-"):
        raise ValueError("Coffee Board did not return a PDF.")
    path = _archive_pdf_path(report_date, archive_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(path.name + ".tmp")
    temp_path.write_bytes(pdf_bytes)
    temp_path.replace(path)
    return path


def fetch_archived_market_prices(start_date, end_date, pdf_archive_dir=PDF_ARCHIVE_DIR):
    """Fetch and parse archived reports in an inclusive date range.

    Existing PDFs in pdf_archive_dir are reused, making month-by-month
    backfills resumable without downloading the same report again.
    """
    if start_date > end_date:
        raise ValueError("The archive start date must be on or before its end date.")

    session = requests.Session()
    home_response = session.get(MARKET_INFO_URL, timeout=30)
    home_response.raise_for_status()
    archive_response = _postback(session, home_response, "lbnarchives")
    archive_response.raise_for_status()
    archive_response.url = ARCHIVES_URL

    observations = []
    imported_report_dates = []
    issues = []
    for year, month in _months_in_range(start_date, end_date):
        month_link = None
        for link_text, target in _postback_links(archive_response.text):
            target_year = re.search(r"LinkButton(\d{4})$", target)
            if (
                _month_number(link_text) == month
                and target_year
                and int(target_year.group(1)) == year
            ):
                month_link = target
                break
        if not month_link:
            issues.append(f"Archive month not listed: {year}-{month:02d}")
            continue

        month_response = _postback(session, archive_response, month_link)
        month_response.raise_for_status()
        daily_links = []
        for link_text, target in _postback_links(month_response.text):
            match = re.fullmatch(r"(\d{4}),([A-Za-z]{3}),(\d{1,2})", link_text)
            if not match:
                continue
            report_date = datetime.strptime(link_text, "%Y,%b,%d").date()
            if start_date <= report_date <= end_date:
                daily_links.append((report_date, target))

        for report_date, target in daily_links:
            try:
                pdf_path = _archive_pdf_path(report_date, pdf_archive_dir) if pdf_archive_dir else None
                downloaded = False
                if pdf_path and pdf_path.is_file():
                    pdf_bytes = pdf_path.read_bytes()
                    if not pdf_bytes.startswith(b"%PDF-"):
                        raise ValueError(f"saved archive file is not a PDF: {pdf_path}")
                else:
                    pdf_response = _postback(session, month_response, target)
                    pdf_response.raise_for_status()
                    pdf_bytes = pdf_response.content
                    if not pdf_bytes.startswith(b"%PDF-"):
                        raise ValueError("archive entry did not return a PDF")
                    if pdf_archive_dir:
                        save_report_pdf(pdf_bytes, report_date, pdf_archive_dir)
                    downloaded = True

                observations.extend(extract_market_prices(pdf_bytes, report_date))
                imported_report_dates.append(report_date)
            except Exception as exc:
                issues.append(f"{report_date}: {exc}")
            if downloaded:
                time.sleep(0.25)

    return observations, sorted(set(imported_report_dates)), issues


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
    aliases = {
        (coffee_type, product_form): {
            re.sub(r"[^a-z]", "", label.casefold()),
            re.sub(r"[^a-z]", "", {
                ("Arabica", "Parchment"): "Ar.Pmt",
                ("Arabica", "Cherry"): "Ar.Chy",
                ("Robusta", "Parchment"): "Rob.Pmt",
                ("Robusta", "Cherry"): "Rob.Chy",
            }[(coffee_type, product_form)].casefold()),
        }
        for coffee_type, product_form, label in RAW_FORMS
    }
    best_ranges = {}
    for table in tables:
        for row_index, row in enumerate(table):
            columns = {}
            for index, cell in enumerate(row):
                normalized = re.sub(r"[^a-z]", "", _cell_text(cell).casefold())
                for category, names in aliases.items():
                    if normalized in names:
                        columns[category] = index
            if not columns:
                continue

            for values_row in table[row_index + 1:]:
                ranges = {}
                for (coffee_type, product_form), column in columns.items():
                    if column >= len(values_row):
                        continue
                    try:
                        ranges[(coffee_type, product_form)] = _parse_price_range(
                            values_row[column]
                        )
                    except ValueError:
                        # Keep sound categories if one source cell is invalid.
                        continue
                if len(ranges) > len(best_ranges):
                    best_ranges = ranges
    if best_ranges:
        return best_ranges
    raise ValueError("Could not find any valid Karnataka raw coffee price ranges in the PDF.")


def _extract_local_ranges_from_text(text):
    """Fallback for older reports whose raw-price table has abbreviated headers."""
    section = re.search(
        r"Raw\s+Coffee\s+Price\s*(?:\(Karnataka\))?.*?(?=Export\s+update|$)",
        text,
        re.IGNORECASE | re.DOTALL,
    )
    if not section:
        raise ValueError("Could not find the Karnataka raw coffee price section in the PDF.")

    matches = re.findall(
        r"([\d,]+(?:\.\d+)?)\s*[-–]\s*([\d,]+(?:\.\d+)?)",
        section.group(0),
    )
    ranges = {}
    for (coffee_type, product_form, _), (low_text, high_text) in zip(RAW_FORMS, matches[:4]):
        low = Decimal(low_text.replace(",", ""))
        high = Decimal(high_text.replace(",", ""))
        if low <= 0 or high < low:
            # Leave a bad Coffee Board cell out; never guess a replacement.
            continue
        ranges[(coffee_type, product_form)] = (low, high)
    if not ranges:
        raise ValueError("Could not find any valid Karnataka raw coffee price ranges in the PDF.")
    return ranges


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


def _extract_ico_prices_from_text(text):
    section = re.search(
        r"ICO\s+Group\s+Indicator.*?Futures\s+Price\s+Trend",
        text,
        re.IGNORECASE | re.DOTALL,
    )
    if not section:
        raise ValueError("Could not find the ICO indicator section in the PDF text.")
    pairs = re.findall(
        r"([\d,]+(?:\.\d+)?)\s*\(\s*([\d,]+(?:\.\d+)?)\s*\)",
        section.group(0),
    )
    if len(pairs) < 4:
        raise ValueError("Could not find both ICO INR/kg values in the PDF text.")
    return {
        "Arabica": Decimal(pairs[1][0].replace(",", "")),
        "Robusta": Decimal(pairs[3][0].replace(",", "")),
    }


def _extract_ico_prices(tables, text):
    for table in tables:
        table_text = " ".join(_cell_text(cell).casefold() for row in table for cell in row)
        if "other mild arabica" not in table_text or "robusta" not in table_text:
            continue
        for row_index, row in enumerate(table):
            units = [_cell_text(cell).casefold().replace(" ", "") for cell in row]
            inr_columns = [
                index for index, unit in enumerate(units)
                if ("₹" in unit or "rs" in unit or "inr" in unit)
                and "/kg" in unit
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
    # Some archived reports split the indicator table across separate PDF tables.
    # Their extracted text still keeps the four current/previous price pairs together.
    return _extract_ico_prices_from_text(text)


def extract_market_prices(pdf_bytes, report_date=None, include_ico=True):
    """Extract local ranges and, optionally, international ICO indicator rows."""
    text, tables = _tables_from_pdf(pdf_bytes)
    local_date = _parse_report_date(
        text,
        r"Raw\s+Coffee\s+Price\s*(?:\(Karnataka\))?\s+as\s+on\s+(\d{2}\.\d{2}\.\d{4})",
        "Karnataka raw coffee",
    )

    try:
        table_ranges = _extract_local_ranges(tables)
    except ValueError:
        table_ranges = {}
    try:
        text_ranges = _extract_local_ranges_from_text(text)
    except ValueError:
        text_ranges = {}
    local_ranges = max((table_ranges, text_ranges), key=len)
    if not local_ranges:
        raise ValueError("Could not find any valid Karnataka raw coffee price ranges in the PDF.")
    ico_date = None
    ico_prices = {}
    if include_ico:
        ico_date = _parse_report_date(
            text,
            r"ICO\s+Group\s+Indicator\s+price\s+on\s+(\d{2}\.\d{2}\.\d{4})",
            "ICO indicator",
        )
        ico_prices = _extract_ico_prices(tables, text)
    report_date = report_date or max(value for value in (local_date, ico_date) if value)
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
            low_per_kg, high_per_kg, "INR/kg", SOURCE_LOCAL, local_date, report_date,
        ))

    for coffee_type, price_per_kg in ico_prices.items():
        observations.append((
            "ICO_INDICATOR", coffee_type, "International indicator",
            price_per_kg, price_per_kg, "INR/kg", SOURCE_ICO, ico_date, report_date,
        ))
    return observations


def fetch_market_prices():
    """Download today's report and parse local and ICO coffee prices."""
    pdf_bytes, report_date = download_report_pdf_with_date()
    save_report_pdf(pdf_bytes, report_date)
    return extract_market_prices(pdf_bytes, report_date)
