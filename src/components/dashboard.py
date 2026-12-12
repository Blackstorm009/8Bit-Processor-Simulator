"""
dashboard.py - processor status banner and register metric cards.

Reads the simulator and displays it. It never changes the simulator.
Each card carries a one-line plain-English explanation so the page can
be read by someone who has not studied the architecture.
"""
from __future__ import annotations

import streamlit as st

from src.processor.simulator import Simulator, Status

# Plain-English "what to do next" shown next to each status.
_STATUS_HINTS = {
    Status.READY: "Your program is assembled. Press Run, or Step through it one instruction at a time.",
    Status.RUNNING: "The program is running — Stop will pause it, Run keeps it going.",
    Status.PAUSED: "Execution is paused. Continue with Step or Run, or Reset to start over.",
    Status.HALTED: "The program has finished. Its results are shown below.",
    Status.ERROR: "The assembler found a mistake. Fix the line shown in the first tab, then Assemble again.",
    Status.EMPTY: "No program loaded yet. Go to the first tab, load a sample, and press Assemble.",
}


def _status_banner(sim: Simulator) -> None:
    hint = _STATUS_HINTS[sim.status]

    badge_kind = f"p01-status-{sim.status.value.lower()}"
    st.markdown(
        f'<div class="{badge_kind}">'
        f'<span class="dot"></span>'
        f'<b>{sim.status.value}</b>&nbsp;{sim.message} · {hint}</div>',
        unsafe_allow_html=True,
    )


def render_dashboard(sim: Simulator) -> None:
    """Draw the status banner and the register cards."""
    st.subheader("Processor dashboard")
    _status_banner(sim)

    s = sim.state()
    cols = st.columns(6)
    cols[0].metric("Accumulator (ACC)", f"0x{s['ACC']:02X}",
                   f"{s['ACC']} decimal · the number the processor is holding",
                   delta_color="off")
    cols[1].metric("Index (X)", f"0x{s['X']:02X}",
                   f"{s['X']} decimal · used by indexed loads (LDAX)",
                   delta_color="off")
    cols[2].metric("Program counter (PC)", f"0x{s['PC']:02X}",
                   "address of the next instruction to run",
                   delta_color="off")
    cols[3].metric("Instruction reg (IR)", f"0x{s['IR']:02X}",
                   f"the instruction just fetched · operand 0x{s['OPR']:02X}",
                   delta_color="off")
    cols[4].metric("Flags (Z N C)", f"{int(s['Z'])} {int(s['N'])} {int(s['C'])}",
                   "Z: last result was zero · N: last result negative · "
                   "C: carry or borrow",
                   delta_color="off")
    cols[5].metric("Cycles", str(s["cycles"]), "instructions executed so far",
                   delta_color="off")
