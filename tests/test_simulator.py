"""
Tests for the Phase 5 simulator.

Run from the project root with:
    py -m unittest -v
"""
import unittest

from src.processor.simulator import Simulator, Status

ADDITION = """
        ORG 0x00
        LDA a
        ADD b
        STA result
        HLT

        ORG 0x80
a:      DB 5
b:      DB 3
result: DB 0
"""

INFINITE = """
loop:   JMP loop
"""

BAD = """
LDA #1
FOO 5
"""


class LoadTests(unittest.TestCase):
    def test_load_success_sets_ready(self):
        sim = Simulator()
        self.assertTrue(sim.load(ADDITION))
        self.assertEqual(sim.status, Status.READY)
        self.assertIsNotNone(sim.assembly)

    def test_load_error_sets_error_with_line_number(self):
        sim = Simulator()
        self.assertFalse(sim.load(BAD))
        self.assertEqual(sim.status, Status.ERROR)
        self.assertIn("Line 3", sim.message)
        
    def test_step_without_program_is_refused(self):
        sim = Simulator()
        self.assertIsNone(sim.step())
        self.assertEqual(sim.status, Status.EMPTY)

    def test_failed_load_clears_previous_run(self):
        sim = Simulator()
        sim.load(ADDITION)
        sim.step()
        sim.load(BAD)
        self.assertEqual(sim.history, [])
        self.assertEqual(sim.cycles_used(), 0)


class StepTests(unittest.TestCase):
    def test_step_executes_one_instruction(self):
        sim = Simulator()
        sim.load(ADDITION)
        record = sim.step()
        self.assertEqual(record.cycle, 1)
        self.assertEqual(sim.cycles_used(), 1)
        self.assertEqual(len(sim.history), 1)
        self.assertEqual(sim.status, Status.PAUSED)

    def test_stepping_to_halt(self):
        sim = Simulator()
        sim.load(ADDITION)
        for _ in range(4):
            sim.step()
        self.assertEqual(sim.status, Status.HALTED)
        self.assertEqual(sim.cpu.memory.read(0x82), 8)
        self.assertIsNone(sim.step())

    def test_history_grows_in_order(self):
        sim = Simulator()
        sim.load(ADDITION)
        sim.step()
        sim.step()
        self.assertEqual([r.cycle for r in sim.history], [1, 2])


class RunTests(unittest.TestCase):
    def test_run_to_end_finishes_program(self):
        sim = Simulator()
        sim.load(ADDITION)
        sim.run_to_end()
        self.assertEqual(sim.status, Status.HALTED)
        self.assertEqual(sim.cpu.memory.read(0x82), 8)
        self.assertEqual(sim.cycles_used(), 4)

    def test_run_batch_limits_instructions(self):
        sim = Simulator()
        sim.load(INFINITE)
        produced = sim.run_batch(count=5)
        self.assertEqual(len(produced), 5)
        self.assertEqual(sim.status, Status.RUNNING)

    def test_run_batch_stops_at_halt(self):
        sim = Simulator()
        sim.load(ADDITION)
        produced = sim.run_batch(count=50)
        self.assertEqual(len(produced), 4)
        self.assertEqual(sim.status, Status.HALTED)

    def test_cycle_limit_protects_infinite_loop(self):
        sim = Simulator(max_cycles=20)
        sim.load(INFINITE)
        sim.run_to_end()
        self.assertEqual(sim.cycles_used(), 20)
        self.assertEqual(sim.status, Status.PAUSED)
        self.assertIn("limit", sim.message)

    def test_stop_pauses_at_next_batch_boundary(self):
        sim = Simulator()
        sim.load(INFINITE)
        sim.run_batch(count=3)
        sim.stop()
        self.assertEqual(sim.status, Status.RUNNING)   # takes effect on next batch
        produced = sim.run_batch(count=10)
        self.assertEqual(produced, [])
        self.assertEqual(sim.status, Status.PAUSED)
        self.assertEqual(sim.cycles_used(), 3)

    def test_stop_when_not_running_does_nothing(self):
        sim = Simulator()
        sim.load(ADDITION)
        sim.stop()
        self.assertEqual(sim.status, Status.READY)

    def test_run_can_resume_after_stop(self):
        sim = Simulator()
        sim.load(ADDITION)
        sim.step()
        sim.stop()
        sim.run_to_end()
        self.assertEqual(sim.status, Status.HALTED)
        self.assertEqual(sim.cpu.memory.read(0x82), 8)


class ResetTests(unittest.TestCase):
    def test_reset_restores_start_of_program(self):
        sim = Simulator()
        sim.load(ADDITION)
        sim.run_to_end()
        sim.reset()
        self.assertEqual(sim.status, Status.READY)
        self.assertEqual(sim.cycles_used(), 0)
        self.assertEqual(sim.history, [])
        self.assertEqual(sim.cpu.memory.read(0x82), 0)
        self.assertEqual(sim.cpu.pc, 0)

    def test_reset_without_program(self):
        sim = Simulator()
        sim.reset()
        self.assertEqual(sim.status, Status.EMPTY)

    def test_clear_returns_to_empty(self):
        sim = Simulator()
        sim.load(ADDITION)
        sim.clear()
        self.assertEqual(sim.status, Status.EMPTY)
        self.assertEqual(sim.source, "")


class StateTests(unittest.TestCase):
    def test_state_contains_registers_and_status(self):
        sim = Simulator()
        sim.load(ADDITION)
        sim.step()
        state = sim.state()
        self.assertEqual(state["PC"], 2)
        self.assertEqual(state["ACC"], 5)
        self.assertEqual(state["status"], "Paused")

    def test_last_record_matches_latest_step(self):
        sim = Simulator()
        sim.load(ADDITION)
        self.assertIsNone(sim.last_record())
        sim.step()
        self.assertEqual(sim.last_record().cycle, 1)


if __name__ == "__main__":
    unittest.main()