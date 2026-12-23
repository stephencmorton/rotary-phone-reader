"""Desktop tests for rotary_phone_reader, using a fake clock and dial pin. No board needed."""
import unittest
from types import SimpleNamespace
from unittest import mock

from rotary_phone_reader import RotaryDial, decoder


def dial(digits, pps=10, percent_break=61, pause_ms=600):
    """Return the (time_ms, level) edges a dial produces for digits."""
    period    = 1000 / pps
    break_ms  = round(period * percent_break / 100)
    edges, t  = [], 1000
    for digit in digits:
        for n in range(digit or 10):
            start = t + round(period * n)
            edges += [(start, 0), (start + break_ms, 1)]
        t = edges[-1][0] + pause_ms
    return edges


class FakeDial:
    """A RotaryDial wired to a fake clock and pin."""

    def __init__(self, test):
        self.now, self.level, self.handler = 0, 1, None
        fake_time = SimpleNamespace(ticks_ms=lambda: self.now, ticks_diff=lambda a, b: a - b)
        patcher   = mock.patch.object(decoder, "time", fake_time)
        patcher.start()
        test.addCleanup(patcher.stop)
        self.pin  = SimpleNamespace(value=lambda: self.level, irq=lambda handler, trigger=0: setattr(self, "handler", handler), IRQ_RISING=1, IRQ_FALLING=2)
        self.dial = RotaryDial(self.pin)
        self.dial.start()

    def play(self, edges, stall=(0, 0)):
        """Apply edges to the pin; handlers due during the stall window run when it ends."""
        queue, pending = sorted(edges), 0
        for self.now in range(self.now, queue[-1][0] + 100):
            while queue and queue[0][0] == self.now:
                self.level = queue.pop(0)[1]
                pending += 1
            if not stall[0] <= self.now < stall[1]:
                for _ in range(pending):
                    self.handler(self.pin)
                pending = 0

    def number(self, **kwargs):
        """Wait out the end-of-number timeout and read the number."""
        self.now += self.dial.NUMBER_TIMEOUT_MS
        return self.dial.read_number(**kwargs)


class RotaryDialTest(unittest.TestCase):
    def check(self, digits, edges, expected=None, stall=(0, 0)):
        """Play edges and compare the number read."""
        fake = FakeDial(self)
        fake.play(edges, stall)
        self.assertEqual(fake.number(), digits if expected is None else expected)

    def test_each_digit(self):
        for digit in range(10):
            with self.subTest(digit=digit):
                self.check([digit], dial([digit]))

    def test_multi_digit_number_without_polling(self):
        digits = [8, 6, 7, 5, 3, 0, 9]
        self.check(digits, dial(digits))

    def test_timing_corners(self):
        for pps in (8, 11):
            for percent_break in (58, 64):
                with self.subTest(pps=pps, percent_break=percent_break):
                    self.check([1, 0, 5], dial([1, 0, 5], pps, percent_break))

    def test_bounce_on_every_edge(self):
        edges  = dial([3, 0, 1])
        bounce = [b for t, level in edges for b in ((t + 1, 1 - level), (t + 2, level))]
        self.check([3, 0, 1], edges + bounce)

    def test_short_handler_delays(self):
        for delay_ms in (10, 20):
            with self.subTest(delay_ms=delay_ms):
                self.check([3], dial([3]), stall=(1155, 1155 + delay_ms))

    def test_long_handler_delay_loses_one_pulse(self):
        # Known limit: two edges handled together look like bounce
        self.check([3], dial([3]), expected=[2], stall=(1155, 1225))

    def test_too_many_pulses_discards_the_number(self):
        fake = FakeDial(self)
        fake.play(dial([2, 11, 3]))
        self.assertIsNone(fake.number())
        fake.play([(fake.now + t, level) for t, level in dial([4])])
        self.assertEqual(fake.number(), [4])

    def test_long_pause_between_digits(self):
        self.check([4, 2], dial([4, 2], pause_ms=2500))

    def test_start_discards_a_partial_number(self):
        fake = FakeDial(self)
        fake.play(dial([4, 2]))
        fake.dial.start()
        self.assertIsNone(fake.number())

    def test_number_is_held_until_timeout(self):
        fake = FakeDial(self)
        fake.play(dial([4, 2]))
        self.assertIsNone(fake.dial.read_number())
        self.assertEqual(fake.number(as_string=True), "42")
        self.assertIsNone(fake.number())


    def test_stop_detaches_the_handler(self):
        fake = FakeDial(self)
        fake.dial.stop()
        self.assertIsNone(fake.handler)

    def test_idle_time_restarts_on_each_edge(self):
        fake = FakeDial(self)
        fake.play(dial([1]))
        self.assertEqual(fake.dial.idle_ms(), fake.now - 1061)


if __name__ == "__main__":
    unittest.main()
