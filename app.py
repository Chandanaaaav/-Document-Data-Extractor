"""
AgentKit — a small suite of 3 document/data agents in one Streamlit app.

Tabs:
    1. Document Data Extractor  — invoices/receipts/POs -> validated JSON
    2. CSV / Data Q&A Agent     — plain-English questions -> real pandas computation
    3. Meeting Notes -> Actions — transcript -> summary + structured action items

Run:
    streamlit run app.py
"""

import streamlit as st

from modules.llm_client import get_api_key_status
from modules.document_extractor import render_document_extractor_tab
from modules.csv_qa import render_csv_qa_tab
from modules.meeting_notes import render_meeting_notes_tab

st.set_page_config(
    page_title="AgentKit — Data & Documents",
    page_icon="🗂️",
    layout="wide",
)

st.title("🗂️ AgentKit — Data & Documents")
st.caption(
    "Three small agents: document field extraction, CSV Q&A over real computation, "
    "and meeting notes → action items."
)

if not get_api_key_status():
    st.warning(
        "No `GEMINI_API_KEY` found. Get a free key (no credit card required) at "
        "https://aistudio.google.com/apikey, then add it to a `.env` file "
        "(see `.env.example`) or as an environment variable before running the app. "
        "The UI will still load, but any tab that calls the model will show an "
        "error until a key is set.",
        icon="🔑",
    )

tab1, tab2, tab3 = st.tabs(
    [
        "📄 Document Data Extractor",
        "📊 CSV / Data Q&A Agent",
        "📝 Meeting Notes → Action Items",
    ]
)

with tab1:
    render_document_extractor_tab()

with tab2:
    render_csv_qa_tab()

with tab3:
    render_meeting_notes_tab()

st.divider()
st.caption(
    "AgentKit • Built with Streamlit + Google Gemini API (free tier). "
    "See README.md for setup and docs/ for validation notes and sample Q&A."
)
