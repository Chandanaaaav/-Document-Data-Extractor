"""
Tab 1: Document Data Extractor

Accepts a PDF, image, or plain text file (invoice / receipt / purchase order),
extracts structured fields via Claude, then runs deterministic sanity checks
on the result (line items sum to total, dates parse, totals non-negative...).
"""

import base64
import io
from datetime import datetime

import streamlit as st

from modules.llm_client import call_llm_json

try:
    import pdfplumber
except ImportError:
    pdfplumber = None

EXTRACTION_SYSTEM_PROMPT = """You are a meticulous document data-extraction engine for \
invoices, receipts, and purchase orders. You will be given either the raw text of a \
document or an image of one. Extract the following fields into JSON, using this exact \
schema:

{
  "document_type": "invoice" | "receipt" | "purchase_order" | "unknown",
  "vendor_name": string or null,
  "customer_name": string or null,
  "document_id": string or null,        // invoice #, receipt #, PO #
  "document_date": string or null,      // ISO format YYYY-MM-DD if determinable, else the raw string
  "due_date": string or null,           // ISO format YYYY-MM-DD if present, else null
  "currency": string or null,           // e.g. "USD", "INR", "EUR" — best guess from symbols/context
  "line_items": [
    {
      "description": string,
      "quantity": number or null,
      "unit_price": number or null,
      "amount": number            // line total, required
    }
  ],
  "subtotal": number or null,
  "tax": number or null,
  "shipping": number or null,
  "discount": number or null,
  "total": number or null,
  "notes": string or null,
  "extraction_confidence": "high" | "medium" | "low",
  "fields_not_found": [string]   // list field names you could not find
}

Rules:
- If a field is genuinely absent, use null (or [] for line_items) — never invent data.
- Numbers must be plain numbers (no currency symbols, no commas).
- If dates are ambiguous (e.g. 03/04/2025), make your best interpretation and note the \
ambiguity in "notes".
- Only include line items you can actually see. Do not pad or infer extra items.
"""


def _read_pdf_text(file_bytes: bytes) -> str:
    if pdfplumber is None:
        raise RuntimeError(
            "pdfplumber is not installed. Run `pip install -r requirements.txt`."
        )
    text_chunks = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            text_chunks.append(page.extract_text() or "")
    return "\n".join(text_chunks).strip()


def _build_user_content(file_bytes: bytes, filename: str, mime: str):
    """Return the `content` payload for the Claude call, given file type."""
    lower = filename.lower()

    if lower.endswith(".pdf"):
        text = _read_pdf_text(file_bytes)
        if not text:
            # Scanned/image-only PDF: fall back to sending the first page as an image
            # is out of scope for pdfplumber alone; ask the user for an image instead.
            raise RuntimeError(
                "Could not extract any text from this PDF (it may be a scanned "
                "image). Try exporting a page as PNG/JPG and uploading that instead."
            )
        return f"Document text extracted from PDF '{filename}':\n\n{text}"

    if lower.endswith((".png", ".jpg", ".jpeg", ".webp")):
        b64 = base64.b64encode(file_bytes).decode("utf-8")
        media_type = mime or "image/png"
        return [
            {
                "type": "image",
                "source": {"type": "base64", "media_type": media_type, "data": b64},
            },
            {
                "type": "text",
                "text": f"Extract the fields from this document image ('{filename}').",
            },
        ]

    # Plain text / .txt fallback
    text = file_bytes.decode("utf-8", errors="replace")
    return f"Document text from '{filename}':\n\n{text}"


def _parse_date(value):
    if not value:
        return None
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%B %d, %Y", "%d %b %Y"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    return None


