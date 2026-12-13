import os
import time
import traceback

import pandas as pd
import streamlit as st

from crew import run_analysis
from tools.runtime_checker import check_file

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

MAX_LINES = 150   # keeps each request small enough for the free API limits


def friendly_error(exc: Exception):
    """Turn a raw exception into (short message, what to do)."""
    text = f"{type(exc).__name__}: {exc}".lower()

    if any(k in text for k in ("rate limit", "ratelimit", "429", "tokens per minute",
                               "request too large", "quota")):
        return ("The AI service has reached its usage limit for now.",
                "Please wait about a minute and click Analyze again. "
                "Shorter code uses fewer tokens.")
    if "litellm" in text:
        return ("A required package (litellm) is missing in this Python environment.",
                "Activate the project's virtual environment, then start the app with: "
                "python -m streamlit run main.py")
    if any(k in text for k in ("groq_api_key", "api key", "api_key", "401", "authentication")):
        return ("The AI service key is missing or was not accepted.",
                "Check GROQ_API_KEY in the .env file, then restart the app.")
    if any(k in text for k in ("timeout", "timed out", "connection", "network")):
        return ("Could not reach the AI service.",
                "Check your internet connection and try again.")
    return ("Something went wrong while analyzing the code.",
            "Please try again. If it keeps failing, open the technical details below.")


st.set_page_config(page_title="Bug Detector & Explainer", layout="wide")
st.title("Bug Detector & Explainer")
st.caption("A multi-agent system built with CrewAI: finds syntax, runtime and logical errors.")

# ---------- Input ----------
uploaded = st.file_uploader("Upload a Python file (optional)", type=["py"])
default_code = uploaded.getvalue().decode("utf-8", errors="replace") if uploaded else ""

code = st.text_area("Python code", value=default_code, height=300)

intent = st.text_area(
    "What should this code do? (optional, needed to find logical errors)",
    placeholder="Example: add(a, b) should return the sum of a and b",
    height=100,
)

if st.button("Analyze", type="primary"):
    if not code.strip():
        st.warning("Please paste some code or upload a file first.")
        st.stop()

    if len(code.splitlines()) > MAX_LINES:
        st.warning(f"This demo analyzes up to {MAX_LINES} lines at a time. "
                   "Please paste a shorter piece of code.")
        st.stop()

    # Save the code to a temporary file inside uploads/
    file_path = os.path.join(UPLOAD_DIR, f"code_{int(time.time())}.py")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(code)

    try:
        # ---------- Step 1: fast checks (no LLM) ----------
        st.subheader("1. Syntax and runtime check")
        checks = check_file(file_path)

        if "error" in checks:
            st.error(checks["error"])
        else:
            syntax = checks["syntax"]
            runtime = checks["runtime"] or {}

            if not syntax.get("ok"):
                st.error(f"Syntax error on line {syntax.get('line')}: {syntax.get('message')}")
            else:
                st.success("No syntax errors.")
                if runtime.get("ok") is False:
                    st.error(
                        f"Runtime error ({runtime.get('error_type')}) "
                        f"on line {runtime.get('line')}: {runtime.get('message')}"
                    )
                else:
                    st.success("Code ran without crashing.")
                    if runtime.get("stdout"):
                        st.code(runtime["stdout"], language="text")

        # ---------- Step 2: agents ----------
        st.subheader("2. Agent analysis")
        started = time.time()
        result, error, error_trace = None, None, ""

        with st.status("Agents are working on your code...", expanded=True) as status:

            def show_progress(message: str):
                st.write(f"`{int(time.time() - started):>3}s`  {message}")

            try:
                result = run_analysis(file_path, intent, on_progress=show_progress)
            except Exception as exc:
                error, error_trace = exc, traceback.format_exc()
                status.update(label="Analysis could not finish", state="error", expanded=False)
            else:
                if result["parse_error"]:
                    status.update(label="Analysis failed", state="error", expanded=True)
                else:
                    took = int(time.time() - started)
                    status.update(label=f"Analysis complete in {took}s",
                                  state="complete", expanded=False)

        if error is not None:
            title, tip = friendly_error(error)
            st.error(title)
            st.info(tip + " The syntax and runtime check above is still valid.")
            with st.expander("Technical details"):
                st.code(error_trace, language="text")
            st.stop()

        if result["parse_error"]:
            st.error(result["parse_error"])
            with st.expander("Raw agent output"):
                st.text(result["raw_analysis"])
        elif not result["findings"]:
            st.success("No bugs found.")
            if result["intent"] == "Not provided":
                st.info("No intent was given, so logical errors were not checked.")
        else:
            findings = result["findings"]
            st.dataframe(
                pd.DataFrame(findings)[
                    ["bug_id", "category", "function", "line_start",
                     "line_end", "risk_score", "confidence", "evidence"]
                ],
                use_container_width=True,
                hide_index=True,
            )

            for item in findings:
                title = (
                    f"{item['bug_id']} | {item['category']} | "
                    f"line {item['line_start']} | risk {item['risk_score']}"
                )
                with st.expander(title):
                    st.write(item["evidence"])
                    if item.get("expected") or item.get("actual"):
                        st.write(f"**You wanted:** {item['expected']}")
                        st.write(f"**Code does:** {item['actual']}")

        if result["explanation"]:
            st.subheader("3. Explanation and fixes")
            st.markdown(result["explanation"])

    finally:
        if os.path.exists(file_path):
            os.remove(file_path)