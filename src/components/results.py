"""
results.py - shows a program's final answer in plain language.

Uses the assembler's labels in the data region (addresses 0x80 and up,
the project's documented code/data convention). A label whose value
changed while running is a result; one that did not was an input.

The panel is rendered inside a styled "p01-results-panel" card so the
final answer stands out in plain language.
"""
from __future__ import annotations

import streamlit as st

from src.processor.simulator import Simulator, Status

DATA_REGION_START = 0x80


def _data_labels(sim: Simulator) -> list[tuple[str, int]]:
    """(name, address) pairs of labels in the data region, ordered by address."""
    labels = [(name, address) for name, address in sim.assembly.labels.items()
              if address >= DATA_REGION_START]
    return sorted(labels, key=lambda item: item[1])


def render_results(sim: Simulator) -> None:
    st.subheader("Results")

    if sim.status in (Status.EMPTY, Status.ERROR):
        st.info("Assemble a program in the first tab, then run it here. "
                "Its answer will appear in this panel.")
        return

    if sim.status == Status.READY:
        st.info("The program is ready. Press Run to start it, or Step to "
                "work through it one instruction at a time.")
        return

    if sim.status in (Status.RUNNING, Status.PAUSED):
        if "limit" in sim.message.lower():
            st.warning(f"{sim.message} This usually means the program is an "
                      "infinite loop, so no final result is available.")
        else:
            st.write(f"Still running — {sim.cycles_used()} instructions done so far. "
                     "The results will appear here as soon as the program halts.")
        return

    # HALTED
    if sim.cpu.halt_reason == "HLT executed":
        st.success(f"The program finished successfully in {sim.cycles_used()} cycles.")
    else:
        st.warning(f"The program stopped early: {sim.cpu.halt_reason}. "
                   "The values below may be partial results.")

    labels = _data_labels(sim)
    if not labels:
        st.caption("This program has no named data labels, so check the "
                   "Memory & History tab to see its output.")
        return

    st.markdown(
        '<div class="p01-results-panel">'
        "<h3 style=\"margin-top:0;\">The program's final values</h3>"
        "<p style=\"color:#90A4AE; margin-top:0;\">"
        "These are the labels in the data area (0x80 and above). "
        "Values that changed while running are the program's results; "
        "unchanged values were its inputs.</p>"
        "</div>"
    )

    initial = sim.assembly.image
    memory = sim.cpu.memory
    for name, address in labels:
        before = initial.get(address, 0)
        after = memory.read(address)
        changed = before != after
        row = (
            f'<div class="{"p01-result-item changed" if changed else "p01-result-item"}">'
            f'<span class="p01-result-label">{name}</span>'
            f'<span class="p01-result-value">{after}  (0x{after:02X})</span>'
            f'<div class="p01-result-detail">'
            f"started as {before} (0x{before:02X}) — {'this is the result' if changed else 'unchanged'}"
            f"</div>"
            f"</div>"
        )
        st.markdown(row, unsafe_allow_html=True)
