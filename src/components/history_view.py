"""
history_view.py - the execution history and the fetch-decode-execute detail.

Shows the most recent instruction in full, then a compact step log.
The log defaults to the last few steps; "show all" reveals the whole run.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from src.processor.simulator import Simulator

DEFAULT_ROWS = 10   # steps shown by default; "show all" reveals the rest


def _latest_detail(sim: Simulator) -> None:
    rec = sim.last_record()
    next_pc = (rec.address + 2) & 0xFF

    st.markdown(
        f"**Cycle {rec.cycle}**  ·  current instruction `{rec.syntax}` "
        f"at address `0x{rec.address:02X}`"
    )

    fetch_col, decode_col, execute_col = st.columns(3)
    with fetch_col:
        st.markdown("**1. Fetch**")
        st.code(
            f"IR  <- M[0x{rec.address:02X}] = {rec.ir:02X}\n"
            f"OPR <- M[0x{(rec.address + 1) & 0xFF:02X}] = {rec.opr:02X}\n"
            f"PC  <- 0x{next_pc:02X}",
            language=None,
        )
    with decode_col:
        st.markdown("**2. Decode**")
        st.code(
            f"opcode {rec.ir:02X} -> {rec.syntax}\n"
            f"operand {rec.opr:02X}",
            language=None,
        )
    with execute_col:
        st.markdown("**3. Execute**")
        st.code(rec.description, language=None)

    st.markdown("**Resulting state**")
    s1, s2, s3, s4 = st.columns(4)
    s1.metric("ACC", f"0x{rec.acc_after:02X}", f"was 0x{rec.acc_before:02X}", delta_color="off")
    s2.metric("PC", f"0x{rec.pc_after:02X}")
    s3.metric("Flags (Z N C)", f"{int(rec.z)} {int(rec.n)} {int(rec.c)}")
    s4.metric("Memory cells changed", str(len(rec.memory_writes)))


def _table_rows(records, limit: int | None) -> list[dict]:
    """Reduced-column rows for the step log, newest first."""
    shown = records if limit is None else records[-limit:]
    rows: list[dict] = []
    for r in reversed(list(shown)):
        rows.append({
            "Cycle": r.cycle,
            "Instruction": r.syntax,
            "Effect": r.description,
            "ACC": f"{r.acc_before} -> {r.acc_after}",
            "Flags (Z N C)": f"{int(r.z)} {int(r.n)} {int(r.c)}",
        })
    return rows


def render_history(sim: Simulator) -> None:
    """Draw the latest step in detail and the compact step log."""
    st.subheader("Execution history")

    if sim.last_record() is None:
        st.info("No instructions have run yet. Press Step or Run.")
        return

    _latest_detail(sim)

    total = len(sim.history)
    show_all = (
        st.checkbox(f"Show all {total} steps", value=False, key="history_show_all")
        if total > DEFAULT_ROWS else False
    )
    limit = None if show_all else DEFAULT_ROWS
    shown = total if show_all else min(DEFAULT_ROWS, total)

    st.caption(
        f"Step log — showing the last {shown} of {total} "
        f"instruction{'s' if total != 1 else ''}. "
        "Earlier memory writes and addresses are in the Memory viewer."
    )
    st.dataframe(
        pd.DataFrame(_table_rows(sim.history, limit)),
        hide_index=True,
        height=360,
    )