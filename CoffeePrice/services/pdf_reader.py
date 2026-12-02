"""
Starter utility for extracting text from Coffee Board PDF reports.
PDF layouts can change; inspect extracted text and verify values before
saving them as market prices.
"""
import pdfplumber

def extract_pdf_text(pdf_path):
    pages_text = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            pages_text.append(page.extract_text() or "")
    return "\n".join(pages_text)
