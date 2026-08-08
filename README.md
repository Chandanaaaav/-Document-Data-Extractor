# AgentKit — Data & Documents

A single Streamlit application containing three AI agents for working with documents, structured data, and meeting transcripts.

| Tab | Agent | What it does |
|---|---|---|
| 📄 | **Document Data Extractor** | Extracts structured data from invoices, receipts, and purchase orders into validated JSON |
| 📊 | **CSV / Data Q&A Agent** | Answers natural-language questions about CSV/Excel data using actual pandas computation |
| 📝 | **Meeting Notes → Action Items** | Converts meeting transcripts into summaries and structured action items |

The **Document Data Extractor** is the primary challenge submission. The CSV/Data Q&A and Meeting Notes agents are additional capabilities included in the same application.

All three agents use the **Google Gemini API** for language understanding. Numerical calculations and document validation are performed using deterministic Python code wherever applicable to reduce hallucination.

---

## 1. Features

### 📄 Document Data Extractor

- Upload PDF, PNG, JPG, WEBP, or TXT documents
- Supports invoices, receipts, and purchase orders
- Extracts document IDs, dates, vendor/customer details, line items, quantities, prices, taxes, discounts, shipping, and totals
- Returns structured JSON
- Performs deterministic sanity checks
- Validates line-item calculations, totals, dates, and negative amounts

### 📊 CSV / Data Q&A Agent

- Upload CSV or Excel files
- Understand dataset columns
- Ask questions in plain English
- Generate and execute pandas code for the requested calculation
- Display the calculated answer
- Show supporting data/table/figure
- Inspect the generated pandas code

### 📝 Meeting Notes → Action Items

- Paste a meeting transcript or upload a TXT file
- Generate a concise summary
- Extract key decisions and open questions
- Extract action items
- Identify owner and due date when stated
- Assign priority
- Display structured action items and JSON output

---

## 2. Technology Stack

- Python
- Streamlit
- Google Gemini API
- Pandas
- NumPy
- Pypdf
- Python-dotenv
- OpenPyXL
- Plotly

---

## 3. Setup

### Requirements

- Python 3.9+
- Google Gemini API key

Get a Gemini API key from:

https://aistudio.google.com/apikey

### Install

Clone the repository:

```bash
git clone https://github.com/Chandanaaaav/-Document-Data-Extractor.git
cd -Document-Data-Extractor
```

Create a virtual environment.

### Windows

```bash
python -m venv .venv
.venv\Scripts\activate
```

### macOS/Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

---

## 4. Configure Gemini API Key

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_api_key_here
```

Do **not** commit `.env` to GitHub.

The project already includes `.env` in `.gitignore`.

For Streamlit Cloud deployment, add the key under **App Settings → Secrets**:

```toml
GEMINI_API_KEY = "your_api_key_here"
```

---

## 5. Run the Application

```bash
streamlit run app.py
```

The application will open at:

```text
http://localhost:8501
```

---

## 6. Project Structure

```text
Document-Data-Extractor/
│
├── app.py
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
│
├── modules/
│   ├── __init__.py
│   ├── llm_client.py
│   ├── document_extractor.py
│   ├── csv_qa.py
│   └── meeting_notes.py
│
├── sample_data/
│   ├── sample_sales.csv
│   ├── sample_meeting_transcript.txt
│   ├── sample_purchase_order.pdf
│   ├── expected_invoice.json
│   ├── csv_qa_questions.txt
│   └── validation_notes.md
│
└── docs/
    ├── VALIDATION_NOTES.md
    └── QA_SAMPLE.md
```

---

## 7. Document Data Extractor

The Document Data Extractor is the primary challenge agent.

### Input

Supported formats:

- PDF
- PNG
- JPG
- WEBP
- TXT

The extractor is designed for invoices, receipts, and purchase orders with different layouts.

### Processing

```text
Upload Document
       ↓
Extract document content
       ↓
Gemini understands document structure
       ↓
Structured JSON extraction
       ↓
Deterministic validation
       ↓
Validated JSON output
```

### Validation

The application checks:

- Line items against subtotal
- Subtotal + tax + shipping - discount against total
- Valid date formats
- Due date >= document date
- Negative monetary values

### Example Output

```json
{
  "document_type": "invoice",
  "invoice_id": "INV-2026-1042",
  "invoice_date": "2026-08-08",
  "due_date": "2026-08-22",
  "vendor_name": "Technova Solutions",
  "customer_name": "Acme Retail Pvt. Ltd.",
  "currency": "INR",
  "line_items": [
    {
      "description": "AI Analytics Dashboard",
      "quantity": 1,
      "unit_price": 45000.0,
      "amount": 45000.0
    },
    {
      "description": "Data Integration Service",
      "quantity": 2,
      "unit_price": 12500.0,
      "amount": 25000.0
    },
    {
      "description": "Cloud Deployment",
      "quantity": 1,
      "unit_price": 10000.0,
      "amount": 10000.0
    }
  ],
  "subtotal": 80000.0,
  "tax": 14400.0,
  "total": 94400.0
}
```

Validation:

```text
45,000 + 25,000 + 10,000 = 80,000
18% GST on 80,000 = 14,400
80,000 + 14,400 = 94,400
```

---

## 8. Sample Documents

Sample inputs are available in:

```text
sample_data/
```

They include different document layouts such as:

- Invoice
- Receipt
- Purchase Order

The repository also contains:

```text
expected_invoice.json
```

which provides an expected structured output for comparison.

---

## 9. CSV / Data Q&A Agent

The CSV/Data Q&A agent answers questions by performing calculations against the uploaded dataset.

Example dataset:

```text
sample_data/sample_sales.csv
```

Example question:

```text
Which region had the highest sales in Q3?
```

The workflow is:

```text
User Question
      ↓
