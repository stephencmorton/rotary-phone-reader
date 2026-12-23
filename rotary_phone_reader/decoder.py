'''
Header.

I found a fair number of Arduino C (.ino) libraries to do this, but no good upython ones.

Pulses are counted, not timed: the pin handler counts each rising edge that follows a quiet spell, which rides out contact bounce and dials that
run fast or slow. MicroPython runs the handler a little after the edge, so it is kept short and copes with short delays.

ESP32 has pulse counter circuitry, but it does not seem to be supported in micropython (yet).

TODO
- remove more function call overhead in interrupt context.
'''
import time


class RotaryDial:
    """Reads the numbers dialed on a rotary phone from its pulse contact."""

    # North American dials run at 8-11 pulses per second with a 58-64% break, and pause at least 600 ms between digits
    DEBOUNCE_MS       = 20    # A pulse is only counted if the line was quiet this long
    DIGIT_GAP_MS      = 300   # A longer gap between pulses starts a new digit
    NUMBER_TIMEOUT_MS = 3000  # The number is complete once the line is quiet this long

    def __init__(self, pin):
        """Use pin, an input Pin already configured by the caller."""
        self.pin = pin
        self._reset()

    def _reset(self):
        """Discard any partly dialed number."""
        self.digit_pulses    = 0
        self.dialed_digits   = []
        self.last_edge_time  = time.ticks_ms()
        self.last_pulse_time = self.last_edge_time

    def start(self):
        """Discard any partly dialed number and start listening."""
        self._reset()
        self.pin.irq(trigger=self.pin.IRQ_RISING | self.pin.IRQ_FALLING, handler=self._pulse_handler)

    def stop(self):
        """Stop listening."""
        self.pin.irq(handler=None)

    def idle_ms(self):
        """Return the time since the line last changed."""
        return time.ticks_diff(time.ticks_ms(), self.last_edge_time)

    def _end_digit(self):
        """Store any counted pulses as a digit; ten pulses is 0, and more than ten is None."""
        if self.digit_pulses:
            self.dialed_digits.append(self.digit_pulses % 10 if self.digit_pulses <= 10 else None)
            self.digit_pulses = 0

    def _pulse_handler(self, pin):
        """Count a pulse when the line goes high after being quiet."""
        current_time        = time.ticks_ms()
        quiet_ms            = time.ticks_diff(current_time, self.last_edge_time)
        self.last_edge_time = current_time

        if pin.value() == 1 and quiet_ms >= self.DEBOUNCE_MS:
            if time.ticks_diff(current_time, self.last_pulse_time) > self.DIGIT_GAP_MS:
                self._end_digit()
            self.last_pulse_time = current_time
            self.digit_pulses += 1

    def read_number(self, as_string=False):
        """Return the dialed digits once the number is complete, else None."""
        if self.idle_ms() < self.NUMBER_TIMEOUT_MS:
            return None

        self._end_digit()
        if self.dialed_digits:
            # Retrieve and clear the dialed digits
            phone_number       = self.dialed_digits
            self.dialed_digits = []
            if None in phone_number:  # A bad digit: discard it all rather than act on a wrong number
                return None
            if as_string:
                return "".join(str(a) for a in phone_number)
            else:
                return phone_number
        return None
