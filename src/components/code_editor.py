"""
code_editor.py - the assembly editor panel.

Provides the source text area, the Assemble, Clear and Load sample controls.
Sample programs are read from the programs/ folder.
"""
from __future__ import annotations

from pathlib import Path

import streamlit as st

from src.processor.simulator import Simulator

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PROGRAMS_DIR = PROJECT_ROOT / "programs"

SAMPLE_PROGRAMS: dict[str, str] = {
    "Addition": "addition.asm",
    "Multiplication by loop": "multiplication.asm",
    "Maximum of array": "maximum.asm",
    "Sum of array": "sum.asm",
    "Count positive / negative": "count_signs.asm",
}

PLACEHOLDER = (
    "; Write P01 assembly here, or choose a sample and press Load sample.\n"
    "LDA #5\n"
    "ADD #3\n"
    "HLT"
)


def read_sample(name: str) -> str | None:
    """Return the text of a sample program, or None if its file is missing or empty."""
    path = PROGRAMS_DIR / SAMPLE_PROGRAMS[name]
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8")
    return text if text.strip() else None


def _on_load_sample() -> None:
    name = st.session_state["sample_choice"]
    text = read_sample(name)
    if text is None:
        st.toast(f"{name}: programs/{SAMPLE_PROGRAMS[name]} is missing or empty", icon="⚠️")
        return
    st.session_state["source"] = text


def _on_clear() -> None:
    st.session_state["source"] = ""
    st.session_state["sim"].clear()


STEP_GUIDE = (
    "1. <b>Write or load</b> an assembly program<br>"
    "2. <b>Assemble</b> it to machine code<br>"
    "3. <b>Run</b> it (or Step through it one instruction at a time)<br>"
    "4. <b>See the results</b> in the Run &amp; Results tab"
)


def _render_step_guide() -> None:
    st.markdown(
        '<div class="p01-card">'
        "<h3>How to use this tab</h3>"
        "<p style='color:#90A4AE; margin-top:-0.5rem;'>" + STEP_GUIDE + "</p>"
        "</div>",
        unsafe_allow_html=True,
    )


def render_editor(sim: Simulator) -> None:
    """Draw the editor and handle Assemble, Clear and Load sample."""
    _render_step_guide()
    st.subheader("Assembly editor")

    left, right = st.columns([3, 2])

    with right:
        st.selectbox("Sample program", list(SAMPLE_PROGRAMS), key="sample_choice")
        st.button("Load sample", on_click=_on_load_sample, use_container_width=True)

    with left:
        st.text_area(
            "Assembly source",
            key="source",
            height=300,
            placeholder=PLACEHOLDER,
        )

    assemble_col, clear_col = st.columns(2)
    if assemble_col.button("Assemble", type="primary", use_container_width=True):
        source = st.session_state.get("source", "")
        if not source.strip():
            st.warning("The editor is empty. Write a program or load a sample first.")
        else:
            if sim.load(source):
                st.toast("Assembled — go to the Run & Results tab to run it.", icon="✅")
            else:
                st.toast("Fix the error, then assemble again.", icon="⚠️")
    clear_col.button("Clear", on_click=_on_clear, use_container_width=True)