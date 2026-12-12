"""
instruction_set.py - the single source of truth for the P01 instruction set.

The assembler and the CPU both import this table, so they can never
disagree about how an instruction is encoded.
"""
from __future__ import annotations

from dataclasses import dataclass

MEMORY_SIZE = 256        # bytes of memory (addresses 0x00-0xFF)
ADDRESS_MASK = 0xFF      # addresses wrap modulo 256
BYTE_MASK = 0xFF         # registers and memory cells are 8 bits

# Addressing modes
IMM = "IMM"    # operand is the value itself:          LDA #5
DIR = "DIR"    # operand is the address of the value:  LDA 80
IDX = "IDX"    # effective address = operand + X:      LDAX 90
NONE = "NONE"  # no operand used (operand byte is 00): INX


@dataclass(frozen=True)
class Instruction:
    opcode: int       # first byte of the machine code
    mnemonic: str     # base name, e.g. "LDA"
    mode: str         # IMM, DIR, IDX or NONE
    syntax: str       # how it is written in assembly, e.g. "LDA #n"
    description: str  # short description for the GUI
    flags: str        # flags it may update: subset of "ZNC"


INSTRUCTIONS: tuple[Instruction, ...] = (
    Instruction(0x00, "NOP",  NONE, "NOP",     "No operation",                              ""),
    Instruction(0x01, "HLT",  NONE, "HLT",     "Stop the processor",                        ""),

    Instruction(0x10, "LDA",  IMM,  "LDA #n",  "ACC <- n",                                  "ZN"),
    Instruction(0x11, "LDA",  DIR,  "LDA a",   "ACC <- M[a]",                               "ZN"),
    Instruction(0x12, "LDAX", IDX,  "LDAX a",  "ACC <- M[a + X]",                           "ZN"),
    Instruction(0x13, "STA",  DIR,  "STA a",   "M[a] <- ACC",                               ""),

    Instruction(0x20, "ADD",  IMM,  "ADD #n",  "ACC <- ACC + n",                            "ZNC"),
    Instruction(0x21, "ADD",  DIR,  "ADD a",   "ACC <- ACC + M[a]",                         "ZNC"),
    Instruction(0x22, "ADDX", IDX,  "ADDX a",  "ACC <- ACC + M[a + X]",                     "ZNC"),

    Instruction(0x30, "SUB",  IMM,  "SUB #n",  "ACC <- ACC - n",                            "ZNC"),
    Instruction(0x31, "SUB",  DIR,  "SUB a",   "ACC <- ACC - M[a]",                         "ZNC"),

    Instruction(0x40, "CMP",  IMM,  "CMP #n",  "Set flags from ACC - n (ACC unchanged)",    "ZNC"),
    Instruction(0x41, "CMP",  DIR,  "CMP a",   "Set flags from ACC - M[a] (ACC unchanged)", "ZNC"),

    Instruction(0x50, "LDX",  IMM,  "LDX #n",  "X <- n",                                    "ZN"),
    Instruction(0x51, "INX",  NONE, "INX",     "X <- X + 1",                                "ZN"),
    Instruction(0x52, "TXA",  NONE, "TXA",     "ACC <- X",                                  "ZN"),

    Instruction(0x60, "JMP",  DIR,  "JMP a",   "PC <- a",                                   ""),
    Instruction(0x61, "JZ",   DIR,  "JZ a",    "If Z = 1, PC <- a",                         ""),
    Instruction(0x62, "JNZ",  DIR,  "JNZ a",   "If Z = 0, PC <- a",                         ""),
    Instruction(0x63, "JN",   DIR,  "JN a",    "If N = 1, PC <- a",                         ""),
    Instruction(0x64, "JNN",  DIR,  "JNN a",   "If N = 0, PC <- a",                         ""),
    Instruction(0x65, "JC",   DIR,  "JC a",    "If C = 1, PC <- a",                         ""),
    Instruction(0x66, "JNC",  DIR,  "JNC a",   "If C = 0, PC <- a",                         ""),
)

BY_OPCODE: dict[int, Instruction] = {ins.opcode: ins for ins in INSTRUCTIONS}
BY_NAME: dict[tuple[str, str], Instruction] = {(ins.mnemonic, ins.mode): ins for ins in INSTRUCTIONS}

# Guard against accidental duplicate entries when the table is edited.
if len(BY_OPCODE) != len(INSTRUCTIONS):
    raise RuntimeError("Duplicate opcode in INSTRUCTIONS table")
if len(BY_NAME) != len(INSTRUCTIONS):
    raise RuntimeError("Duplicate mnemonic/mode pair in INSTRUCTIONS table")


def by_opcode(opcode: int) -> Instruction | None:
    """Return the instruction for an opcode byte, or None if it is not defined."""
    return BY_OPCODE.get(opcode)


def lookup(mnemonic: str, mode: str) -> Instruction | None:
    """Return the instruction for a mnemonic and addressing mode, e.g. ("LDA", IMM)."""
    return BY_NAME.get((mnemonic.upper(), mode))