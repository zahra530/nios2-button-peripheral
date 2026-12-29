"""Cycle-level checks of the peripheral model.

    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import unittest

from model.peripheral import EDGE, ENABLE, LEVEL, RAW, ButtonPeripheral, Debounce, EdgeDetect, Sync2


class SyncTests(unittest.TestCase):
    def test_two_cycle_latency(self):
        sync = Sync2()
        self.assertEqual(sync.step(1), 0)   # first flop takes it
        self.assertEqual(sync.step(1), 1)   # second flop had a whole cycle to settle
        self.assertEqual(sync.step(1), 1)

    def test_output_is_the_input_delayed_by_one_full_edge(self):
        # stable gets what meta held before the edge, so the input appears at
        # the output on the second clock edge after it arrives
        sync = Sync2()
        pattern = [0, 1, 1, 0, 0, 1, 0]
        outputs = [sync.step(level) for level in pattern]
        self.assertEqual(outputs, [0] + pattern[:-1])


class DebounceTests(unittest.TestCase):
    def test_output_moves_only_after_the_window(self):
        deb = Debounce(cycles=4)
        for _ in range(3):
            self.assertEqual(deb.step(1), 0)
        self.assertEqual(deb.step(1), 1)

    def test_bouncing_never_passes_through(self):
        deb = Debounce(cycles=4)
        pattern = [1, 0, 1, 0, 1, 0, 1, 0]
        outputs = [deb.step(level) for level in pattern]
        self.assertEqual(outputs, [0] * len(pattern))

    def test_a_change_that_does_not_hold_restarts_the_counter(self):
        deb = Debounce(cycles=4)
        deb.step(1); deb.step(1); deb.step(1)
        self.assertEqual(deb.step(0), 0)     # back down, counter restarts
        for _ in range(3):
            deb.step(1)
        self.assertEqual(deb.step(1), 1)

    def test_zero_window_is_refused(self):
        with self.assertRaises(ValueError):
            Debounce(cycles=0)


class EdgeTests(unittest.TestCase):
    def test_one_pulse_per_rising_edge(self):
        edge = EdgeDetect()
        pulses = [edge.step(level) for level in (0, 1, 1, 1, 0, 1)]
        self.assertEqual(pulses, [0, 1, 0, 0, 0, 1])


class PeripheralTests(unittest.TestCase):
    def make(self, cycles=4):
        return ButtonPeripheral(cycles=cycles)

    def hold(self, peripheral, buttons, cycles):
        for _ in range(cycles):
            peripheral.tick(buttons)

    def test_raw_register_tracks_the_pin_after_two_cycles(self):
        p = self.make()
        p.tick(0b0001); p.tick(0b0001); p.tick(0b0001)
        self.assertEqual(p.read(RAW), 0b0001)

    def test_level_register_waits_for_the_debounce_window(self):
        p = self.make(cycles=4)
        self.hold(p, 0b0010, 3)
        self.assertEqual(p.read(LEVEL), 0)
        self.hold(p, 0b0010, 2)
        self.assertEqual(p.read(LEVEL), 0b0010)

    def test_a_bounce_burst_produces_exactly_one_press(self):
        p = self.make(cycles=4)
        for _ in range(6):
            for level in (0b0001, 0):
                self.hold(p, level, 1)
        self.hold(p, 0b0001, 6)          # the press settles
        self.assertEqual(p.read(EDGE), 0b0001)
        self.assertEqual(p.read(EDGE), 0)   # the read cleared it

    def test_reading_the_edge_register_clears_it_but_keeps_a_new_press(self):
        p = self.make(cycles=2)
        self.hold(p, 0b0001, 4)
        first = p.read(EDGE)
        self.assertEqual(first, 0b0001)
        self.hold(p, 0, 4)               # release long enough to be seen
        self.hold(p, 0b0001, 4)
        self.assertEqual(p.read(EDGE), 0b0001)

    def test_irq_only_when_the_button_is_enabled(self):
        p = self.make(cycles=2)
        self.hold(p, 0b0100, 4)
        self.assertEqual(p.irq, 0)       # latched, but not enabled
        p.write(ENABLE, 0b0100)
        self.assertEqual(p.irq, 1)
        p.read(EDGE)                     # clearing the press clears the irq
        self.assertEqual(p.irq, 0)

    def test_enable_is_masked_to_four_bits(self):
        p = self.make()
        p.write(ENABLE, 0xFF)
        self.assertEqual(p.read(ENABLE), 0xF)


if __name__ == "__main__":
    unittest.main()