def validate_extraction(data: dict) -> list:
    """
    Run deterministic sanity checks against the extracted JSON.
    Returns a list of dicts: {"check": str, "status": "pass"|"warn"|"fail", "detail": str}
    """
    results = []

    # 1. Line items sum to subtotal (if both present)
    line_items = data.get("line_items") or []
    if line_items:
        computed_sum = 0.0
        bad_items = 0
        for item in line_items:
            amt = item.get("amount")
            if isinstance(amt, (int, float)):
                computed_sum += amt
            else:
                bad_items += 1

        if bad_items:
            results.append(
                {
                    "check": "Line item amounts present",
                    "status": "warn",
                    "detail": f"{bad_items} line item(s) missing a numeric 'amount'.",
                }
            )

        subtotal = data.get("subtotal")
        if isinstance(subtotal, (int, float)):
            diff = round(computed_sum - subtotal, 2)
            if abs(diff) <= 0.02:
                results.append(
                    {
                        "check": "Line items sum to subtotal",
                        "status": "pass",
                        "detail": f"Sum of line items ({computed_sum:.2f}) matches subtotal ({subtotal:.2f}).",
                    }
                )
            else:
                results.append(
                    {
                        "check": "Line items sum to subtotal",
                        "status": "fail",
                        "detail": f"Sum of line items ({computed_sum:.2f}) differs from subtotal ({subtotal:.2f}) by {diff:.2f}.",
                    }
                )
        else:
            results.append(
                {
                    "check": "Line items sum to subtotal",
                    "status": "warn",
                    "detail": f"No subtotal found to check against (computed line item sum: {computed_sum:.2f}).",
                }
            )
    else:
        results.append(
            {
                "check": "Line items present",
                "status": "warn",
                "detail": "No line items were extracted.",
            }
        )

    # 2. Subtotal + tax + shipping - discount == total
    subtotal = data.get("subtotal")
    tax = data.get("tax") or 0
    shipping = data.get("shipping") or 0
    discount = data.get("discount") or 0
    total = data.get("total")
    if isinstance(subtotal, (int, float)) and isinstance(total, (int, float)):
        computed_total = subtotal + (tax or 0) + (shipping or 0) - (discount or 0)
        diff = round(computed_total - total, 2)
        if abs(diff) <= 0.02:
            results.append(
                {
                    "check": "Subtotal + tax + shipping - discount = total",
                    "status": "pass",
                    "detail": f"Computed total ({computed_total:.2f}) matches stated total ({total:.2f}).",
                }
            )
        else:
            results.append(
                {
                    "check": "Subtotal + tax + shipping - discount = total",
                    "status": "fail",
                    "detail": f"Computed total ({computed_total:.2f}) differs from stated total ({total:.2f}) by {diff:.2f}.",
                }
            )
    else:
        results.append(
            {
                "check": "Subtotal + tax + shipping - discount = total",
                "status": "warn",
                "detail": "Not enough numeric fields present to check.",
            }
        )

    # 3. Dates are valid / parseable
    doc_date = data.get("document_date")
    if doc_date:
        parsed = _parse_date(doc_date)
        results.append(
            {
                "check": "Document date is a valid date",
                "status": "pass" if parsed else "warn",
                "detail": f"'{doc_date}' {'parsed OK' if parsed else 'could not be parsed with common formats'}.",
            }
        )
    else:
        results.append(
            {
                "check": "Document date present",
                "status": "warn",
                "detail": "No document date was extracted.",
            }
        )

    due_date = data.get("due_date")
    if due_date:
        parsed_due = _parse_date(due_date)
        parsed_doc = _parse_date(doc_date) if doc_date else None
        if parsed_due and parsed_doc and parsed_due < parsed_doc:
            results.append(
                {
                    "check": "Due date is on/after document date",
                    "status": "fail",
                    "detail": f"Due date ({due_date}) is before document date ({doc_date}).",
                }
            )
        elif parsed_due:
            results.append(
                {
                    "check": "Due date is on/after document date",
                    "status": "pass",
                    "detail": "Due date parses and is not before the document date.",
                }
            )

    # 4. Non-negative amounts
    negative_fields = [
        f for f in ("subtotal", "tax", "shipping", "total")
        if isinstance(data.get(f), (int, float)) and data.get(f) < 0
    ]
    if negative_fields:
        results.append(
            {
                "check": "Amounts are non-negative",
                "status": "fail",
                "detail": f"Negative values found in: {', '.join(negative_fields)}.",
            }
        )
    else:
        results.append(
            {
                "check": "Amounts are non-negative",
                "status": "pass",
                "detail": "No negative amounts found.",
            }
        )

    return results


def render_document_extractor_tab():
    st.subheader("📄 Document Data Extractor")
    st.write(
        "Upload an invoice, receipt, or purchase order (PDF, PNG/JPG, or .txt). "
        "The agent extracts structured fields and runs sanity checks on the result."
    )

    with st.expander("Try a sample document instead"):
        st.write(
            "Two differently-laid-out samples are included in `sample_data/`: "
            "`sample_invoice_layout_a.txt` (itemized invoice) and "
            "`sample_receipt_layout_b.txt` (compact retail receipt)."
        )

    uploaded = st.file_uploader(
        "Upload a document", type=["pdf", "png", "jpg", "jpeg", "webp", "txt"]
    )

    if uploaded is not None:
        file_bytes = uploaded.getvalue()
        st.write(f"**File:** {uploaded.name} ({len(file_bytes):,} bytes)")

        if uploaded.type and uploaded.type.startswith("image/"):
            st.image(file_bytes, caption=uploaded.name, width=350)

        if st.button("Extract fields", type="primary"):
            with st.spinner("Reading document and extracting fields..."):
                try:
                    user_content = _build_user_content(
                        file_bytes, uploaded.name, uploaded.type
                    )
                    data = call_llm_json(
                        EXTRACTION_SYSTEM_PROMPT, user_content, max_tokens=2000
                    )
                except Exception as exc:  # noqa: BLE001 — surface any failure to the user
                    st.error(f"Extraction failed: {exc}")
                    return

            st.success("Extraction complete.")

            col1, col2 = st.columns([3, 2])
            with col1:
                st.markdown("**Extracted JSON**")
                st.json(data)
            with col2:
                st.markdown("**Validation results**")
                checks = validate_extraction(data)
                for c in checks:
                    icon = {"pass": "✅", "warn": "⚠️", "fail": "❌"}[c["status"]]
                    st.markdown(f"{icon} **{c['check']}**")
                    st.caption(c["detail"])

            st.download_button(
                "Download extracted JSON",
                data=__import__("json").dumps(data, indent=2),
                file_name=f"{uploaded.name.rsplit('.', 1)[0]}_extracted.json",
                mime="application/json",
            )
