# rotary-phone-reader
A small **MicroPython** library to read dialled numbers from a rotary phone. Use an old phone as an input device for your retro-futuristic project.

I designed this for ESP32-C6 and classic ESP32-WROOM boards, but any board whose `machine.Pin` supports interrupts should work.

The library only reads the dial. What a number means, the hook switch, power saving and networking are up to your program. For a complete
application, see [rotary-sonos-controller](https://github.com/stephencmorton/rotary-sonos-controller).

## WORK IN PROGRESS
**This has not yet been verified with a phone on the board.**

## Installation

From your computer:

```sh
mpremote mip install github:stephencmorton/rotary-phone-reader
```

Or from the REPL, on a board that is already on the network:

```python
import mip
mip.install("github:stephencmorton/rotary-phone-reader")
```

## Usage

```python
import time
from machine import Pin
from rotary_phone_reader import RotaryDial

dial = RotaryDial(Pin(2, Pin.IN, Pin.PULL_DOWN))
dial.start()

while True:
    number = dial.read_number(as_string=True)
    if number:
        print("Dialed:", number)
    time.sleep(0.1)
```

| Method | What it does |
|---|---|
| `RotaryDial(pin)` | Uses an input `Pin` that you have configured. |
| `start()` | Discards any partly dialed number and starts listening. |
| `read_number(as_string=False)` | Returns the number once it is complete, as a list of digits or a string, else `None`. |
| `idle_ms()` | Time since the dial line last changed, for your own timeouts. |
| `stop()` | Stops listening. |

## Wiring

Connect the dial's pulse contact between your GPIO pin and 3V3, with the pin's pull-down enabled. The contact is normally closed: the pin is high at
rest and low during each pulse.

## Settings

`DEBOUNCE_MS`, `DIGIT_GAP_MS` and `NUMBER_TIMEOUT_MS` are attributes of `RotaryDial` that set the pulse timing. You should not have to touch them,
but if your phone's characteristics are different from those expected, you can change them on your instance.

## Further Reading
### References
- https://en.wikipedia.org/wiki/Pulse_dialing
- https://www.dialogic.com/webhelp/csp1010/8.4.1_ipn3/dev_overview_dsp_one_-_e1_dial_pulse_address_signaling.htm
- https://www.3amsystems.com/World_Tone_Database/Signalling_guide?q=Pulse_dialing
- https://fahrplan.events.ccc.de/congress/2023/fahrplan/system/event_attachments/attachments/000/004/462/original/analog_phones.pdf

## Unit testing

The tests run on your computer, with the hardware simulated:

```sh
python3 -m unittest discover tests
```

They do not replace trying it with your phone on the board.
