"""Print each number dialed."""
import time

from machine import Pin

from rotary_phone_reader import RotaryDial

# GPIO2 suits a FireBeetle ESP32-C6; use a pin that is free on your board
dial = RotaryDial(Pin(2, Pin.IN, Pin.PULL_DOWN))
dial.start()

while True:
    number = dial.read_number(as_string=True)
    if number:
        print("Dialed:", number)
    time.sleep(0.1)
