"""
Phase 7 tests: sample programs, edge cases and error cases.

Run from the project root with:
    py -m unittest -v
"""
import unittest
from pathlib import Path

from src.processor.assembler import AssemblerError, assemble
from src.processor.cpu import CPU
from src.processor.simulator import Simulator, Status

PROGRAMS_DIR = Path(__file__).resolve().parents[1] / "programs"
SAMPLE_FILES = [
    "addition.asm",
    "multiplication.asm",
    "maximum.asm",
    "sum.asm",
    "count_signs.asm",
]


def assemble_file(name: str):
    source = (PROGRAMS_DIR / name).read_text(encoding="utf-8")
    return assemble(source)


def run_result(result, image_override=None) -> CPU:
    image = dict(result.image)
    if image_override:
        image.update(image_override)
    cpu = CPU()
    cpu.load_image(image)
    cpu.run(max_steps=10_000)
    return cpu


class SampleFileTests(unittest.TestCase):
    def test_all_sample_files_exist_and_are_not_empty(self):
        for name in SAMPLE_FILES:
            path = PROGRAMS_DIR / name
            self.assertTrue(path.exists(), f"missing {name}")
            self.assertTrue(path.read_text(encoding="utf-8").strip(), f"{name} is empty")

    def test_all_sample_files_assemble(self):
        for name in SAMPLE_FILES:
            with self.subTest(program=name):
                self.assertTrue(assemble_file(name).image)

    def test_all_sample_files_halt_through_simulator(self):
        for name in SAMPLE_FILES:
            with self.subTest(program=name):
                sim = Simulator()
                source = (PROGRAMS_DIR / name).read_text(encoding="utf-8")
                self.assertTrue(sim.load(source))
                sim.run_to_end()
                self.assertEqual(sim.status, Status.HALTED)


class SampleResultTests(unittest.TestCase):
    def test_addition(self):
        result = assemble_file("addition.asm")
        cpu = run_result(result)
        self.assertEqual(cpu.memory.read(result.labels["result"]), 8)
        self.assertEqual(cpu.cycles, 4)

    def test_multiplication(self):
        result = assemble_file("multiplication.asm")
        cpu = run_result(result)
        self.assertEqual(cpu.memory.read(result.labels["result"]), 24)
        self.assertEqual(cpu.cycles, 39)

    def test_maximum(self):
        result = assemble_file("maximum.asm")
        cpu = run_result(result)
        self.assertEqual(cpu.memory.read(result.labels["maxv"]), 99)
        self.assertEqual(cpu.cycles, 35)

    def test_sum(self):
        result = assemble_file("sum.asm")
        cpu = run_result(result)
        self.assertEqual(cpu.memory.read(result.labels["total"]), 150)
        self.assertEqual(cpu.cycles, 39)

    def test_count_signs(self):
        result = assemble_file("count_signs.asm")
        cpu = run_result(result)
        self.assertEqual(cpu.memory.read(result.labels["pos"]), 3)
        self.assertEqual(cpu.memory.read(result.labels["neg"]), 2)
        self.assertEqual(cpu.cycles, 60)


class EdgeCaseTests(unittest.TestCase):
    def test_multiplication_by_zero(self):
        result = assemble_file("multiplication.asm")
        cpu = run_result(result, {result.labels["count"]: 0})
        self.assertEqual(cpu.memory.read(result.labels["result"]), 0)
        self.assertEqual(cpu.cycles, 3)   # LDA, JZ taken, HLT

    def test_maximum_with_all_equal_values(self):
        source = """
        ORG 0x00
        LDX #0
        LDAX array
        STA maxv
        LDX #1
loop:   LDAX array
        CMP maxv
        JC  next
        STA maxv
next:   INX
        TXA
        CMP #5
        JC  loop
        HLT
        ORG 0x90
array:  DB 7, 7, 7, 7, 7
maxv:   DB 0
"""
        result = assemble(source)
        cpu = run_result(result)
        self.assertEqual(cpu.memory.read(result.labels["maxv"]), 7)

    def test_sum_wraps_when_total_exceeds_255(self):
        # 200 + 100 = 300, which wraps to 44 with carry set
        source = """
        ORG 0x00
        LDA a
        ADD b
        HLT
        ORG 0x80
a:      DB 200
b:      DB 100
"""
        result = assemble(source)
        cpu = run_result(result)
        self.assertEqual(cpu.acc, 44)
        self.assertTrue(cpu.c)

    def test_count_signs_treats_zero_as_neither(self):
        source = """
        ORG 0x00
        LDX #0
loop:   LDAX data
        JN  is_neg
        JZ  next
        LDA pos
        ADD #1
        STA pos
        JMP next
is_neg: LDA neg
        ADD #1
        STA neg
next:   INX
        TXA
        CMP #3
        JC  loop
        HLT
        ORG 0xB0
data:   DB 0, 0, 0
pos:    DB 0
neg:    DB 0
"""
        result = assemble(source)
        cpu = run_result(result)
        self.assertEqual(cpu.memory.read(result.labels["pos"]), 0)
        self.assertEqual(cpu.memory.read(result.labels["neg"]), 0)


class ErrorCaseTests(unittest.TestCase):
    def test_unknown_mnemonic_in_source(self):
        with self.assertRaises(AssemblerError) as ctx:
            assemble("LDA #1\nFOO 5")
        self.assertIn("Unknown mnemonic", ctx.exception.message)
        self.assertEqual(ctx.exception.line_no, 2)

    def test_jump_to_undefined_label(self):
        with self.assertRaises(AssemblerError) as ctx:
            assemble("JMP missing")
        self.assertIn("Undefined label", ctx.exception.message)

    def test_operand_out_of_range(self):
        with self.assertRaises(AssemblerError) as ctx:
            assemble("LDA #300")
        self.assertIn("out of range", ctx.exception.message)

    def test_program_overflows_memory(self):
        with self.assertRaises(AssemblerError) as ctx:
            assemble("ORG 0xFE\nLDA 0x01\nHLT")
        self.assertIn("too large", ctx.exception.message)

    def test_illegal_opcode_in_memory_halts_processor(self):
        result = assemble("ORG 0x00\nDB 0xFF, 0x00")
        cpu = run_result(result)
        self.assertTrue(cpu.halted)
        self.assertIn("Illegal opcode", cpu.halt_reason)

    def test_step_limit_stops_runaway_program(self):
        result = assemble("loop: JMP loop")
        cpu = CPU()
        cpu.load_image(result.image)
        records = cpu.run(max_steps=100)
        self.assertEqual(len(records), 100)
        self.assertFalse(cpu.halted)


if __name__ == "__main__":
    unittest.main()