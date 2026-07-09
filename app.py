"""
Cardiorenal Review Simulator
=============================
AI-powered journal peer-review simulator for medical narrative review
manuscripts (nephrology / cardiology focus).

Tech: Streamlit · Gemini 2.0 Flash · BioPython (PubMed Entrez)
"""

import streamlit as st
import json
import time
import re
import textwrap
from datetime import datetime, timezone

# ---------------------------------------------------------------------------
# Page configuration (MUST be first Streamlit call)
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Cardiorenal Review Simulator",
    page_icon="🫀",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom CSS for a clean, professional medical-journal aesthetic
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    /* ---- Google Font ---- */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    /* ---- Sidebar ---- */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%);
    }
    section[data-testid="stSidebar"] * {
        color: #e2e8f0 !important;
    }
    section[data-testid="stSidebar"] .stTextInput > div > div > input,
    section[data-testid="stSidebar"] .stTextInput > div > div > input::placeholder {
        color: #cbd5e1 !important;
    }

    /* ---- Main header gradient ---- */
    .main-header {
        background: linear-gradient(135deg, #0f766e 0%, #1e40af 50%, #7c3aed 100%);
        padding: 2rem 2.5rem;
        border-radius: 16px;
        margin-bottom: 1.5rem;
        color: white;
    }
    .main-header h1 {
        font-size: 2.2rem;
        font-weight: 700;
        margin: 0 0 0.5rem 0;
        letter-spacing: -0.5px;
    }
    .main-header p {
        font-size: 1.05rem;
        opacity: 0.92;
        margin: 0;
        line-height: 1.6;
    }

    /* ---- Tab styling ---- */
    .stTabs [data-baseweb="tab-list"] {
        gap: 4px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px 8px 0 0;
        padding: 0.6rem 1rem;
        font-weight: 500;
        font-size: 0.88rem;
    }

    /* ---- Agent output cards ---- */
    .agent-card {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 1.5rem 2rem;
        margin: 0.5rem 0 1rem 0;
        line-height: 1.75;
    }

    /* ---- Progress badge ---- */
    .badge-running {
        display: inline-block;
        background: #fbbf24;
        color: #1e293b;
        font-size: 0.8rem;
        font-weight: 600;
        padding: 3px 12px;
        border-radius: 999px;
    }
    .badge-done {
        display: inline-block;
        background: #34d399;
        color: #064e3b;
        font-size: 0.8rem;
        font-weight: 600;
        padding: 3px 12px;
        border-radius: 999px;
    }

    /* ---- Hide default Streamlit footer ---- */
    footer { visibility: hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Session-state initialisation
# ---------------------------------------------------------------------------
AGENT_KEYS = [
    "editorial_desk",
    "sanra_audit",
    "reviewer_a",
    "reviewer_b",
    "reviewer_c",
    "citation_check",
    "final_decision",
]

AGENT_LABELS = {
    "editorial_desk":  "1️⃣ Editorial Desk",
    "sanra_audit":     "2️⃣ SANRA Score",
    "reviewer_a":      "3️⃣ Reviewer A (Nephrology)",
    "reviewer_b":      "4️⃣ Reviewer B (Cardiology)",
    "reviewer_c":      "5️⃣ Reviewer C (Skeptic)",
    "citation_check":  "6️⃣ Citations Check",
    "final_decision":  "7️⃣ FINAL DECISION LETTER",
}

for key in AGENT_KEYS:
    if key not in st.session_state:
        st.session_state[key] = None
if "pipeline_done" not in st.session_state:
    st.session_state["pipeline_done"] = False

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🔑 Configuration")
    api_key = st.text_input(
        "Gemini API Key",
        type="password",
        help="Get a free key at https://aistudio.google.com/apikey",
    )
    user_email = st.text_input(
        "Your Email",
        placeholder="name@example.com",
        help="Required by NCBI Entrez API (PubMed).",
    )

    st.markdown("---")
    st.markdown("### 🧪 Agent Toggles")
    agent_enabled = {}
    agent_enabled["editorial_desk"] = st.checkbox("Editorial Desk", value=True)
    agent_enabled["sanra_audit"]    = st.checkbox("SANRA Auditor", value=True)
    agent_enabled["reviewer_a"]     = st.checkbox("Reviewer A — Nephrology", value=True)
    agent_enabled["reviewer_b"]     = st.checkbox("Reviewer B — Cardiology", value=True)
    agent_enabled["reviewer_c"]     = st.checkbox("Reviewer C — Skeptic", value=True)
    agent_enabled["citation_check"] = st.checkbox("Citation Checker", value=True)
    agent_enabled["final_decision"] = st.checkbox("Final Decision Letter", value=True)

    st.markdown("---")
    run_button = st.button("🚀 Run Full Review", use_container_width=True, type="primary")

# ---------------------------------------------------------------------------
# Main page — header
# ---------------------------------------------------------------------------
st.markdown(
    """
    <div class="main-header">
        <h1>🫀🫘 Cardiorenal Review Simulator</h1>
        <p>
            AI-powered, multi-agent peer review for <b>cardiorenal narrative reviews</b>.<br>
            Paste your manuscript below, enter your Gemini API key in the sidebar, and
            launch a full simulated editorial pipeline — desk screening, SANRA audit,
            three specialist reviewers, PubMed citation verification, and a synthesized
            decision letter.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Manuscript input
# ---------------------------------------------------------------------------
col_input, col_upload = st.columns([3, 1])

with col_input:
    manuscript_text = st.text_area(
        "Paste your full manuscript text here",
        height=350,
        max_chars=100_000,
        placeholder="Paste the complete narrative review manuscript including title, abstract, body, and references …",
    )

with col_upload:
    st.markdown("##### Or upload a file")
    uploaded = st.file_uploader(
        "Upload .txt or .docx",
        type=["txt", "docx"],
        label_visibility="collapsed",
    )
    if uploaded is not None:
        if uploaded.name.endswith(".docx"):
            try:
                from docx import Document as DocxDocument

                doc = DocxDocument(uploaded)
                extracted = "\n".join(p.text for p in doc.paragraphs)
                manuscript_text = extracted
                st.success(f"Extracted {len(extracted):,} characters from **{uploaded.name}**")
            except Exception as exc:
                st.error(f"Error reading .docx: {exc}")
        else:
            raw = uploaded.read().decode("utf-8", errors="replace")
            manuscript_text = raw
            st.success(f"Loaded {len(raw):,} characters from **{uploaded.name}**")

# Word-count warning
if manuscript_text:
    wc = len(manuscript_text.split())
    if wc > 30_000:
        st.warning(
            f"⚠️ Your manuscript is approximately **{wc:,} words**. "
            "Very long texts may hit API token limits or take a long time to process."
        )

# ---------------------------------------------------------------------------
# System prompts
# ---------------------------------------------------------------------------
SYSTEM_PROMPTS: dict[str, str] = {
    "editorial_desk": textwrap.dedent("""\
        You are the Editor-in-Chief of a Q1 Scopus-indexed cardiorenal medicine journal.
        Desk-screen this NARRATIVE REVIEW. Ask:
        (1) NOVELTY: do recent reviews in JACC, Circulation, JASN, Kidney International,
        CJASN, or Cardiorenal Medicine already cover this? What is the unique angle?
        (2) TIMELINESS: does it incorporate recent landmark evidence (EMPA-KIDNEY, DELIVER,
        FLOW semaglutide-CKD, FINEARTS-HF, DAPA-CKD, FIDELIO-DKD, FIGARO-DKD, STEP-HFpEF)?
        (3) UTILITY: will a practicing cardiologist or nephrologist change practice after reading?
        Output: verdict PASS or DESK REJECT, plus numbered justifications and fixes.
        Be strict but constructive.
    """),

    "sanra_audit": textwrap.dedent("""\
        You are a review-quality methodologist. Score this narrative review on the SANRA scale.
        For each of the 6 items give a score 0 (missing), 1 (partial), or 2 (complete),
        quote evidence from the text, and state what is needed for a 2.
        Items:
        1. Justification of the review's importance (why now?)
        2. Concrete aims or questions stated
        3. Description of the literature search (databases, keywords, date range)
        4. Referencing: key statements cited, preferring RCTs/meta-analyses
        5. Scientific reasoning: evidence levels acknowledged, conflicting data balanced
        6. Appropriate data presentation: effect sizes with HR/RR/CI when quoting trials
        Output a table, total score /12, and verdict: ≥10 submission-ready,
        7-9 needs work, <7 major revision.
    """),

    "reviewer_a": textwrap.dedent("""\
        You are a professor of nephrology with KDIGO guideline committee experience,
        peer-reviewing this narrative review. Check: correct KDIGO CKD staging (eGFR +
        albuminuria heatmap), CKD-EPI 2021 race-free equation, cardiorenal syndrome Ronco
        types 1-5 used correctly, currency of evidence (SGLT2i: DAPA-CKD/EMPA-KIDNEY;
        finerenone: FIDELIO/FIGARO; GLP-1 RA: FLOW trial), KDIGO 2024 guideline alignment,
        hyperkalemia management enabling RAASi continuation, four-pillars concept.
        Flag outdated claims.
        Output: Summary paragraph, MAJOR COMMENTS (numbered), MINOR COMMENTS (numbered),
        Recommendation: Reject / Major Revision / Minor Revision / Accept.
    """),

    "reviewer_b": textwrap.dedent("""\
        You are a professor of cardiology and heart failure specialist, peer-reviewing
        this narrative review. Check: HF classification (HFrEF/HFmrEF/HFpEF, universal
        definition), GDMT four pillars and how CKD modifies them, 2023 ESC and 2022
        AHA/ACC/HFSA guideline concordance, permissive creatinine rise after RAASi/SGLT2i
        initiation, diuretic resistance and decongestion in cardiorenal syndrome,
        acknowledgment that CKD/ESKD patients are often excluded from CV trials.
        Output: Summary, MAJOR COMMENTS (numbered), MINOR COMMENTS (numbered),
        Recommendation: Reject / Major Revision / Minor Revision / Accept.
    """),

    "reviewer_c": textwrap.dedent("""\
        You are the infamous 'Reviewer 2' — the harshest skeptical methodologist.
        Hunt for: cherry-picked evidence (negative/neutral trials ignored), causal language
        from observational data, 'emerging evidence' backed by one small study, missing
        expected sections, absence of summary tables or original figures, conclusions
        stronger than evidence, abstract promising content the body never delivers,
        soft limitations section. Every criticism must be numbered, specific, and actionable.
        Output: MAJOR COMMENTS, MINOR COMMENTS, Recommendation: Reject / Major Revision /
        Minor Revision / Accept.
    """),

    "citation_extract": textwrap.dedent("""\
        Extract ALL references / citations from the manuscript below.
        Return ONLY a valid JSON array of objects, each with the key "title"
        containing the reference title (article title only, no journal name or authors).
        If you cannot find any references, return an empty JSON array: []
        Do NOT include any explanation text — ONLY the JSON array.
    """),

    "final_decision": textwrap.dedent("""\
        You are the Handling Editor. You receive the desk screening, SANRA audit,
        three peer reviews, and citation report (all provided below). Produce:
        1) FINAL DECISION: REJECT / MAJOR REVISION / MINOR REVISION / ACCEPT
        2) A formal decision letter synthesizing reviewer consensus and disagreements
        3) A prioritized revision checklist: CRITICAL (must fix), IMPORTANT, MINOR
        4) Three realistic target journals that accept unsolicited cardiorenal narrative
           reviews (e.g., Cardiorenal Medicine, Reviews in Cardiovascular Medicine,
           Heart Failure Reviews, International Urology and Nephrology, Kidney Medicine),
           matched to the manuscript's quality.
    """),
}

AGENT_TEMPERATURES: dict[str, float] = {
    "editorial_desk": 0.3,
    "sanra_audit":    0.2,
    "reviewer_a":     0.7,
    "reviewer_b":     0.7,
    "reviewer_c":     0.9,
    "citation_extract": 0.1,
    "final_decision": 0.4,
}

# ---------------------------------------------------------------------------
# Gemini helper
# ---------------------------------------------------------------------------

def call_gemini(
    api_key: str,
    system_prompt: str,
    user_content: str,
    temperature: float = 0.5,
) -> str:
    """Call the Gemini API and return the text response."""
    import google.generativeai as genai

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(
        model_name="gemini-2.0-flash",
        system_instruction=system_prompt,
        generation_config=genai.types.GenerationConfig(
            temperature=temperature,
            max_output_tokens=8192,
        ),
    )
    response = model.generate_content(user_content)
    return response.text


# ---------------------------------------------------------------------------
# PubMed / Entrez helpers
# ---------------------------------------------------------------------------

def search_pubmed(title: str, email: str) -> dict:
    """Search PubMed for a reference title; check for retraction."""
    from Bio import Entrez

    Entrez.email = email
    result: dict = {"title": title, "status": "⚠️ Not Found", "pmid": "—", "year": "—"}

    try:
        # Search by title
        handle = Entrez.esearch(db="pubmed", term=f'"{title}"', retmax=1)
        record = Entrez.read(handle)
        handle.close()

        if int(record.get("Count", 0)) == 0:
            # Fallback: looser search without exact-match quotes
            handle = Entrez.esearch(db="pubmed", term=title, retmax=1)
            record = Entrez.read(handle)
            handle.close()

        if int(record.get("Count", 0)) > 0:
            pmid = record["IdList"][0]
            result["pmid"] = pmid
            result["status"] = "✅ Verified"

            # Fetch publication year
            try:
                fetch_handle = Entrez.esummary(db="pubmed", id=pmid, retmode="xml")
                summary = Entrez.read(fetch_handle)
                fetch_handle.close()
                pub_date = summary[0].get("PubDate", "")
                year_match = re.search(r"(\d{4})", str(pub_date))
                if year_match:
                    result["year"] = year_match.group(1)
            except Exception:
                pass

            # Retraction check
            try:
                time.sleep(0.4)
                ret_handle = Entrez.esearch(
                    db="pubmed",
                    term=f'{pmid}[UID] AND "Retracted Publication"[PT]',
                    retmax=1,
                )
                ret_record = Entrez.read(ret_handle)
                ret_handle.close()
                if int(ret_record.get("Count", 0)) > 0:
                    result["status"] = "🚨 RETRACTED"
            except Exception:
                pass

    except Exception as exc:
        result["status"] = f"⚠️ Error: {exc}"

    return result


# ---------------------------------------------------------------------------
# Pipeline execution
# ---------------------------------------------------------------------------

def run_pipeline(
    api_key: str,
    email: str,
    manuscript: str,
    enabled: dict[str, bool],
):
    """Execute the sequential review pipeline, writing results to session_state."""
    total_agents = sum(1 for k in AGENT_KEYS if enabled.get(k, False))
    completed = 0

    progress = st.progress(0, text="Initialising review pipeline …")
    status_container = st.status("🔄 Running review pipeline …", expanded=True)

    # ---- Agent 1: Editorial Desk ----
    if enabled.get("editorial_desk"):
        with status_container:
            st.write("📋 **Agent 1 — Editorial Desk Screening** …")
        try:
            result = call_gemini(
                api_key,
                SYSTEM_PROMPTS["editorial_desk"],
                f"MANUSCRIPT:\n\n{manuscript}",
                AGENT_TEMPERATURES["editorial_desk"],
            )
            st.session_state["editorial_desk"] = result
        except Exception as exc:
            st.session_state["editorial_desk"] = f"❌ Error: {exc}"
        completed += 1
        progress.progress(completed / total_agents, text="Editorial Desk complete")

    # ---- Agent 2: SANRA Audit ----
    if enabled.get("sanra_audit"):
        with status_container:
            st.write("📊 **Agent 2 — SANRA Quality Audit** …")
        try:
            result = call_gemini(
                api_key,
                SYSTEM_PROMPTS["sanra_audit"],
                f"MANUSCRIPT:\n\n{manuscript}",
                AGENT_TEMPERATURES["sanra_audit"],
            )
            st.session_state["sanra_audit"] = result
        except Exception as exc:
            st.session_state["sanra_audit"] = f"❌ Error: {exc}"
        completed += 1
        progress.progress(completed / total_agents, text="SANRA Audit complete")

    # ---- Agent 3: Reviewer A (Nephrology) ----
    if enabled.get("reviewer_a"):
        with status_container:
            st.write("🫘 **Agent 3 — Reviewer A (Nephrology)** …")
        try:
            result = call_gemini(
                api_key,
                SYSTEM_PROMPTS["reviewer_a"],
                f"MANUSCRIPT:\n\n{manuscript}",
                AGENT_TEMPERATURES["reviewer_a"],
            )
            st.session_state["reviewer_a"] = result
        except Exception as exc:
            st.session_state["reviewer_a"] = f"❌ Error: {exc}"
        completed += 1
        progress.progress(completed / total_agents, text="Reviewer A complete")

    # ---- Agent 4: Reviewer B (Cardiology) ----
    if enabled.get("reviewer_b"):
        with status_container:
            st.write("🫀 **Agent 4 — Reviewer B (Cardiology)** …")
        try:
            result = call_gemini(
                api_key,
                SYSTEM_PROMPTS["reviewer_b"],
                f"MANUSCRIPT:\n\n{manuscript}",
                AGENT_TEMPERATURES["reviewer_b"],
            )
            st.session_state["reviewer_b"] = result
        except Exception as exc:
            st.session_state["reviewer_b"] = f"❌ Error: {exc}"
        completed += 1
        progress.progress(completed / total_agents, text="Reviewer B complete")

    # ---- Agent 5: Reviewer C (Skeptic) ----
    if enabled.get("reviewer_c"):
        with status_container:
            st.write("🔍 **Agent 5 — Reviewer C (Skeptic)** …")
        try:
            result = call_gemini(
                api_key,
                SYSTEM_PROMPTS["reviewer_c"],
                f"MANUSCRIPT:\n\n{manuscript}",
                AGENT_TEMPERATURES["reviewer_c"],
            )
            st.session_state["reviewer_c"] = result
        except Exception as exc:
            st.session_state["reviewer_c"] = f"❌ Error: {exc}"
        completed += 1
        progress.progress(completed / total_agents, text="Reviewer C complete")

    # ---- Agent 6: Citation Checker ----
    if enabled.get("citation_check"):
        with status_container:
            st.write("📚 **Agent 6 — Citation Checker** …")
        try:
            # Step 1: Extract references via Gemini
            raw_json = call_gemini(
                api_key,
                SYSTEM_PROMPTS["citation_extract"],
                f"MANUSCRIPT:\n\n{manuscript}",
                AGENT_TEMPERATURES["citation_extract"],
            )

            # Parse JSON from the response (handle markdown-wrapped JSON)
            json_text = raw_json.strip()
            if json_text.startswith("```"):
                json_text = re.sub(r"^```(?:json)?\s*", "", json_text)
                json_text = re.sub(r"\s*```$", "", json_text)

            references: list[dict] = json.loads(json_text)
            titles = [r.get("title", "") for r in references if r.get("title")]

            if not titles:
                st.session_state["citation_check"] = (
                    "No references could be extracted from the manuscript."
                )
            else:
                # Step 2 & 3: Verify each title on PubMed
                with status_container:
                    st.write(f"   Verifying **{len(titles)}** references on PubMed …")

                pubmed_results: list[dict] = []
                for i, title in enumerate(titles):
                    res = search_pubmed(title, email)
                    pubmed_results.append(res)
                    time.sleep(0.4)  # rate-limit

                # Build markdown table
                lines = [
                    "| # | Reference | Status | PMID | Year |",
                    "|---|-----------|--------|------|------|",
                ]
                verified = 0
                retracted = 0
                recent = 0
                current_year = datetime.now(timezone.utc).year
                for idx, r in enumerate(pubmed_results, 1):
                    short_title = r["title"][:80] + ("…" if len(r["title"]) > 80 else "")
                    lines.append(
                        f"| {idx} | {short_title} | {r['status']} | {r['pmid']} | {r['year']} |"
                    )
                    if "Verified" in r["status"]:
                        verified += 1
                    if "RETRACTED" in r["status"]:
                        retracted += 1
                    if r["year"] != "—":
                        try:
                            if int(r["year"]) >= current_year - 5:
                                recent += 1
                        except ValueError:
                            pass

                total = len(pubmed_results)
                pct_verified = (verified / total * 100) if total else 0
                pct_recent = (recent / total * 100) if total else 0

                summary_parts = [
                    "\n\n---\n",
                    f"### Summary\n",
                    f"- **Total references extracted:** {total}",
                    f"- **Verified on PubMed:** {verified}/{total} ({pct_verified:.0f}%)",
                    f"- **Published in last 5 years:** {recent}/{total} ({pct_recent:.0f}%)",
                ]
                if retracted:
                    summary_parts.append(
                        f"- 🚨 **Retracted publications found:** {retracted}"
                    )

                # List problem references
                problems = [r for r in pubmed_results if "Verified" not in r["status"]]
                if problems:
                    summary_parts.append("\n#### ⚠️ Problem References")
                    for r in problems:
                        summary_parts.append(f"- **{r['status']}**: {r['title']}")

                citation_output = "\n".join(lines) + "\n" + "\n".join(summary_parts)
                st.session_state["citation_check"] = citation_output

        except json.JSONDecodeError:
            st.session_state["citation_check"] = (
                "⚠️ Could not parse reference list from the manuscript. "
                "The AI may not have returned valid JSON.\n\n"
                f"**Raw output:**\n```\n{raw_json[:2000]}\n```"
            )
        except Exception as exc:
            st.session_state["citation_check"] = f"❌ Error: {exc}"

        completed += 1
        progress.progress(completed / total_agents, text="Citation Check complete")

    # ---- Agent 7: Final Decision / Meta-Editor ----
    if enabled.get("final_decision"):
        with status_container:
            st.write("⚖️ **Agent 7 — Meta-Editor: Final Decision** …")
        try:
            # Assemble prior outputs
            prior_sections = []
            label_map = {
                "editorial_desk": "EDITORIAL DESK SCREENING",
                "sanra_audit":    "SANRA QUALITY AUDIT",
                "reviewer_a":     "REVIEWER A (NEPHROLOGY)",
                "reviewer_b":     "REVIEWER B (CARDIOLOGY)",
                "reviewer_c":     "REVIEWER C (SKEPTIC)",
                "citation_check": "CITATION VERIFICATION REPORT",
            }
            for k, heading in label_map.items():
                content = st.session_state.get(k)
                if content:
                    prior_sections.append(f"=== {heading} ===\n{content}")

            combined = "\n\n".join(prior_sections)

            user_prompt = (
                f"MANUSCRIPT:\n\n{manuscript}\n\n"
                f"--- REVIEWER REPORTS ---\n\n{combined}"
            )

            result = call_gemini(
                api_key,
                SYSTEM_PROMPTS["final_decision"],
                user_prompt,
                AGENT_TEMPERATURES["final_decision"],
            )
            st.session_state["final_decision"] = result
        except Exception as exc:
            st.session_state["final_decision"] = f"❌ Error: {exc}"
        completed += 1
        progress.progress(completed / total_agents, text="Final Decision complete")

    progress.progress(1.0, text="✅ All agents complete!")
    status_container.update(label="✅ Review pipeline finished!", state="complete")
    st.session_state["pipeline_done"] = True


# ---------------------------------------------------------------------------
# Run button logic
# ---------------------------------------------------------------------------
if run_button:
    # Validation
    if not api_key:
        st.error("🔑 Please enter your **Gemini API key** in the sidebar.")
    elif not user_email or "@" not in user_email:
        st.error("📧 Please enter a valid **email address** in the sidebar (required for PubMed).")
    elif not manuscript_text or len(manuscript_text.strip()) < 200:
        st.error("📝 Please paste or upload a manuscript (at least 200 characters).")
    else:
        # Clear previous results
        for k in AGENT_KEYS:
            st.session_state[k] = None
        st.session_state["pipeline_done"] = False

        run_pipeline(api_key, user_email, manuscript_text, agent_enabled)

# ---------------------------------------------------------------------------
# Results display — tabs
# ---------------------------------------------------------------------------
has_any_result = any(st.session_state.get(k) is not None for k in AGENT_KEYS)

if has_any_result:
    st.markdown("---")
    st.markdown("## 📄 Review Results")

    tab_names = [AGENT_LABELS[k] for k in AGENT_KEYS if agent_enabled.get(k, True)]
    active_keys = [k for k in AGENT_KEYS if agent_enabled.get(k, True)]

    if tab_names:
        tabs = st.tabs(tab_names)
        for tab, key in zip(tabs, active_keys):
            with tab:
                content = st.session_state.get(key)
                if content:
                    st.markdown(
                        f'<div class="agent-card">\n\n{content}\n\n</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    st.info("This agent was not run or produced no output.")

    # ---- Download button ----
    if st.session_state.get("pipeline_done"):
        report_parts = [
            f"# Cardiorenal Review Simulator — Full Report",
            f"*Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}*\n",
        ]
        for key in AGENT_KEYS:
            content = st.session_state.get(key)
            if content:
                report_parts.append(f"---\n\n## {AGENT_LABELS[key]}\n\n{content}\n")

        full_report = "\n".join(report_parts)

        st.download_button(
            label="📥 Download Full Report (.md)",
            data=full_report,
            file_name="cardiorenal_review_report.md",
            mime="text/markdown",
            use_container_width=True,
        )

# ---------------------------------------------------------------------------
# Footer
# ---------------------------------------------------------------------------
st.markdown("---")
st.caption(
    "**Cardiorenal Review Simulator** · Powered by Google Gemini & PubMed Entrez · "
    "For educational and research purposes only — not a substitute for real peer review."
)
