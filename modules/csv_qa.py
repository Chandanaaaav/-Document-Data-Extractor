"""
Tab 2: CSV / Data Q&A Agent

Loads a CSV/Excel file, then answers plain-English questions by having
Claude generate a small pandas snippet, which we actually execute against
the loaded dataframe — the answer is never hallucinated from the model's
"impression" of the data, it's a computed number.
"""

import io
import traceback

import pandas as pd
import streamlit as st

from modules.llm_client import call_llm_json

CODE_GEN_SYSTEM_PROMPT = """You write short pandas snippets to answer questions about a \
dataframe called `df`. You are given the column names, dtypes, and a small sample of rows.

Respond with ONLY JSON in this schema:
{
  "reasoning": "one sentence on your approach",
  "code": "python code, using df, that assigns the final answer to a variable named result",
  "result_type": "scalar" | "dataframe" | "series"
}

Rules for the code:
- Only use `df`, `pd` (pandas), and built-ins. No imports, no file/network access, no exec/eval.
- The code must assign to a variable named `result`. Do not print anything.
- If the question asks "which X had the highest/lowest Y", `result` should be a small \
dataframe or series showing the relevant rows/values, not just a bare name — so the user \
can see the evidence.
- Keep the code short (a few lines). Prefer groupby/agg/sort_values over manual loops.
- Never mutate df in place in a way that would break re-use (use df.copy() if you need to \
modify anything).
"""

ALLOWED_BUILTINS = {
    "len": len, "sum": sum, "min": min, "max": max, "sorted": sorted,
    "round": round, "abs": abs, "range": range, "list": list, "dict": dict,
    "float": float, "int": int, "str": str, "bool": bool, "enumerate": enumerate,
    "zip": zip,
}


def _load_dataframe(uploaded_file) -> pd.DataFrame:
    name = uploaded_file.name.lower()
    if name.endswith((".xlsx", ".xls")):
        return pd.read_excel(uploaded_file)
    return pd.read_csv(uploaded_file)


def _profile_dataframe(df: pd.DataFrame) -> str:
    buf = io.StringIO()
    df.dtypes.to_string(buf)
    dtypes_str = buf.getvalue()
    sample = df.head(5).to_string()
    return (
        f"Shape: {df.shape[0]} rows x {df.shape[1]} columns\n\n"
        f"Columns and dtypes:\n{dtypes_str}\n\n"
        f"First 5 rows:\n{sample}"
    )


def _run_generated_code(code: str, df: pd.DataFrame):
    """Execute the model-generated snippet in a restricted namespace."""
    safe_globals = {"__builtins__": ALLOWED_BUILTINS, "pd": pd}
    safe_locals = {"df": df}
    exec(code, safe_globals, safe_locals)  # noqa: S102 — restricted namespace, no imports/builtins
    if "result" not in safe_locals:
        raise RuntimeError("Generated code did not assign a `result` variable.")
    return safe_locals["result"]


def answer_question(df: pd.DataFrame, question: str):
    """
    Returns (answer_text, supporting_object, generated_code).
    Raises on failure so the caller can show the error and the code that failed.
    """
    profile = _profile_dataframe(df)
    user_prompt = (
        f"Dataframe profile:\n{profile}\n\nQuestion: {question}\n\n"
        "Generate the pandas code to answer it."
    )
    spec = call_llm_json(CODE_GEN_SYSTEM_PROMPT, user_prompt, max_tokens=800)
    code = spec.get("code", "")
    if not code:
        raise ValueError("Model did not return any code.")

    result = _run_generated_code(code, df)

    # Ask the model for a one-line natural-language answer grounded in the real result,
    # so phrasing stays natural without re-introducing hallucination risk for the number itself.
    result_repr = result.to_string() if hasattr(result, "to_string") else str(result)
    summarize_prompt = (
        f"Question: {question}\n"
        f"Computed result (from real code execution, ground truth):\n{result_repr}\n\n"
        "Write ONE short sentence answering the question using ONLY this computed result."
    )
    from modules.llm_client import call_llm

    answer_text = call_llm(
        "You summarize a computed pandas result into one factual sentence. "
        "Never introduce numbers that aren't in the given result.",
        summarize_prompt,
        max_tokens=150,
    )
    return answer_text, result, code


def render_csv_qa_tab():
    st.subheader("📊 CSV / Data Q&A Agent")
    st.write(
        "Upload a CSV or Excel file, then ask questions in plain English. "
        "Every answer is backed by pandas code that actually runs against your data."
    )

    with st.expander("No file handy? Use the bundled sample"):
        st.write("`sample_data/sample_sales.csv` — regional quarterly sales data.")

    uploaded = st.file_uploader("Upload a CSV or Excel file", type=["csv", "xlsx", "xls"])

    df = None
    if uploaded is not None:
        try:
            df = _load_dataframe(uploaded)
        except Exception as exc:  # noqa: BLE001
            st.error(f"Could not read file: {exc}")
            return

        st.write(f"Loaded **{df.shape[0]} rows × {df.shape[1]} columns**.")
        st.dataframe(df.head(10), width='stretch')

    st.divider()
    question = st.text_input(
        "Ask a question about the data",
        placeholder="e.g. Which region grew fastest last quarter?",
        disabled=df is None,
    )

    if st.button("Get answer", type="primary", disabled=df is None or not question):
        with st.spinner("Generating and running analysis code..."):
            try:
                answer_text, result, code = answer_question(df, question)
            except Exception as exc:  # noqa: BLE001
                st.error(f"Could not answer the question: {exc}")
                st.code(traceback.format_exc(), language="text")
                return

        st.success(answer_text)

        st.markdown("**Supporting data**")
        if isinstance(result, pd.DataFrame):
            st.dataframe(result, width='stretch')
        elif isinstance(result, pd.Series):
            st.dataframe(result.to_frame(name="value"), width='stretch')
        else:
            st.metric(label="Result", value=str(result))

        with st.expander("Show generated pandas code"):
            st.code(code, language="python")
