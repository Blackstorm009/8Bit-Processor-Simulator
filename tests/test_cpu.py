"""
Unit tests for the processor core (Phase 3).

Run from the project root with:
    python -m unittest -v
"""
import unittest

from src.processor.cpu import CPU
from src.processor.instruction_set import (
    BY_OPCODE,
    DIR,
    IMM,
    INSTRUCTIONS,
    by_opcode,
    lookup,
)
from src.processor.memory import Memory


def make_cpu(code=(), data=None, start=0):
    """Build a CPU with `code` placed at `start` and extra bytes from `data`."""
    image = {start + i: b for i, b in enumerate(code)}
    image.update(data or {})
    cpu = CPU()
    cpu.load_image(image)
    return cpu


class InstructionSetTests(unittest.TestCase):
    def test_opcodes_are_unique_bytes(self):
        self.assertEqual(len(BY_OPCODE), len(INSTRUCTIONS))
        for ins in INSTRUCTIONS:
            self.assertTrue(0 <= ins.opcode <= 0xFF)

    def test_lookup_by_name_and_mode(self):
        self.assertEqual(lookup("LDA", IMM).opcode, 0x10)
        self.assertEqual(lookup("LDA", DIR).opcode, 0x11)
        self.assertEqual(by_opcode(0x21).mnemonic, "ADD")

    def test_undefined_opcode_returns_none(self):
        self.assertIsNone(by_opcode(0xFF))


class MemoryTests(unittest.TestCase):
    def test_read_write(self):
        m = Memory()
        m.write(0x80, 0xAB)
        self.assertEqual(m.read(0x80), 0xAB)

    def test_address_out_of_range(self):
        m = Memory()
        with self.assertRaises(ValueError):
            m.read(256)
        with self.assertRaises(ValueError):
            m.write(-1, 0)

    def test_value_out_of_range(self):
        with self.assertRaises(ValueError):
            Memory().write(0, 256)

    def test_load_and_clear(self):
        m = Memory()
        m.load({0: 1, 1: 2})
        self.assertEqual(m.snapshot()[:2], [1, 2])
        m.clear()
        self.assertEqual(m.read(0), 0)

    def test_size_is_256(self):
        self.assertEqual(len(Memory().snapshot()), 256)


class DataMovementTests(unittest.TestCase):
    def test_lda_immediate(self):
        cpu = make_cpu([0x10, 0x05])
        cpu.step()
        self.assertEqual(cpu.acc, 5)
        self.assertFalse(cpu.z)
        self.assertFalse(cpu.n)
        self.assertEqual(cpu.pc, 2)
        self.assertEqual(cpu.cycles, 1)

    def test_lda_zero_sets_z(self):
        cpu = make_cpu([0x10, 0x00])
        cpu.step()
        self.assertTrue(cpu.z)

    def test_lda_negative_sets_n(self):
        cpu = make_cpu([0x10, 0xFD])
        cpu.step()
        self.assertEqual(cpu.acc, 0xFD)
        self.assertTrue(cpu.n)

    def test_lda_direct(self):
        cpu = make_cpu([0x11, 0x80], data={0x80: 0x2A})
        cpu.step()
        self.assertEqual(cpu.acc, 0x2A)

    def test_ldax_uses_index_with_wraparound(self):
        # X = 0x90, so LDAX 0xF0 reads (0xF0 + 0x90) mod 256 = 0x80
        cpu = make_cpu([0x50, 0x90, 0x12, 0xF0], data={0x80: 0x77})
        cpu.step()
        cpu.step()
        self.assertEqual(cpu.acc, 0x77)

    def test_sta_writes_memory_and_reports_change(self):
        cpu = make_cpu([0x10, 0xC8, 0x13, 0x90], data={0x90: 0})
        cpu.step()
        record = cpu.step()
        self.assertEqual(cpu.memory.read(0x90), 0xC8)
        self.assertEqual(record.memory_writes, [(0x90, 0, 0xC8)])

    def test_ldx_inx_txa(self):
        # Every instruction is two bytes, so INX and TXA need a padding 00.
        cpu = make_cpu([0x50, 0x03, 0x51, 0x00, 0x52, 0x00])
        cpu.step()
        cpu.step()
        self.assertEqual(cpu.x, 4)
        cpu.step()
        self.assertEqual(cpu.acc, 4)


