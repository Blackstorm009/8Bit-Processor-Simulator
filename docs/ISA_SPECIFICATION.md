# ISA Specification: P01 Simple 8-bit Accumulator Processor

Group 02 | Muhammad Moez Ali (Leader), Haseeb Ahmed

## 1. Overview

An accumulator-based 8-bit processor with a 256-byte shared memory (von Neumann style). Every instruction is two bytes: an opcode followed by an operand.

## 2. Registers

| Register | Width | Purpose |
|---|---|---|
| ACC | 8 | Accumulator. Working value and destination of arithmetic results. |
| X | 8 | Index register. Used by indexed addressing (LDAX, ADDX). |
| PC | 8 | Program counter. Address of the next instruction. Wraps 255 → 0. |
| IR | 8 | Instruction register. Holds the opcode of the current instruction. |
| OPR | 8 | Operand register. Holds the operand byte of the current instruction. |
| Z, N, C | 1 each | Flags: Zero, Negative, Carry/Borrow. |
| HALT | 1 | Set by HLT or an illegal opcode. Stops execution. |

## 3. Memory Map

- Size: 256 bytes, addresses 0x00–0xFF.
- Convention (not enforced by hardware):
  - 0x00–0x7F: program code
  - 0x80–0xFF: data (variables and arrays)

## 4. Instruction Format
+----------+----------+
| OPCODE | OPERAND |
| 8 bits | 8 bits |
+----------+----------+


- Instructions without an operand still use two bytes; the operand byte is 00.
- Immediate versus direct addressing is determined by the opcode, not by a flag bit.

## 5. Flags

| Flag | Set when | Used by |
|---|---|---|
| Z | Result is 0 | JZ, JNZ |
| N | Bit 7 of result is 1 (signed negative) | JN, JNN |
| C | ADD: carry out of bit 7. SUB/CMP: borrow (ACC < operand, unsigned). | JC, JNC |

Flags updated by each instruction type:

| Type | Z | N | C |
|---|---|---|---|
| LDA, LDAX, LDX, INX, TXA | yes | yes | no |
| ADD, ADDX, SUB, CMP | yes | yes | yes |
| STA, jumps, NOP, HLT | no | no | no |

Unsigned comparisons use C (JC/JNC). Sign tests use N (JN/JNN).

## 6. Opcode Table

| Hex | Mnemonic | Addressing | Operation | Flags |
|---|---|---|---|---|
| 00 | NOP | — | No operation | — |
| 01 | HLT | — | Stop the processor | — |
| 10 | LDA #n | Immediate | ACC ← n | Z, N |
| 11 | LDA a | Direct | ACC ← M[a] | Z, N |
| 12 | LDAX a | Indexed | ACC ← M[(a + X) mod 256] | Z, N |
| 13 | STA a | Direct | M[a] ← ACC | — |
| 20 | ADD #n | Immediate | ACC ← ACC + n | Z, N, C |
| 21 | ADD a | Direct | ACC ← ACC + M[a] | Z, N, C |
| 22 | ADDX a | Indexed | ACC ← ACC + M[(a + X) mod 256] | Z, N, C |
| 30 | SUB #n | Immediate | ACC ← ACC − n | Z, N, C |
| 31 | SUB a | Direct | ACC ← ACC − M[a] | Z, N, C |
| 40 | CMP #n | Immediate | Flags from ACC − n; ACC unchanged | Z, N, C |
| 41 | CMP a | Direct | Flags from ACC − M[a]; ACC unchanged | Z, N, C |
| 50 | LDX #n | Immediate | X ← n | Z, N |
| 51 | INX | — | X ← X + 1 | Z, N |
| 52 | TXA | — | ACC ← X | Z, N |
| 60 | JMP a | Direct | PC ← a | — |
| 61 | JZ a | Direct | If Z = 1, PC ← a | — |
| 62 | JNZ a | Direct | If Z = 0, PC ← a | — |
| 63 | JN a | Direct | If N = 1, PC ← a | — |
| 64 | JNN a | Direct | If N = 0, PC ← a | — |
| 65 | JC a | Direct | If C = 1, PC ← a | — |
| 66 | JNC a | Direct | If C = 0, PC ← a | — |

Any opcode not listed above halts the processor with status "Illegal opcode at address X".

## 7. Control Sequence (per instruction = 1 cycle)

| Micro-step | Action |
|---|---|
| F1 | IR ← M[PC]; PC ← PC + 1 |
| F2 | OPR ← M[PC]; PC ← PC + 1 |
| D | Decode IR using the opcode table |
| E | Execute the operation, update ACC/X/memory/flags/PC |

Cycle count = number of instructions executed.

## 8. Assembler Syntax

| Element | Example | Meaning |
|---|---|---|
| Instruction | `LDA #5` | Mnemonic plus optional operand |
| Immediate | `#5`, `#0x0A` | Decimal or hex, prefixed with `#` |
| Address | `80`, `0x80`, `result` | Decimal, hex, or label |
| Label | `loop:` | Names the address of the next byte |
| Comment | `; text` | Ignored |
| `ORG a` | `ORG 0x80` | Sets the placement address |
| `DB v, ...` | `DB 5, 3, 0` | Places data bytes |

Immediate values accept −128 to 255. Negative values use two's complement (−3 → FD).

## 9. Sample Program Coverage

| Program | Instructions used |
|---|---|
| Addition | LDA, ADD, STA, HLT |
| Multiplication (loop) | LDA, JZ, ADD, STA, SUB #, JMP, HLT |
| Maximum of array | LDX #, LDAX, STA, CMP, JC, INX, TXA, HLT |
| Sum of array | LDA #, STA, LDX #, LDA, ADDX, INX, TXA, CMP #, JC, HLT |
| Count positive/negative | LDX #, LDAX, JN, JZ, LDA, ADD #, STA, JMP, INX, TXA, CMP #, JC, HLT |

## 10. Error Handling

| Situation | Behavior |
|---|---|
| Illegal opcode at runtime | Halt with "Illegal opcode" status |
| PC passes 0xFF | Wraps to 0x00 |
| Indexed address above 0xFF | Wraps (mod 256); simulator shows a warning |
| Assembler: unknown mnemonic | Error with line number |
| Assembler: operand out of range | Error with line number |
| Assembler: undefined label | Error with line number |
| Assembler: program overlaps data | Error with line number |
