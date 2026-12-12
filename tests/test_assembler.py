"""
Tests for the assembler (Phases 4 and 8).

Run from the project root with:
    py -m unittest -v
"""
import unittest

from src.processor.assembler import AssemblerError, assemble
from src.processor.cpu import CPU


def run_source(source: str) -> CPU:
    """Assemble and run a program, returning the CPU for inspection."""
    result = assemble(source)
    cpu = CPU()
    cpu.load_image(result.image)
    cpu.run()
    return cpu


class EncodingTests(unittest.TestCase):
    def test_immediate_direct_and_indexed_encoding(self):
        result = assemble("LDA #5\nLDA 0x80\nLDAX 0x90\nSTA 0x81")
        self.assertEqual(result.image, {
            0: 0x10, 1: 0x05,
            2: 0x11, 3: 0x80,
            4: 0x12, 5: 0x90,
            6: 0x13, 7: 0x81,
        })

    def test_no_operand_instructions_use_padding_byte(self):
        result = assemble("NOP\nHLT\nINX\nTXA")
        self.assertEqual(result.image, {
            0: 0x00, 1: 0x00,
            2: 0x01, 3: 0x00,
            4: 0x51, 5: 0x00,
            6: 0x52, 7: 0x00,
        })

    def test_case_insensitive_mnemonics(self):
        self.assertEqual(assemble("lda #5").image, assemble("LDA #5").image)

    def test_hex_and_decimal_numbers(self):
        self.assertEqual(assemble("LDA #0x0A").image[1], 10)
        self.assertEqual(assemble("LDA #10").image[1], 10)

    def test_negative_immediate_uses_two_complement(self):
        self.assertEqual(assemble("LDA #-3").image[1], 0xFD)

    def test_comments_and_blank_lines_are_ignored(self):
        result = assemble("; header\n\nLDA #1   ; load one\n\nHLT")
        self.assertEqual(result.image, {0: 0x10, 1: 0x01, 2: 0x01, 3: 0x00})

    def test_org_sets_address(self):
        result = assemble("ORG 0x80\nDB 7, 8")
        self.assertEqual(result.image, {0x80: 7, 0x81: 8})

    def test_db_accepts_mixed_formats(self):
        result = assemble("ORG 0x80\nDB 5, 0xFD, 0")
        self.assertEqual(result.image, {0x80: 5, 0x81: 0xFD, 0x82: 0})

    def test_label_on_its_own_line(self):
        result = assemble("start:\nHLT\nJMP start")
        self.assertEqual(result.labels["start"], 0)
        self.assertEqual(result.image[2], 0x60)
        self.assertEqual(result.image[3], 0x00)

    def test_label_with_instruction_on_same_line(self):
        result = assemble("start: HLT")
        self.assertEqual(result.labels["start"], 0)

    def test_forward_reference_to_label(self):
        result = assemble("JMP done\nNOP\ndone: HLT")
        self.assertEqual(result.image[1], 4)   # done is at address 4

    def test_listing_contains_one_entry_per_source_line(self):
        result = assemble("LDA #1\n\nHLT")
        self.assertEqual(len(result.listing), 3)
        self.assertEqual(result.listing[0].address, 0)
        self.assertEqual(result.listing[0].data, [0x10, 0x01])

    def test_code_and_data_counts(self):
        result = assemble("LDA #1\nHLT\nORG 0x80\nDB 1, 2, 3")
        self.assertEqual(result.code_bytes, 4)
        self.assertEqual(result.data_bytes, 3)

    def test_non_overlapping_org_blocks_are_accepted(self):
        result = assemble("ORG 0x80\nDB 1, 2\nORG 0x90\nDB 3")
        self.assertEqual(result.image, {0x80: 1, 0x81: 2, 0x90: 3})


