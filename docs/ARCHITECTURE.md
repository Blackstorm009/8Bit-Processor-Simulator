# Architecture Document — P01 Simple 8-bit Processor

## 1. System Overview

This document describes the architecture of the P01 processor simulator, a teaching tool for Computer Architecture & Organization. The system is split into two distinct layers:

| Layer | Responsibility | Files |
|---|---|---|
| **Processor core** (no Streamlit) | Instruction set, memory, CPU, assembler, simulator | `src/processor/` |
| **GUI** (Streamlit only) | Tabs, editor, controls, dashboards, viewers | `src/components/`, `app.py` |

The processor core can be imported and used in plain Python scripts or tests without any Streamlit dependency.

---

## 2. Processor Core Architecture

### 2.1 Instruction Set (`instruction_set.py`)

The single source of truth for the ISA. Defines 24 opcodes as frozen `Instruction` dataclasses with:

- `opcode` (byte)
- `mnemonic` (string)
- `mode`: `IMM`, `DIR`, `IDX`, or `NONE`
- `syntax` (assembly form, e.g., `LDA #n`)
- `description` (short, for GUI)
- `flags` affected: subset of `"ZNC"`

Two lookup tables are built at import time:
- `BY_OPCODE` — runtime decode in CPU
- `BY_NAME` — assembler encoding

### 2.2 Memory (`memory.py`)

256-byte bytearray, addresses 0x00–0xFF. Methods: `read`, `write`, `load` (atomic multi-write), `clear`, `snapshot`. Bounds and value-range checked.

### 2.3 CPU (`cpu.py`)

Accumulator-based processor with registers: `ACC`, `X`, `PC`, `IR`, `OPR`, flags `Z`, `N`, `C`, `halted`, `halt_reason`, `cycles`.

**Fetch (F1/F2):**
```
IR  <- M[PC]; PC <- PC + 1
OPR <- M[PC]; PC <- PC + 1
```
PC wraps modulo 256.

**Decode:** Look up `IR` in `BY_OPCODE`. Unknown opcode → halt with "Illegal opcode".

**Execute:** Switch on `mnemonic` + `mode`. ALU operations (`alu_add`, `alu_sub`) return `(result, carry/borrow)`. Flags set via `_set_nz(value)`.

**Step record:** Captures cycle number, address, IR/OPR, syntax, description, ACC before/after, PC after, flags, memory writes, halted flag.

### 2.4 Assembler (`assembler.py`)

Two-pass design:

**Pass 1:** Assign addresses, collect labels, check overlap/bounds. `ORG` changes the placement address. `DB` emits N data bytes. Each instruction claims 2 bytes.

**Pass 2:** Encode with known label addresses. Operand modes:
- `#value` → immediate (`IMM`)
- `label` or number → direct address (`DIR`)
- `LDAX`/`ADDX` → indexed (`IDX`, operand + X)
- No operand → `NONE` (operand byte = 00)

Errors raise `AssemblerError(line_no, message, line_text)` with 1-based line number.

Output: `AssemblyResult(image, labels, listing, code_bytes, data_bytes)`.

### 2.5 Simulator (`simulator.py`)

Control layer between GUI and CPU. Owns a `CPU`, the loaded `AssemblyResult`, source text, and execution `history` (list of `StepRecord`).

**Status enum:** `EMPTY`, `READY`, `RUNNING`, `PAUSED`, `HALTED`, `ERROR`.

**Batch run (`run_batch`):** Runs up to `count` steps (default 50) per call, stops on HALT, Stop request, or `max_cycles` (default 10,000). GUI calls this repeatedly while `RUNNING`, so the page stays responsive and Stop works between batches.

**State queries:** `cycles_used()`, `state()`, `last_record()`, `is_finished()`.

---

## 3. Fetch–Decode–Execute Cycle (one instruction = one cycle)

