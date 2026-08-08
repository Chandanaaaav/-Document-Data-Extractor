# AgentKit — Data & Documents

A single Streamlit app with three small agents:

| Tab | Agent | What it does |
|---|---|---|
| 📄 | **Document Data Extractor** | Upload an invoice/receipt/PO (PDF, image, or .txt) → structured, validated JSON |
| 📊 | **CSV / Data Q&A Agent** | Upload a CSV/Excel file → ask plain-English questions, answered by real pandas computation |
| 📝 | **Meeting Notes → Action Items** | Paste/upload a transcript → summary + structured action items (owner, due date, priority) |

All three use the Google Gemini API (free tier) for language understanding, but every
numeric or logical claim (validation checks, Q&A answers) is backed by
deterministic code, not just model output — see `docs/VALIDATION_NOTES.md` and
`docs/QA_SAMPLE.md` for details.

---

## 1. Setup

### Requirements
- Python 3.9+
- A [Gemini API key](https://aistudio.google.com/apikey) — free, no credit card required

### Install

```bash
# from the project root
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

### Configure your API key

```bash
cp .env.example .env
# then edit .env and paste your key:
# GEMINI_API_KEY=AIza...
```

Get your free key at **https://aistudio.google.com/apikey** (sign in with a Google
account, click "Create API key" — no credit card required).

The app reads `.env` automatically via `python-dotenv`. Alternatively, export the
variable directly in your shell:

```bash
export GEMINI_API_KEY=AIza...        # macOS/Linux
setx GEMINI_API_KEY "AIza..."        # Windows
```

### Run

```bash
streamlit run app.py
```

This opens the app at `http://localhost:8501`.

---

## 2. Project structure

```
agentkit/
├── app.py                          # Streamlit entry point (tabs + layout)
├── modules/
│   ├── llm_client.py                # Shared Gemini API wrapper (text + JSON modes)
│   ├── document_extractor.py        # Tab 1 logic + UI
│   ├── csv_qa.py                    # Tab 2 logic + UI
│   └── meeting_notes.py             # Tab 3 logic + UI
├── sample_data/
│   ├── sample_invoice_layout_a.txt  # Itemized invoice layout
│   ├── sample_receipt_layout_b.txt  # Compact retail receipt layout
│   ├── sample_sales.csv             # Regional quarterly sales data
│   └── sample_transcript.txt        # Sample product-planning meeting
├── docs/
│   ├── VALIDATION_NOTES.md          # Extraction validation logic + known failure cases
│   └── QA_SAMPLE.md                 # 8-10 sample Q&A + how numbers are computed
├── requirements.txt
├── .env.example
├── .gitignore
└── .streamlit/config.toml           # Theme
```

---

## 3. Using each tab

### 📄 Document Data Extractor
1. Upload a PDF, image (PNG/JPG/WEBP), or `.txt` file — or try the bundled samples
   in `sample_data/` (two different layouts: an itemized invoice and a compact
   receipt).
2. Click **Extract fields**. The agent returns structured JSON (vendor, dates,
   line items, totals, etc.) plus a validation panel:
   - Line items sum to subtotal
   - Subtotal + tax + shipping − discount = total
   - Dates parse correctly / due date ≥ document date
   - No negative amounts
3. Download the extracted JSON with the button below the results.

### 📊 CSV / Data Q&A Agent
1. Upload a CSV or Excel file, or use `sample_data/sample_sales.csv`.
2. Type a question in plain English (e.g. *"Which region grew fastest last
   quarter?"*).
3. The agent generates a pandas snippet, **actually runs it** against your data,
   and shows the computed answer plus the supporting table/figure. Expand "Show
   generated pandas code" to audit exactly how the number was produced.

### 📝 Meeting Notes → Action Items
1. Paste transcript text or upload a `.txt` file, or use
   `sample_data/sample_transcript.txt`.
2. Click **Summarize & extract action items**. You get:
   - A concise summary and key decisions
   - Open questions raised but unresolved
   - A structured action-item table (task, owner, due date, priority, source quote)
3. Download the full structured JSON.

---

## 4. Notes on model & cost

- Default model is set in `modules/llm_client.py` via `DEFAULT_MODEL` (currently
  `gemini-2.5-flash`, on the free tier). Override with `GEMINI_MODEL` in `.env` if
  you want to point at a different Gemini model.
- Each action (extract / ask / summarize) is 1–2 API calls, all with
  `temperature=0` for consistency.
- JSON-mode calls (`call_llm_json`) strictly instruct the model to return only
  JSON and will raise a clear error (shown in the UI) with the raw response
  included if parsing ever fails — this is a good place to look first if something
  seems off.
- The free tier has rate limits (requests per minute/day, per Google Cloud
  project). If you hit a rate-limit error, wait a minute and try again — this
  is expected behavior on the free tier, not a bug.

---

## 5. Pushing to GitHub

```bash
cd agentkit
git init
git add .
git commit -m "Initial commit: AgentKit (extractor, CSV Q&A, meeting notes)"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

`.env` is already git-ignored so your API key won't be committed. Make sure
whoever runs this next copies `.env.example` → `.env` and adds their own key.

---

## 6. Known limitations (summary — see docs/ for detail)

- Scanned/image-only PDFs aren't auto-rasterized yet (asks the user to upload an
  image instead).
- CSV Q&A quality depends on the correctness of model-generated pandas code;
  complex statistical questions are more failure-prone than aggregations/filters.
- Meeting notes extraction only pulls owners/dates that are explicitly stated or
  clearly implied in the transcript — it won't guess.