class ArithmeticTests(unittest.TestCase):
    def test_add_immediate(self):
        cpu = make_cpu([0x10, 0x05, 0x20, 0x03])
        cpu.run(max_steps=2)
        self.assertEqual(cpu.acc, 8)
        self.assertFalse(cpu.c)

    def test_add_carry_wraps_modulo_256(self):
        # 200 + 100 = 300 -> 44 with carry
        cpu = make_cpu([0x10, 0xC8, 0x20, 0x64])
        cpu.run(max_steps=2)
        self.assertEqual(cpu.acc, 0x2C)
        self.assertTrue(cpu.c)
        self.assertFalse(cpu.z)
        self.assertFalse(cpu.n)

    def test_add_to_zero_sets_z_and_c(self):
        # 255 + 1 = 0 with carry
        cpu = make_cpu([0x10, 0xFF, 0x20, 0x01])
        cpu.run(max_steps=2)
        self.assertEqual(cpu.acc, 0)
        self.assertTrue(cpu.z)
        self.assertTrue(cpu.c)

    def test_add_direct(self):
        cpu = make_cpu([0x11, 0x80, 0x21, 0x81], data={0x80: 10, 0x81: 20})
        cpu.run(max_steps=2)
        self.assertEqual(cpu.acc, 30)

    def test_addx_indexed(self):
        # X = 1, so ADDX 0x80 adds M[0x81] = 9
        cpu = make_cpu([0x50, 0x01, 0x10, 0x00, 0x22, 0x80], data={0x80: 5, 0x81: 9})
        cpu.run(max_steps=3)
        self.assertEqual(cpu.acc, 9)

    def test_sub_without_borrow(self):
        cpu = make_cpu([0x10, 0x0A, 0x30, 0x03])
        cpu.run(max_steps=2)
        self.assertEqual(cpu.acc, 7)
        self.assertFalse(cpu.c)

    def test_sub_with_borrow_wraps_and_sets_n(self):
        # 5 - 10 = -5 -> 251 (0xFB), borrow set, bit 7 set
        cpu = make_cpu([0x10, 0x05, 0x30, 0x0A])
        cpu.run(max_steps=2)
        self.assertEqual(cpu.acc, 0xFB)
        self.assertTrue(cpu.c)
        self.assertTrue(cpu.n)

    def test_sub_direct(self):
        cpu = make_cpu([0x10, 0x09, 0x31, 0x80], data={0x80: 4})
        cpu.run(max_steps=2)
        self.assertEqual(cpu.acc, 5)

    def test_cmp_leaves_acc_unchanged_and_sets_z(self):
        cpu = make_cpu([0x10, 0x05, 0x40, 0x05])
        cpu.run(max_steps=2)
        self.assertEqual(cpu.acc, 5)
        self.assertTrue(cpu.z)
        self.assertFalse(cpu.c)

    def test_cmp_borrow_sets_c_without_changing_acc(self):
        cpu = make_cpu([0x10, 0x03, 0x40, 0x09])
        cpu.run(max_steps=2)
        self.assertEqual(cpu.acc, 3)
        self.assertTrue(cpu.c)

    def test_cmp_direct(self):
        cpu = make_cpu([0x10, 0x0A, 0x41, 0x80], data={0x80: 0x0A})
        cpu.run(max_steps=2)
        self.assertTrue(cpu.z)


class ControlFlowTests(unittest.TestCase):
    def test_jmp(self):
        cpu = make_cpu([0x60, 0x10])
        cpu.step()
        self.assertEqual(cpu.pc, 0x10)

    def test_jz_taken(self):
        cpu = make_cpu([0x10, 0x00, 0x61, 0x08])
        cpu.run(max_steps=2)
        self.assertEqual(cpu.pc, 0x08)

    def test_jz_not_taken(self):
        cpu = make_cpu([0x10, 0x01, 0x61, 0x08])
        cpu.run(max_steps=2)
        self.assertEqual(cpu.pc, 0x04)

    def test_jnz_taken(self):
        cpu = make_cpu([0x10, 0x01, 0x62, 0x08])
        cpu.run(max_steps=2)
        self.assertEqual(cpu.pc, 0x08)

    def test_jn_taken(self):
        cpu = make_cpu([0x10, 0xFF, 0x63, 0x08])
        cpu.run(max_steps=2)
        self.assertEqual(cpu.pc, 0x08)

    def test_jnn_taken(self):
        cpu = make_cpu([0x10, 0x01, 0x64, 0x08])
        cpu.run(max_steps=2)
        self.assertEqual(cpu.pc, 0x08)

    def test_jc_taken_after_borrow(self):
        cpu = make_cpu([0x10, 0x05, 0x30, 0x0A, 0x65, 0x0C])
        cpu.run(max_steps=3)
        self.assertEqual(cpu.pc, 0x0C)

    def test_jnc_taken_without_borrow(self):
        cpu = make_cpu([0x10, 0x0A, 0x30, 0x05, 0x66, 0x0C])
        cpu.run(max_steps=3)
        self.assertEqual(cpu.pc, 0x0C)

    def test_hlt_stops_processor(self):
        cpu = make_cpu([0x01, 0x00])
        record = cpu.step()
        self.assertTrue(record.halted)
        self.assertEqual(record.halt_reason, "HLT executed")
        self.assertIsNone(cpu.step())
        self.assertEqual(cpu.cycles, 1)

    def test_nop_advances_pc(self):
        cpu = make_cpu([0x00, 0x00])
        cpu.step()
        self.assertEqual(cpu.pc, 2)
        self.assertEqual(cpu.cycles, 1)

    def test_illegal_opcode_halts_without_counting_cycle(self):
        cpu = make_cpu([0xFF, 0x00])
        record = cpu.step()
        self.assertTrue(cpu.halted)
        self.assertIn("Illegal opcode", cpu.halt_reason)
        self.assertEqual(record.syntax, "???")
        self.assertEqual(cpu.cycles, 0)

    def test_pc_wraps_from_ff_to_00(self):
        cpu = make_cpu([], data={0xFE: 0x00, 0xFF: 0x00})
        cpu.pc = 0xFE
        cpu.step()
        self.assertEqual(cpu.pc, 0x00)