```
┌──────────────────────────────────────────────────────────────┐
│                      FETCH (F1 + F2)                          │
│  IR  <- M[PC]    ;  PC <- (PC + 1) mod 256                     │
│  OPR <- M[PC]    ;  PC <- (PC + 1) mod 256                     │
├──────────────────────────────────────────────────────────────┤
│                       DECODE (D)                              │
│  spec <- BY_OPCODE[IR]  (None -> halt: "Illegal opcode")       │
├──────────────────────────────────────────────────────────────┤
│                      EXECUTE (E)                              │
│  switch spec.mnemonic + spec.mode:                            │
│    LDA/IMM:  ACC <- OPR                 ; set Z,N              │
│    LDA/DIR:  ACC <- M[OPR]              ; set Z,N              │
│    LDAX/IDX: ACC <- M[(OPR + X) mod 256]; set Z,N              │
│    STA/DIR:  M[OPR] <- ACC                                        │
│    ADD/IMM:  ACC <- ACC + OPR           ; set Z,N,C            │
│    ADD/DIR:  ACC <- ACC + M[OPR]        ; set Z,N,C            │
│    ADDX/IDX: ACC <- ACC + M[(OPR+X)]    ; set Z,N,C            │
│    SUB/IMM:  ACC <- ACC - OPR           ; set Z,N,C            │
│    SUB/DIR:  ACC <- ACC - M[OPR]        ; set Z,N,C            │
│    CMP/IMM:  flags from ACC - OPR      ; set Z,N,C            │
│    CMP/DIR:  flags from ACC - M[OPR]   ; set Z,N,C            │
│    LDX/IMM:  X <- OPR                 ; set Z,N                │
│    INX:      X <- X + 1               ; set Z,N                │
│    TXA:      ACC <- X                 ; set Z,N                │
│    JMP:      PC <- OPR                                            │
│    JZ/JNZ:   if Z=1/0 -> PC <- OPR                                  │
│    JN/JNN:   if N=1/0 -> PC <- OPR                                  │
│    JC/JNC:   if C=1/0 -> PC <- OPR                                  │
│    HLT:      halt <- "HLT executed"                               │
│    NOP:      no-op                                                │
└──────────────────────────────────────────────────────────────┘
```

---

## 4. Memory Layout Convention (not enforced by hardware)

```
0x00 ────────┐
             ├── Code region (0x00–0x7F) — instructions live here
0x7F ────────┘
0x80 ────────┐
             ├── Data region (0x80–0xFF) — variables, arrays, results
0xFF ────────┘
```

Assembler `ORG 0x80` switches placement to data region. Labels in data region are treated as program outputs by the Results panel.

---

## 5. GUI Architecture

### 5.1 Four Tabs (`app.py`)

| Tab | Components | Purpose |
|---|---|---|
| 1 · Edit & Assemble | `code_editor`, `machine_code` | Source editor, sample picker, Assemble/Clear, assembled listing with PC marker |
| 2 · Run & Results | `controls`, `dashboard`, `results` | Step/Run/Stop/Reset, register/flag metric cards, plain-language results panel |
| 3 · Memory & History | `memory_view`, `history_view` | 256-cell table (hex/dec/bin, changed/PC highlights), step log + FDE detail |
| 4 · Reference & Help | `sidebar.instruction_reference_table` + markdown | Full opcode table, FDE explanation, sample programs list |

### 5.2 Component Responsibilities

| Component | Reads from | Writes to |
|---|---|---|
| `code_editor` | `session_state["source"]`, `session_state["sample_choice"]` | `sim.load()`, `sim.clear()`, `session_state["source"]` |
| `controls` | `sim.status`, `sim.cpu.halted` | `sim.step()`, `sim.run_batch()`, `sim.stop()`, `sim.reset()`, `sim.status` |
| `dashboard` | `sim.state()` | (read-only display) |
| `results` | `sim.status`, `sim.cpu.halt_reason`, `sim.assembly.labels`, `sim.cpu.memory`, `sim.cycles_used()` | (read-only display) |
| `memory_view` | `sim.cpu.memory.snapshot()`, `sim.last_record()`, `sim.cpu.pc` | (read-only display) |
| `history_view` | `sim.history`, `sim.last_record()` | (read-only display) |
| `machine_code` | `sim.assembly.listing`, `sim.cpu.pc` | (read-only display) |
| `sidebar` | (static) | (read-only display) |

### 5.3 Session State

The simulator instance lives in `st.session_state["sim"]` so it survives Streamlit reruns. The editor source text lives in `st.session_state["source"]`.

---

## 6. Testing Architecture

117 unit tests in `tests/` (4 files):

| File | Focus |
|---|---|
| `test_assembler.py` | Two-pass logic, label resolution, `ORG`/`DB`, error lines, overlap detection |
| `test_cpu.py` | ALU, flags, every instruction, fetch-decode-execute, illegal opcode |
| `test_simulator.py` | Load/clear/step/run_batch/reset/stop, status transitions, history, max_cycles |
| `test_programs.py` | All five sample programs assemble and run to correct final values |

Run: `python -m pytest tests/ -q`

---

## 7. Data Flow Summary

```
User types assembly
       │
       ▼
code_editor (Assemble) ──► assembler.assemble(source)
       │                         │
       ▼                         ▼
session_state["sim"].load() ──► AssemblyResult(image, labels, listing)
       │
       ▼
CPU.load_image(image)  ──► CPU.reset() (registers=0, memory=image)
       │
       ▼
controls (Run/Step) ──► sim.run_batch() / sim.step()
       │                         │
       ▼                         ▼
   sim.history.append(record)  CPU.step() → StepRecord
       │
       ▼
dashboard / results / memory_view / history_view / machine_code
       │
       ▼
User sees registers, flags, memory, step log, plain-language results
```

---

## 8. Version & Release

**Phase 9 release: v1.0.0** — All 117 tests pass. Processor core and GUI complete. Ready for GitHub.