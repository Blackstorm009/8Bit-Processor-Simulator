"""
simulator.py - the control layer between the GUI and the processor.

It owns one CPU, one loaded program, and the execution history.
The Streamlit app calls these methods on button presses; nothing here
imports Streamlit, so the whole class can be tested directly.

Run is designed to be called in batches (run_batch) so the GUI can stay
responsive and Stop can take effect between batches.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from .assembler import AssemblerError, AssemblyResult, assemble
from .cpu import CPU, StepRecord

DEFAULT_MAX_CYCLES = 10_000   # safety limit against infinite loops


class Status(str, Enum):
    EMPTY = "Empty"
    READY = "Ready"
    RUNNING = "Running"
    PAUSED = "Paused"
    HALTED = "Halted"
    ERROR = "Error"


@dataclass
class Simulator:
    cpu: CPU = field(default_factory=CPU)
    status: Status = Status.EMPTY
    message: str = ""                       # latest status or error text for the GUI
    source: str = ""                        # the assembly text currently loaded
    assembly: AssemblyResult | None = None
    history: list[StepRecord] = field(default_factory=list)
    max_cycles: int = DEFAULT_MAX_CYCLES
    _stop_requested: bool = False

    # ------------------------------------------------------------------
    # Loading
    # ------------------------------------------------------------------
    def load(self, source: str) -> bool:
        """Assemble the source and prepare the processor. Returns True on success.

        On failure the previous program is kept running state-wise cleared,
        the status becomes ERROR, and the message holds the line-numbered error.
        """
        try:
            result = assemble(source)
        except AssemblerError as err:
            self.assembly = None
            self.source = source
            self.cpu = CPU()          # discard the old program's registers and cycle count
            self._clear_run()
            self.status = Status.ERROR
            self.message = str(err)
            return False

        self.source = source
        self.assembly = result
        self.cpu.load_image(result.image)
        self._clear_run()
        self.status = Status.READY
        self.message = (f"Assembled {result.code_bytes} code bytes and "
                        f"{result.data_bytes} data bytes")
        return True

    def clear(self) -> None:
        """Forget the program and return to the empty state."""
        self.cpu = CPU()
        self.source = ""
        self.assembly = None
        self._clear_run()
        self.status = Status.EMPTY
        self.message = "Editor cleared"

    # ------------------------------------------------------------------
    # Execution controls
    # ------------------------------------------------------------------
    def step(self) -> StepRecord | None:
        """Execute exactly one instruction. Returns its record, or None if nothing ran."""
        if self.status in (Status.EMPTY, Status.ERROR):
            self.message = "Assemble a program before stepping"
            return None
        if self.cpu.halted:
            self._mark_halted()
            return None
        if self.cycles_used() >= self.max_cycles:
            self._limit_reached()
            return None

        record = self.cpu.step()
        if record is None:
            self._mark_halted()
            return None

        self.history.append(record)
        self._stop_requested = False
        if record.halted:
            self._mark_halted()
        else:
            self.status = Status.PAUSED
            self.message = f"Executed {record.syntax} at {record.address:02X}"
        return record

    def run_batch(self, count: int = 50) -> list[StepRecord]:
        """Execute up to `count` instructions, stopping early on HALT, Stop, or the cycle limit.

        The GUI calls this repeatedly while status is RUNNING. Each call returns
        quickly, so the page stays responsive and Stop works between batches.
        """
        if self.status in (Status.EMPTY, Status.ERROR):
            self.message = "Assemble a program before running"
            return []
        if self.cpu.halted:
            self._mark_halted()
            return []

        if self._stop_requested:
            self._stop_requested = False
            self.status = Status.PAUSED
            self.message = "Run stopped by user"
            return []

        self.status = Status.RUNNING
        produced: list[StepRecord] = []
        for _ in range(count):
            if self.cycles_used() >= self.max_cycles:
                self._limit_reached()
                break
            record = self.cpu.step()
            if record is None:
                break
            self.history.append(record)
            produced.append(record)
            if record.halted:
                break
            if self._stop_requested:
                break

        if self.cpu.halted:
            self._mark_halted()
        elif self._stop_requested:
            self._stop_requested = False
            self.status = Status.PAUSED
            self.message = "Run stopped by user"
        elif self.status == Status.RUNNING:
            # Batch finished normally; the GUI should call run_batch again.
            self.message = f"Running... {self.cycles_used()} instructions executed"
        return produced

    def run_to_end(self) -> list[StepRecord]:
        """Run until HALT or the cycle limit in one call. Used by tests and scripts."""
        produced: list[StepRecord] = []
        while self.status in (Status.READY, Status.PAUSED, Status.RUNNING) and not self.cpu.halted:
            batch = self.run_batch(count=500)
            produced.extend(batch)
            if not batch:
                break
        return produced

    def stop(self) -> None:
        """Request that a running program pause at the next batch boundary."""
        if self.status == Status.RUNNING:
            self._stop_requested = True
            self.message = "Stop requested"
        elif self.status in (Status.READY, Status.PAUSED):
            self.message = "Nothing is running"

    def reset(self) -> None:
        """Restore the processor to the loaded program's starting state."""
        if self.assembly is None:
            self.message = "Nothing to reset: assemble a program first"
            return
        self.cpu.reset()
        self._clear_run()
        self.status = Status.READY
        self.message = "Processor reset to the start of the program"

    # ------------------------------------------------------------------
    # Queries used by the GUI
    # ------------------------------------------------------------------
    def cycles_used(self) -> int:
        return self.cpu.cycles

    def state(self) -> dict:
        """Processor registers plus simulator status, for the dashboard."""
        data = self.cpu.state()
        data["status"] = self.status.value
        data["message"] = self.message
        return data

    def last_record(self) -> StepRecord | None:
        return self.history[-1] if self.history else None

    def is_finished(self) -> bool:
        return self.status in (Status.HALTED, Status.ERROR, Status.EMPTY)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _clear_run(self) -> None:
        self.history = []
        self._stop_requested = False

    def _mark_halted(self) -> None:
        self.status = Status.HALTED
        self._stop_requested = False
        self.message = self.cpu.halt_reason or "Program halted"

    def _limit_reached(self) -> None:
        self.status = Status.PAUSED
        self._stop_requested = False
        self.message = (f"Stopped: reached the limit of {self.max_cycles} instructions "
                        f"(possible infinite loop)")