Gemini interprets the question
      ↓
Generate pandas computation
      ↓
Execute computation on actual DataFrame
      ↓
Return calculated result
      ↓
Display supporting data
```

The LLM is therefore not trusted to invent the numerical answer.

### Sample Questions

The repository includes 8 sample questions in:

```text
sample_data/csv_qa_questions.txt
```

Examples:

1. Which region had the highest sales in Q3?
2. What were total sales in Q2?
3. Which region had the highest profit in Q3?
4. What was West's sales growth from Q1 to Q3?
5. What was the average sales across all records?
6. What were total sales for North across Q1-Q3?
7. Which quarter had the highest overall sales?
8. Which region had the highest total profit across all quarters?

---

## 10. Meeting Notes → Action Items

The meeting agent accepts a transcript and produces:

- Summary
- Key decisions
- Open questions
- Action items
- Owner
- Due date
- Priority
- Structured JSON

Example input:

```text
[10:00] Alice: Let's review the Q3 customer dashboard project.
[10:02] Bob: I'll complete the backend API changes by September 5.
[10:04] Priya: I'll update the dashboard UI and send the final design to Alice by September 8.
[10:06] Alice: Rahul, please complete testing and report any issues by September 12.
[10:07] Rahul: Yes, I'll complete the testing by September 12.
[10:10] Alice: The final review will be on September 13 and the dashboard release is planned for September 15.
```

Example output:

| Task | Owner | Due Date | Priority |
|---|---|---|---|
| Complete backend API changes | Bob | Sep 5 | High |
| Update dashboard UI | Priya | Sep 8 | High |
| Complete testing | Rahul | Sep 12 | High |
| Final review | Alice | Sep 13 | Medium |

The agent does not invent missing owners or deadlines.

---

## 11. Preventing Hallucinations

Different strategies are used for each agent.

### Document Extraction

Gemini performs semantic extraction, followed by deterministic validation.

### CSV Q&A

Gemini interprets the question and generates pandas logic, but the numerical answer comes from executing the generated computation against the uploaded dataset.

### Meeting Notes

Gemini performs summarization and information extraction. Owners and dates are extracted only when explicitly stated or clearly supported by the transcript.

Overall architecture:

```text
Language Understanding
        ↓
      Gemini
        ↓
Deterministic Computation / Validation
        ↓
     Final Result
```

---

## 12. Design Decisions

### Why Gemini?

Gemini provides language understanding and structured JSON generation for document extraction, question interpretation, and meeting summarization.

### Why Streamlit?

Streamlit provides a simple interface for demonstrating the complete workflow without requiring a separate frontend and backend application.

### Why Pandas?

Pandas provides deterministic and auditable calculations for CSV/Excel questions.

### Why deterministic validation?

LLMs can produce incorrect arithmetic even when the extracted fields are correct. Python-based validation makes numerical checks reproducible.

### Why JSON?

JSON provides a consistent machine-readable format for extracted document information and action items.

---

## 13. Tradeoffs

- Gemini was selected for language understanding and structured extraction.
- Streamlit was chosen to prioritize a working end-to-end application within the challenge time limit.
- LLMs handle language interpretation while Python handles numerical computation and validation.
- Generated pandas code provides flexibility for natural-language questions but complex statistical questions can be more failure-prone.
- The current document pipeline does not automatically rasterize every scanned PDF.
- The application prioritizes transparency and reproducibility over complex autonomous agent orchestration.

---

## 14. Known Limitations

### Document Extractor

- Poor-quality scans can produce incorrect OCR or extraction.
- Unusual document layouts may require additional preprocessing.
- Missing fields cannot always be recovered reliably.
- Scanned/image-only PDFs may need to be uploaded as images.

### CSV/Data Q&A

- Complex statistical questions may require additional validation.
- Ambiguous questions can result in ambiguous computations.
- Generated pandas code depends on the complexity of the user's question.

### Meeting Notes

- Owners and dates are extracted only when stated or clearly supported.
- The agent does not invent missing deadlines or owners.
- Very long or poorly structured transcripts may require preprocessing.

---

## 15. Future Improvements

- OCR support for scanned PDFs
- Improved table extraction
- More document layouts
- Confidence scoring
- Stronger pandas code validation
- Larger dataset support
- More advanced visualizations
- Persistent storage
- Automated test coverage
- User authentication
- More advanced RAG-based document processing

---

## 16. Deployment

The application can be deployed using Streamlit Community Cloud.

Use:

```text
Repository:
Chandanaaaav/-Document-Data-Extractor

Main file:
app.py
```

Add the Gemini API key under the application's Secrets settings:

```toml
GEMINI_API_KEY = "your_api_key_here"
```

Never commit the real API key to GitHub.

---

## 17. GitHub

Repository:

https://github.com/Chandanaaaav/-Document-Data-Extractor

To push changes:

```bash
git add .
git commit -m "Update documentation and sample data"
git push
```

---

## 18. Challenge Deliverables

The project provides:

- Working AI agent application
- Public GitHub repository
- README with setup and execution instructions
- Sample documents with varied layouts
- Structured JSON extraction
- Deterministic validation
- Sample CSV dataset
- Sample CSV questions
- Meeting transcript
- Structured meeting action items
- Validation and known-failure documentation
- Tradeoff and design notes

The primary **Document Data Extractor** demonstrates an end-to-end workflow for converting messy business documents into structured JSON while applying deterministic validation to improve reliability.
