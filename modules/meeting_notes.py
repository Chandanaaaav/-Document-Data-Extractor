"""
Tab 3: Meeting Notes -> Action Items

Accepts a meeting transcript (pasted or uploaded .txt), produces a concise
structured summary and a list of action items with owner/due date where
statable from the transcript.
"""

import json

import pandas as pd
import streamlit as st

from modules.llm_client import call_llm_json

SUMMARY_SYSTEM_PROMPT = """You turn raw meeting transcripts into a structured summary and \
action item list. Respond with ONLY JSON in this exact schema:

{
  "meeting_title": string or null,
  "summary": string,                  // 3-6 sentences, concise, decisions-focused
  "key_decisions": [string],
  "discussion_topics": [string],
  "action_items": [
    {
      "task": string,
      "owner": string or null,        // null if no owner was stated
      "due_date": string or null,     // ISO YYYY-MM-DD if a date/day was stated, else null
      "priority": "high" | "medium" | "low",
      "source_quote": string          // short phrase from the transcript this was derived from (<15 words)
    }
  ],
  "open_questions": [string]          // unresolved questions raised but not answered
}

Rules:
- Only extract an owner or due date if it is actually stated or clearly implied (e.g. \
"Priya will send it by Friday"). Do not invent owners or dates.
- If the transcript includes relative dates ("by Friday", "next week"), keep the original \
phrase as due_date if you cannot resolve it to a specific ISO date from context.
- Keep action items atomic — one task per item, not bundled.
"""


def summarize_transcript(transcript: str) -> dict:
    user_prompt = f"Transcript:\n\n{transcript}"
    return call_llm_json(SUMMARY_SYSTEM_PROMPT, user_prompt, max_tokens=2000)


def render_meeting_notes_tab():
    st.subheader("📝 Meeting Notes → Action Items")
    st.write(
        "Paste a transcript or upload a .txt file. The agent produces a structured "
        "summary and an action-item table with owner, due date, and priority."
    )

    with st.expander("No transcript handy? Use the bundled sample"):
        st.write("`sample_data/sample_transcript.txt` — a short product-planning meeting.")

    uploaded = st.file_uploader("Upload a transcript (.txt)", type=["txt"])
    default_text = uploaded.getvalue().decode("utf-8", errors="replace") if uploaded else ""

    transcript = st.text_area(
        "Or paste transcript text here",
        value=default_text,
        height=250,
        placeholder="[00:01] Alice: Let's start with the Q3 roadmap...",
    )

    if st.button("Summarize & extract action items", type="primary", disabled=not transcript.strip()):
        with st.spinner("Summarizing transcript..."):
            try:
                data = summarize_transcript(transcript)
            except Exception as exc:  # noqa: BLE001
                st.error(f"Could not process transcript: {exc}")
                return

        st.success("Done.")

        if data.get("meeting_title"):
            st.markdown(f"### {data['meeting_title']}")

        st.markdown("**Summary**")
        st.write(data.get("summary", ""))

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Key decisions**")
            decisions = data.get("key_decisions") or []
            if decisions:
                for d in decisions:
                    st.markdown(f"- {d}")
            else:
                st.caption("None extracted.")
        with col2:
            st.markdown("**Open questions**")
            questions = data.get("open_questions") or []
            if questions:
                for q in questions:
                    st.markdown(f"- {q}")
            else:
                st.caption("None extracted.")

        st.markdown("**Action items**")
        items = data.get("action_items") or []
        if items:
            items_df = pd.DataFrame(items)
            preferred_cols = ["task", "owner", "due_date", "priority", "source_quote"]
            cols = [c for c in preferred_cols if c in items_df.columns] + [
                c for c in items_df.columns if c not in preferred_cols
            ]
            st.dataframe(items_df[cols], width='stretch')
        else:
            st.caption("No action items were extracted from this transcript.")

        st.download_button(
            "Download structured JSON",
            data=json.dumps(data, indent=2),
            file_name="meeting_summary.json",
            mime="application/json",
        )
