# CSV / Data Q&A Agent — Sample Questions & How Numbers Are Computed

Dataset: `sample_data/sample_sales.csv` (24 rows — 4 regions × Widgets/Gadgets ×
quarters from Q1 2025 through Q2 2026).

## How the agent avoids hallucinating numbers

1. The app sends Claude the dataframe's **shape, column names/dtypes, and a 5-row
   sample** — never the full dataset as text (avoids the model "eyeballing" totals
   from a wall of text it may misread).
2. Claude responds with a **pandas code snippet** (JSON field `code`) that assigns
   its answer to a variable named `result`. It does not answer in prose at this step.
3. The app **actually executes that code** (`_run_generated_code` in
   `modules/csv_qa.py`) against the real, fully-loaded dataframe, inside a restricted
   namespace (`__builtins__` limited to a safe subset, no `import`, no file/network
   access, no `eval`/`exec` available to the generated code itself).
4. The **executed result** — a real number, Series, or DataFrame — is shown to the
   user directly as a table/metric, alongside the generated code (via an expander) so
   it's auditable.
5. A second, separate Claude call turns that already-computed result into one plain
   sentence, explicitly instructed to use only the numbers it was given. This step
   affects *phrasing* only — it cannot change the number, since the number was
   computed by step 3 before this call ever happens.

This means: if the generated pandas code is correct, the answer is guaranteed
correct (it's not a guess); if the code is subtly wrong, it will be wrong in an
*inspectable* way (the code is shown), rather than an invisible hallucination.

## Sample questions and verified answers

These were computed directly against `sample_data/sample_sales.csv` with pandas to
confirm the ground truth the agent should produce.

1. **"Which region had the highest total revenue?"**
   → **West**, with $509,600 in total revenue across all quarters.

2. **"Which region grew fastest in Q1 revenue from 2025 to 2026?"**
   → **South**, growing from $45,000 (Q1 2025) to $75,000 (Q1 2026), a **+66.7%**
   increase — faster than North (+37.5%), East (+35.7%), or West (+18.2%).

3. **"What was total revenue across all regions and quarters?"**
   → **$1,697,600**.

4. **"How many total units were sold?"**
   → **28,980 units**.

5. **"Which product line generated more revenue, Widgets or Gadgets?"**
   → **Gadgets**, with $870,100 vs. $827,500 for Widgets.

6. **"What is the average profit margin percentage by region?"**
   → All four regions show an identical **40.0%** margin ((revenue − cost) / revenue),
   since the sample data uses a flat 60% cost ratio throughout.

7. **"What was North region's average quarterly revenue in 2025?"**
   → **$70,625** (mean of North's four 2025 quarters: 60000, 67500, 75000, 80000).

8. **"What were the top 3 single quarter/region revenue results?"**
   → West Q4 2025 ($98,000), West Q1 2026 ($91,000), West Q2 2026 ($87,500).

9. **"Did total revenue increase or decrease from 2025 to 2026?"**
   → 2025 full-year revenue was **$1,057,700**. 2026 data only covers Q1–Q2
   ($639,900), so a direct full-year comparison isn't valid yet — the agent should
   flag this partial-year caveat rather than imply a decline.

10. **"How many rows are in the dataset and what regions are represented?"**
    → **24 rows**; regions are **North, South, East, West**.

## Known limitations of the Q&A agent

- Correctness depends on the **generated code being correct** — complex, multi-step
  statistical questions (e.g. "statistically significant trend") are more likely to
  produce a plausible-looking but simplistic snippet.
- The model only sees a **5-row sample** for schema understanding; it can occasionally
  misjudge a column's meaning if the sample rows aren't representative (e.g. a column
  that's numeric except for a few text values further down).
- **Partial-year data** (like 2026 only having Q1–Q2) is not automatically detected —
  as shown in Q9 above, a poorly-scoped question can produce a technically-correct but
  misleading comparison unless the question is asked carefully or the model happens
  to flag the caveat itself.
- No support yet for **joins across multiple uploaded files** — one file at a time.