class ErrorTests(unittest.TestCase):
    def assertAssemblerError(self, source: str, line_no: int, fragment: str):
        with self.assertRaises(AssemblerError) as ctx:
            assemble(source)
        self.assertEqual(ctx.exception.line_no, line_no)
        self.assertIn(fragment.lower(), ctx.exception.message.lower())

    def test_unknown_mnemonic(self):
        self.assertAssemblerError("LDA #1\nFOO 5", 2, "Unknown mnemonic")

    def test_immediate_out_of_range(self):
        self.assertAssemblerError("LDA #300", 1, "out of range")

    def test_immediate_too_negative(self):
        self.assertAssemblerError("LDA #-200", 1, "out of range")

    def test_address_out_of_range(self):
        self.assertAssemblerError("LDA 300", 1, "out of range")

    def test_negative_address_rejected(self):
        self.assertAssemblerError("LDA -1", 1, "not allowed")

    def test_undefined_label(self):
        self.assertAssemblerError("JMP nowhere", 1, "Undefined label 'nowhere'")

    def test_duplicate_label(self):
        self.assertAssemblerError("loop: NOP\nloop: HLT", 2, "defined twice")

    def test_missing_operand(self):
        self.assertAssemblerError("LDA", 1, "needs an operand")

    def test_no_operand_instruction_given_operand(self):
        self.assertAssemblerError("HLT 5", 1, "takes no operand")

    def test_immediate_not_supported(self):
        self.assertAssemblerError("JMP #5", 1, "does not support immediate")

    def test_direct_form_needs_immediate(self):
        self.assertAssemblerError("ADD 5\nSTA", 2, "needs an operand")
        self.assertAssemblerError("LDX 5", 1, "needs an immediate value")

    def test_invalid_number(self):
        self.assertAssemblerError("LDA #12G", 1, "not a valid number")

    def test_invalid_label_name(self):
        self.assertAssemblerError("1bad: NOP", 1, "Invalid label name")

    def test_org_out_of_range(self):
        self.assertAssemblerError("ORG 300", 1, "out of range")

    def test_program_runs_past_memory(self):
        self.assertAssemblerError("ORG 0xFF\nNOP", 2, "too large")

    def test_empty_db_value(self):
        self.assertAssemblerError("DB 1,,2", 1, "Empty value")

    def test_empty_program(self):
        with self.assertRaises(AssemblerError):
            assemble("; nothing here\n")

    def test_error_message_includes_line_number(self):
        with self.assertRaises(AssemblerError) as ctx:
            assemble("NOP\nNOP\nLDA #999")
        self.assertIn("Line 3", str(ctx.exception))

    def test_overlapping_org_blocks_are_rejected(self):
        # Line 1 is blank, so the overlapping DB is on line 5.
        source = """
        ORG 0x80
        DB 1, 2, 3
        ORG 0x81
        DB 9
"""
        with self.assertRaises(AssemblerError) as ctx:
            assemble(source)
        self.assertEqual(ctx.exception.line_no, 5)
        self.assertIn("overlaps", ctx.exception.message)


class ProgramTests(unittest.TestCase):
    """The assembled output must match the programs hand-encoded in Phase 3."""

    ADDITION = """
        ORG 0x00
        LDA a          ; load first number
        ADD b          ; add second number
        STA result     ; store the sum
        HLT

        ORG 0x80
a:      DB 5
b:      DB 3
result: DB 0
    """

    MULTIPLICATION = """
        ORG 0x00
start:  LDA count
        JZ  done
        LDA result
        ADD value
        STA result
        LDA count
        SUB #1
        STA count
        JMP start
done:   HLT

        ORG 0x80
count:  DB 4
value:  DB 6
result: DB 0
    """

    def test_addition_program_result(self):
        cpu = run_source(self.ADDITION)
        self.assertEqual(cpu.memory.read(0x82), 8)
        self.assertEqual(cpu.cycles, 4)

    def test_multiplication_program_result(self):
        cpu = run_source(self.MULTIPLICATION)
        self.assertEqual(cpu.memory.read(0x82), 24)
        self.assertEqual(cpu.cycles, 39)

    def test_multiplication_labels(self):
        result = assemble(self.MULTIPLICATION)
        self.assertEqual(result.labels["start"], 0)
        self.assertEqual(result.labels["done"], 0x12)
        self.assertEqual(result.labels["count"], 0x80)


if __name__ == "__main__":
    unittest.main()