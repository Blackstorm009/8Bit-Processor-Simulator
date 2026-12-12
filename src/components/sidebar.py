"""
sidebar.py - project information, processor specifications and the
instruction reference.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from src.processor.instruction_set import INSTRUCTIONS, DIR, IDX, IMM, NONE

MODE_NAMES = {IMM: "Immediate", DIR: "Direct", IDX: "Indexed", NONE: "None"}


def render_sidebar() -> None:
    """Draw the sidebar. Only static reference information is shown here."""
    with st.sidebar:
        st.markdown("## P01 · 8-bit Processor")
        st.caption("Computer Architecture & Organization · NUST Balochistan Campus")

        with st.expander("Project information", expanded=True):
            st.markdown(
                "**Group 02**\n\n"
                "- Muhammad Moez Ali\n"
                "- Haseeb Ahmed"
            )

        with st.expander("Processor specifications", expanded=False):
            st.markdown(
                "- **Architecture:** accumulator-based, 8-bit\n"
                "- **Memory:** 256 bytes, shared by code and data\n"
                "- **Registers:** ACC, X, PC, IR, OPR\n"
                "- **Flags:** Z (zero), N (negative), C (carry or borrow)\n"
                "- **Instruction length:** 2 bytes (opcode, operand)\n"
                "- **Cycle:** one complete instruction\n"
                "- **Addressing:** immediate, direct, indexed"
            )

        with st.expander("The four tabs", expanded=False):
            st.markdown(
                "1. **Edit & Assemble** — write or load a program, turn it "
                "into machine code\n"
                "2. **Run & Results** — run or step the program, read its "
                "final answer\n"
                "3. **Memory & History** — inspect memory cells and every "
                "step\n"
                "4. **Reference & Help** — instruction table and plain-"
                "English explanations"
            )

        with st.expander("About this application", expanded=False):
            st.markdown(
                "A teaching simulator. The assembler converts mnemonics to "
                "hexadecimal machine code; the simulator runs that code one "
                "fetch-decode-execute cycle at a time."
            )


def instruction_reference_table() -> pd.DataFrame:
    """Build the instruction reference as a table, from the shared instruction set."""
    rows = [{
        "Opcode": f"{ins.opcode:02X}",
        "Syntax": ins.syntax,
        "Mode": MODE_NAMES[ins.mode],
        "Operation": ins.description,
        "Flags": ins.flags or "-",
    } for ins in INSTRUCTIONS]
    return pd.DataFrame(rows)