# P01 — Simple 8-bit Processor with Assembler and Machine-Code Programs

**Computer Architecture & Organization (COA) Lab Project — Group 02**
National University of Sciences & Technology (NUST) — Balochistan Campus (NBC)

**Members**

- Muhammad Moez Ali (Group Leader)
- Haseeb Ahmed

A complete, working simulator for a simple accumulator-based 8-bit processor. Write assembly, assemble it to machine code, then step through every fetch–decode–execute cycle in an interactive Streamlit interface — with the final answer shown in plain language.

## Quick start

```powershell
cd C:\claudecode\Project\coa-lab-group02
pip install -r requirements.txt
streamlit run app.py
# open http://localhost:8501
```

On Windows this project uses Python 3.10+. If `pip`/`streamlit` are not on PATH, use the full path to your Python. Alternatively:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
```

## Run the tests

```powershell
python -m pytest tests/ -q
```

117 unit tests cover the assembler, CPU, simulator and all five sample programs.

## What it does

| Tab | Purpose |
|---|---|
| **1 · Edit & Assemble** | Write or load an assembly program, assemble it to machine code, and see the assembled listing with the PC marker. |
| **2 · Run & Results** | Step or Run the program. Watch registers (ACC, X, PC, IR), flags (Z N C) and cycles live, then read the final values in plain language. |
| **3 · Memory & History** | Inspect all 256 memory cells (hex/decimal/binary, changed cells highlighted) and the full step-by-step fetch–decode–execute log. |
| **4 · Reference & Help** | The instruction table, how the processor works, and the sample programs. |

## The processor

- Accumulator-based, 8-bit registers: **ACC, X, PC, IR, OPR**, flags **Z, N, C**
- **256-byte shared memory** (von Neumann) — code and data in one space (0x00–0x7F code, 0x80–0xFF data by convention)
- Every instruction is **2 bytes** (opcode + operand). One instruction = one cycle (fetch → decode → execute).
- **24 opcodes**: NOP, HLT, LDA/STA/ADD/SUB/CMP (immediate, direct, indexed), LDX/INX/TXA, JMP/JZ/JNZ/JN/JNN/JC/JNC. Full table in [docs/ISA_SPECIFICATION.md](docs/ISA_SPECIFICATION.md).

## Project structure

```
coa-lab-group02/
├── app.py                  # Streamlit entry point (4 tabs)
├── requirements.txt
├── LICENSE
├── .streamlit/config.toml  # dark theme
├── programs/               # 5 sample .asm programs
├── src/
│   ├── processor/          # instruction_set, memory, cpu, assembler, simulator
│   └── components/         # sidebar, code_editor, machine_code, controls,
│                           # dashboard, results, memory_view, history_view
├── tests/                  # 117 unit tests
├── docs/                   # ISA_SPECIFICATION.md, ARCHITECTURE.md
├── results/                # screenshots
├── scripts/                # setup.ps1, capture_screenshots.ps1, run_demo.sh
└── data/
```

## Writing programs

```
        ORG 0x00
        LDA a          ; ACC <- M[a]
        ADD b          ; ACC <- ACC + M[b]
        STA result     ; M[result] <- ACC
        HLT
        ORG 0x80
a:      DB 5
b:      DB 3
result: DB 0
```

Labels, comments (`;`), `ORG`, `DB`, immediates (`#5`), hex (`0x80`) and negative values (`#-3` → `FD`) are supported. Assembler errors are reported with the line number.

## Sample programs and expected results

| Program | What it does | Result |
|---|---|---|
| Addition | 5 + 3 | 8 at `result` (0x82), 4 cycles |
| Multiplication by loop | 4 × 6 by repeated addition | 24 at `result` (0x82), 39 cycles |
| Maximum of array | largest of 12, 45, 7, 99, 23 | 99 at `maxv` (0x95), 35 cycles |
| Sum of array | 10+20+30+40+50 | 150 at `total` (0xA5), 39 cycles |
| Count positive / negative | sign count over 6 values | 3 positive at `pos` (0xB6), 2 negative at `neg` (0xB7), 60 cycles |

## Documentation

- [ISA Specification](docs/ISA_SPECIFICATION.md) — registers, flags, opcode table, assembler syntax
- [Architecture](docs/ARCHITECTURE.md) — system design and fetch–decode–execute cycle

## Status

- Phases 1–8 complete (architecture, processor, assembler, simulator, GUI, samples, tests)
- Phase 9 — GitHub-ready documentation and release packaging (this release, v1.0.0)

## License

MIT — see [LICENSE](LICENSE).
