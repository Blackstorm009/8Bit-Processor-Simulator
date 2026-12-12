"""
cpu.py - the 8-bit accumulator processor.

Contains the registers, the ALU, the flags and the control unit.
It works only with bytes in memory. It does not know about assembly
text or Streamlit.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping

from .instruction_set import (
    ADDRESS_MASK,
    BYTE_MASK,
    DIR,
    IDX,
    IMM,
    MEMORY_SIZE,
    Instruction,
    by_opcode,
)
from .memory import Memory

CONDITIONAL_JUMPS = frozenset({"JZ", "JNZ", "JN", "JNN", "JC", "JNC"})


@dataclass
class StepRecord:
    """Everything the GUI needs to describe one executed instruction."""
    cycle: int                 # 1-based cycle number; 0 for an illegal opcode
    address: int               # address of the opcode byte
    ir: int                    # opcode byte that was executed
    opr: int                   # operand byte
    syntax: str                # e.g. "LDA a"
    description: str           # what happened, e.g. "ACC <- M[80] = 05"
    acc_before: int
    acc_after: int
    pc_after: int
    z: bool
    n: bool
    c: bool
    memory_writes: list[tuple[int, int, int]] = field(default_factory=list)  # (address, old, new)
    halted: bool = False
    halt_reason: str | None = None


class CPU:
    """Accumulator-based 8-bit processor with a 256-byte memory."""

    def __init__(self, memory: Memory | None = None) -> None:
        self.memory = memory if memory is not None else Memory()
        self._image: dict[int, int] = {}   # the program as originally loaded
        self.reset()

    # ------------------------------------------------------------------
    # Program loading and reset
    # ------------------------------------------------------------------
    def load_image(self, image: Mapping[int, int]) -> None:
        """Load a program/data image {address: byte} and reset the processor."""
        self._image = dict(image)
        self.reset()

    def reset(self) -> None:
        """Restore registers and flags to 0, and memory to the loaded image."""
        self.acc = 0
        self.x = 0
        self.pc = 0
        self.ir = 0
        self.opr = 0
        self.z = False
        self.n = False
        self.c = False
        self.halted = False
        self.halt_reason: str | None = None
        self.cycles = 0
        self.memory.clear()
        self.memory.load(self._image)

    def state(self) -> dict:
        """Current registers and status, for display in the GUI."""
        return {
            "ACC": self.acc, "X": self.x, "PC": self.pc, "IR": self.ir, "OPR": self.opr,
            "Z": self.z, "N": self.n, "C": self.c,
            "cycles": self.cycles, "halted": self.halted, "halt_reason": self.halt_reason,
        }

    # ------------------------------------------------------------------
    # Control unit: fetch, decode, execute
    # ------------------------------------------------------------------
    def fetch(self) -> tuple[int, int]:
        """Micro-steps F1 and F2: read the opcode and operand, advancing PC twice."""
        self.ir = self.memory.read(self.pc)
        self.pc = (self.pc + 1) & ADDRESS_MASK
        self.opr = self.memory.read(self.pc)
        self.pc = (self.pc + 1) & ADDRESS_MASK
        return self.ir, self.opr

    def step(self) -> StepRecord | None:
        """Execute exactly one instruction. Returns None if the processor is halted."""
        if self.halted:
            return None

        address = self.pc
        acc_before = self.acc
        before = self.memory.snapshot()

        # F: fetch the opcode and operand
        self.fetch()

        # D: decode
        spec = by_opcode(self.ir)
        if spec is None:
            # Illegal opcode: halt without counting it as a completed cycle.
            self._halt(f"Illegal opcode {self.ir:02X} at address {address:02X}")
            return self._record(0, address, acc_before, before,
                                syntax="???", description="Illegal opcode: processor halted")

        # E: execute
        description = self._execute(spec)
        self.cycles += 1
        return self._record(self.cycles, address, acc_before, before,
                            syntax=spec.syntax, description=description)

    def run(self, max_steps: int = 10_000) -> list[StepRecord]:
        """Execute until HALT, an illegal opcode, or max_steps instructions.

        The step limit protects against infinite loops. Check cpu.halted
        afterwards to see whether the program actually finished.
        """
        records: list[StepRecord] = []
        while not self.halted and len(records) < max_steps:
            record = self.step()
            if record is None:
                break
            records.append(record)
        return records

    # ------------------------------------------------------------------
    # ALU
    # ------------------------------------------------------------------
    @staticmethod
    def alu_add(a: int, b: int) -> tuple[int, bool]:
        """8-bit addition. Returns (result, carry out of bit 7)."""
        total = a + b
        return total & BYTE_MASK, total > BYTE_MASK

    @staticmethod
    def alu_sub(a: int, b: int) -> tuple[int, bool]:
        """8-bit subtraction. Returns (result, borrow: True when a < b)."""
        return (a - b) & BYTE_MASK, a < b

    # ------------------------------------------------------------------
    # Helpers used by _execute
    # ------------------------------------------------------------------
    def _set_nz(self, value: int) -> None:
        self.z = value == 0
        self.n = bool(value & 0x80)

    def _effective_address(self, spec: Instruction) -> int:
        if spec.mode == IDX:
            return (self.opr + self.x) & ADDRESS_MASK
        return self.opr  # direct addressing

    def _operand(self, spec: Instruction) -> tuple[int, str]:
        """Return (operand value, text describing where it came from)."""
        if spec.mode == IMM:
            return self.opr, f"#{self.opr:02X}"
        address = self._effective_address(spec)
        return self.memory.read(address), f"M[{address:02X}]"

    def _halt(self, reason: str) -> None:
        self.halted = True
        self.halt_reason = reason

    def _jump_condition(self, mnemonic: str) -> bool:
        return {
            "JZ": self.z, "JNZ": not self.z,
            "JN": self.n, "JNN": not self.n,
            "JC": self.c, "JNC": not self.c,
        }[mnemonic]

    def _execute(self, spec: Instruction) -> str:
        """Carry out one decoded instruction and return a short description."""
        m = spec.mnemonic

        if m == "NOP":
            return "No operation"

        if m == "HLT":
            self._halt("HLT executed")
            return "Processor halted"

        if m in ("LDA", "LDAX"):
            value, src = self._operand(spec)
            self.acc = value
            self._set_nz(value)
            return f"ACC <- {src} = {value:02X}"

        if m == "STA":
            address = self.opr
            self.memory.write(address, self.acc)
            return f"M[{address:02X}] <- ACC = {self.acc:02X}"

        if m in ("ADD", "ADDX"):
            value, src = self._operand(spec)
            old = self.acc
            result, carry = self.alu_add(self.acc, value)
            self.acc = result
            self._set_nz(result)
            self.c = carry
            suffix = " (carry)" if carry else ""
            return f"ACC <- {old:02X} + {src} = {result:02X}{suffix}"

        if m == "SUB":
            value, src = self._operand(spec)
            old = self.acc
            result, borrow = self.alu_sub(self.acc, value)
            self.acc = result
            self._set_nz(result)
            self.c = borrow
            suffix = " (borrow)" if borrow else ""
            return f"ACC <- {old:02X} - {src} = {result:02X}{suffix}"

        if m == "CMP":
            value, src = self._operand(spec)
            result, borrow = self.alu_sub(self.acc, value)
            self._set_nz(result)
            self.c = borrow
            return f"Compare ACC ({self.acc:02X}) with {src}: flags set, ACC unchanged"

        if m == "LDX":
            self.x = self.opr
            self._set_nz(self.x)
            return f"X <- #{self.opr:02X}"

        if m == "INX":
            self.x = (self.x + 1) & BYTE_MASK
            self._set_nz(self.x)
            return f"X <- X + 1 = {self.x:02X}"

        if m == "TXA":
            self.acc = self.x
            self._set_nz(self.acc)
            return f"ACC <- X = {self.acc:02X}"

        if m == "JMP":
            self.pc = self.opr
            return f"PC <- {self.opr:02X}"

        if m in CONDITIONAL_JUMPS:
            if self._jump_condition(m):
                self.pc = self.opr
                return f"{m} taken: PC <- {self.opr:02X}"
            return f"{m} not taken"

        raise AssertionError(f"Instruction {m} is in the table but has no implementation")

    def _record(self, cycle: int, address: int, acc_before: int,
                before: list[int], syntax: str, description: str) -> StepRecord:
        after = self.memory.snapshot()
        writes = [(a, before[a], after[a]) for a in range(MEMORY_SIZE) if before[a] != after[a]]
        return StepRecord(
            cycle=cycle,
            address=address,
            ir=self.ir,
            opr=self.opr,
            syntax=syntax,
            description=description,
            acc_before=acc_before,
            acc_after=self.acc,
            pc_after=self.pc,
            z=self.z,
            n=self.n,
            c=self.c,
            memory_writes=writes,
            halted=self.halted,
            halt_reason=self.halt_reason,
        )