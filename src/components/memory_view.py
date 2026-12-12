"""
memory_view.py - the 256-cell memory table.

Shows each cell in hex, decimal and binary. The cell the PC points at and
the cells changed by the last instruction are highlighted.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from src.processor.simulator import Simulator

CODE_LIMIT = 0x80   # by convention, addresses below this hold code


def _build_rows(sim: Simulator, only_used: bool, show_binary: bool) -> list[dict]:
    memory = sim.cpu.memory.snapshot()
    last = sim.last_record()
    changed = {addr for addr, _old, _new in last.memory_writes} if last else set()
    pc = sim.cpu.pc

    rows: list[dict] = []
    for addr, value in enumerate(memory):
        is_changed = addr in changed
        is_pc = addr == pc
        if only_used and value == 0 and not is_changed and not is_pc:
            continue
        if is_changed:
            note = "Changed"
        elif is_pc:
            note = "PC"
        else:
            note = ""
        row = {
            "Address": f"0x{addr:02X}",
            "Hex": f"{value:02X}",
            "Decimal": value,
            "Region": "Code" if addr < CODE_LIMIT else "Data",
            "Note": note,
        }
        if show_binary:
            row["Binary"] = f"{value:08b}"
        rows.append(row)
    return rows


def _row_style(row: pd.Series) -> list[str]:
    if row["Note"] == "Changed":
        css = "background-color: #4a3b00; color: #FFD54F; font-weight: 600"
    elif row["Note"] == "PC":
        css = "background-color: #0d3b4f; color: #B3E5FC"
    else:
        css = ""
    return [css] * len(row)


def render_memory(sim: Simulator) -> None:
    """Draw the memory viewer with a filter, optional binary column and highlighted rows."""
    st.subheader("Memory viewer")
    st.caption(
        "Addresses 0x00–0x7F hold the program (code); 0x80–0xFF hold its "
        "data. Yellow = changed by the last instruction; blue = the next "
        "instruction (PC)."
    )

    choice = st.radio(
        "Show",
        ["Used cells only", "All 256 cells"],
        horizontal=True,
        key="memory_filter",
        index=0,
    )
    show_binary = st.checkbox("Show binary column", value=False, key="memory_binary")
    rows = _build_rows(sim, only_used=(choice == "Used cells only"), show_binary=show_binary)

    last = sim.last_record()
    if last and last.memory_writes:
        changes = ", ".join(
            f"0x{addr:02X}: {old:02X} -> {new:02X}"
            for addr, old, new in last.memory_writes
        )
        st.caption(f"Changed by the last instruction: {changes}")
    else:
        st.caption("No memory changed by the last instruction.")

    if not rows:
        st.info("Memory is empty. Assemble a program to see its contents.")
        return

    df = pd.DataFrame(rows)
    st.dataframe(
        df.style.apply(_row_style, axis=1),
        hide_index=True,
        height=420,
    )