class RunTests(unittest.TestCase):
    def test_run_stops_on_hlt(self):
        cpu = make_cpu([0x10, 0x02, 0x20, 0x03, 0x01, 0x00])
        records = cpu.run()
        self.assertEqual(len(records), 3)
        self.assertEqual(cpu.acc, 5)
        self.assertTrue(cpu.halted)

    def test_run_respects_step_limit(self):
        cpu = make_cpu([0x60, 0x00])   # infinite loop: JMP 0
        records = cpu.run(max_steps=10)
        self.assertEqual(len(records), 10)
        self.assertFalse(cpu.halted)

    def test_step_record_contents(self):
        cpu = make_cpu([0x10, 0x07])
        record = cpu.step()
        self.assertEqual(record.cycle, 1)
        self.assertEqual(record.address, 0)
        self.assertEqual(record.syntax, "LDA #n")
        self.assertEqual(record.acc_before, 0)
        self.assertEqual(record.acc_after, 7)

    def test_reset_restores_registers_and_memory(self):
        cpu = make_cpu([0x10, 0x09, 0x13, 0x90], data={0x90: 0})
        cpu.run()
        self.assertEqual(cpu.memory.read(0x90), 9)
        cpu.reset()
        self.assertEqual(cpu.memory.read(0x90), 0)
        self.assertEqual(cpu.acc, 0)
        self.assertEqual(cpu.pc, 0)
        self.assertEqual(cpu.cycles, 0)
        self.assertFalse(cpu.halted)


class SampleProgramTests(unittest.TestCase):
    """Hand-encoded versions of two Phase 2 programs. The Phase 4 assembler
    should produce exactly these bytes."""

    def test_addition_program(self):
        # LDA 80 / ADD 81 / STA 82 / HLT, data 5, 3, 0
        code = [0x11, 0x80, 0x21, 0x81, 0x13, 0x82, 0x01, 0x00]
        cpu = make_cpu(code, data={0x80: 5, 0x81: 3, 0x82: 0})
        cpu.run()
        self.assertEqual(cpu.memory.read(0x82), 8)
        self.assertEqual(cpu.cycles, 4)

    def test_multiplication_program(self):
        # 4 x 6 by repeated addition, using JZ and JMP
        code = [
            0x11, 0x80,   # 00: LDA count
            0x61, 0x12,   # 02: JZ done
            0x11, 0x82,   # 04: LDA result
            0x21, 0x81,   # 06: ADD value
            0x13, 0x82,   # 08: STA result
            0x11, 0x80,   # 0A: LDA count
            0x30, 0x01,   # 0C: SUB #1
            0x13, 0x80,   # 0E: STA count
            0x60, 0x00,   # 10: JMP start
            0x01, 0x00,   # 12: done: HLT
        ]
        cpu = make_cpu(code, data={0x80: 4, 0x81: 6, 0x82: 0})
        cpu.run()
        self.assertEqual(cpu.memory.read(0x82), 24)
        self.assertTrue(cpu.halted)
        self.assertEqual(cpu.cycles, 39)   # 4 loop passes x 9 instructions + final check (2) + HLT


if __name__ == "__main__":
    unittest.main()