"""
controls.py - Step, Run, Stop and Reset.

Run works in batches. Clicking Run marks the simulator as running, and the
page reruns itself until the program halts or Stop is pressed. Each rerun
executes one batch, so the page stays responsive.
"""
from __future__ import annotations

import time

import streamlit as st

from src.processor.simulator import Simulator, Status

BATCH_SIZE = 25        # instructions per rerun while running
RUN_DELAY = 0.15       # seconds between batches, so the animation is readable


def render_controls(sim: Simulator) -> None:
    st.subheader("Execution controls")

    can_step = sim.status in (Status.READY, Status.PAUSED, Status.RUNNING, Status.HALTED)
    can_run = sim.status in (Status.READY, Status.PAUSED)
    running = sim.status == Status.RUNNING

    c1, c2, c3, c4 = st.columns(4)

    if c1.button("Step", use_container_width=True, disabled=not can_step or running):
        sim.step()

    if c2.button("Run", type="primary", use_container_width=True, disabled=not can_run):
        sim.status = Status.RUNNING
        sim.message = "Running..."
        st.rerun()

    if c3.button("Stop", use_container_width=True, disabled=not running):
        sim.stop()

    if c4.button("Reset", use_container_width=True, disabled=sim.assembly is None):
        sim.reset()

    st.caption(
        "Step = run one instruction · Run = run until the program halts · "
        "Stop = pause · Reset = start over from the beginning."
    )

    if sim.status == Status.RUNNING:
        progress = min(sim.cycles_used() / sim.max_cycles, 1.0)
        st.progress(progress, text=f"Running: {sim.cycles_used()} instructions executed")
        try:
            sim.run_batch(count=BATCH_SIZE)
        except Exception as err:   # last-resort guard; should never trigger
            sim.status = Status.ERROR
            sim.message = f"Unexpected error during run: {err}"
            st.rerun()
        time.sleep(RUN_DELAY)
        st.rerun()