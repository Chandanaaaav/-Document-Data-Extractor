# Document Data Extractor — Validation Logic & Known Failure Cases

## How extraction works

1. **Input handling** (`modules/document_extractor.py`)
   - `.pdf` → text is pulled with `pdfplumber` and sent to Claude as plain text.
   - `.png/.jpg/.jpeg/.webp` → the image bytes are base64-encoded and sent directly
     to Claude's vision input (no OCR step needed).
   - `.txt` → read and sent as-is.
2. **Extraction call** — a single Claude call with a fixed JSON schema (document type,
   vendor, dates, line items, subtotal/tax/shipping/discount/total, confidence,
   `fields_not_found`). The model is instructed to use `null` rather than invent values.
3. **Validation** — after extraction, `validate_extraction()` runs **deterministic,
   non-LLM** checks against the returned JSON. This is the sanity-check layer the
   assignment asks for, and it never re-asks the model — it's plain Python arithmetic
   and date parsing, so it can't hallucinate.

## Validation checks implemented

| Check | Logic | Result |
|---|---|---|
| Line items sum to subtotal | `sum(line_item.amount) == subtotal` (±0.02 tolerance for rounding) | pass / fail / warn if data missing |
| Subtotal + tax + shipping − discount = total | Arithmetic identity on the four totals fields | pass / fail / warn if data missing |
| Document date is a valid date | Tries to parse `document_date` against several common formats (`YYYY-MM-DD`, `MM/DD/YYYY`, `DD/MM/YYYY`, `Month DD, YYYY`, `DD Mon YYYY`) | pass / warn |
| Due date is on/after document date | Compares parsed dates if both exist | pass / fail |
| Amounts are non-negative | Checks `subtotal`, `tax`, `shipping`, `total` for negative values | pass / fail |

Each check returns a status (`pass` / `warn` / `fail`) plus a human-readable detail
string, all shown in the UI next to the extracted JSON.

## Known failure cases / limitations

- **Scanned PDFs (image-only, no text layer):** `pdfplumber` returns empty text for
  these. The app currently detects this and asks the user to export a page as an
  image instead of silently returning garbage. A production version would rasterize
  the PDF page and route it through the image path automatically.
- **Multi-page invoices with items spanning pages:** the whole PDF's text is
  concatenated before extraction, which works for most cases but can confuse the
  model on tables that are split awkwardly across a page break.
- **Currency ambiguity:** the model guesses `currency` from symbols/context (e.g. `$`
  could be USD, CAD, AUD). No hard validation on this field — it's advisory only.
- **Ambiguous date formats (e.g. `03/04/2025`):** the model makes a best-effort
  interpretation and is asked to note ambiguity in `notes`, but this is a genuine
  source of silent errors on international documents. The date-validity check only
  confirms the date *parses*, not that the interpretation is correct.
- **Handwritten or very low-quality images:** vision extraction quality drops
  significantly; `extraction_confidence` and `fields_not_found` are the model's own
  self-reported signals here, not independently verified.
- **Non-itemized receipts** (e.g. a single lump total with no line items): the "line
  items sum to subtotal" check degrades gracefully to a `warn` rather than a `fail`,
  since there's nothing to sum.
- **Rounding tolerance:** the ±0.02 tolerance on sum checks is a heuristic for
  floating point / display rounding, not a business-rule guarantee — a document with
  genuinely wrong tax math by a cent or two would pass validation.
- **No fraud/anomaly detection:** validation confirms internal arithmetic
  consistency only. It does not check the vendor, PO number, or amounts against any
  external system of record.
