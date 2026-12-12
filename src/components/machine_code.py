"""
machine_code.py - the machine-code viewer.

Shows the assembled listing: address, hex bytes, mnemonic and operand.
The instruction the PC is about to execute is marked with an arrow.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from src.processor.simulator import Simulator


def _rows(sim: Simulator) -> list[dict]:
    rows: list[dict] = []
    pc = sim.cpu.pc
    for line in sim.assembly.listing:
        if not line.data:
            continue
        opcode = line.data[0]
        operand = line.data[1] if len(line.data) > 1 else None
        rows.append({
            "Next": "▶" if line.address == pc else "",
            "Address": f"0x{line.address:02X}",
            "Machine code": " ".join(f"{b:02X}" for b in line.data),
            "Opcode": f"{opcode:02X}",
            "Operand": "-" if operand is None else f"{operand:02X}",
            "Source": line.source.strip(),
            "Line": line.line_no,
        })
    return rows


def render_machine_code(sim: Simulator) -> None:
    st.subheader("Machine-code viewer")

    if sim.assembly is None:
        st.info("Assemble a program to see its machine code.")
        return

    rows = _rows(sim)
    if not rows:
        st.info("The program produced no instruction bytes.")
        return

    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
        height=min(60 + 35 * len(rows), 420),
    )
    st.caption(
        f"Code bytes: {sim.assembly.code_bytes} · Data bytes: {sim.assembly.data_bytes} · "
        "▶ marks the next instruction at the PC"
    )