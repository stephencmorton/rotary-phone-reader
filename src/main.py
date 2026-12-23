import json
import time

import esp32
import machine
import network

import pulse_decoder

# The hook pin must be able to wake the chip from deep sleep (GPIO 0-7 on ESP32-C6, RTC GPIOs on WROOM)
HOOK_PIN_NUMBER     = {"ESP32-C6": 3, "ESP32-WROOM": 33}[pulse_decoder.board]
HOOK_DEBOUNCE_MS    = 50
OFF_HOOK_TIMEOUT_MS = 60000


def main():
    """Read dialed numbers while the receiver is lifted, then deep sleep."""
    # High when off-hook. Needs an external 1M pull-down.
    hook_pin = machine.Pin(HOOK_PIN_NUMBER, machine.Pin.IN)

    if hook_pin.value():
        # Listen for pulses before anything slow, so early dialing is not lost
        pulse_decoder.init()

        with open("prefs.json") as f:
            prefs = json.load(f)
        wlan = network.WLAN(network.STA_IF)
        wlan.active(True)
        wlan.connect(prefs["ssid"], prefs["wifi_password"])

        connected     = False
        last_activity = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), last_activity) < OFF_HOOK_TIMEOUT_MS:
            if not hook_pin.value():
                time.sleep_ms(HOOK_DEBOUNCE_MS)
                if not hook_pin.value():
                    break

            if not connected and wlan.isconnected():
                connected = True
                print("Wi-Fi connected, ms since boot:", time.ticks_ms())

            dialed_number = pulse_decoder.retrieve_dialed_number(as_string=True)
            if dialed_number:
                print("Detected dialed phone number:", dialed_number)
                last_activity = time.ticks_ms()

            time.sleep_ms(100)

        wlan.active(False)

    # If the receiver was left off the hook, wake when it is hung up; otherwise wake when it is lifted
    wake_level = esp32.WAKEUP_ALL_LOW if hook_pin.value() else esp32.WAKEUP_ANY_HIGH
    esp32.wake_on_ext1(pins=(hook_pin,), level=wake_level)
    machine.deepsleep()


main()
