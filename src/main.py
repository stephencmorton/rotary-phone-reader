import json
import time

import network

import pulse_decoder


def main():
    """Connect to Wi-Fi from prefs.json and print dialed numbers as they arrive."""
    with open("prefs.json") as f:
        prefs = json.load(f)
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(prefs["ssid"], prefs["wifi_password"])

    pulse_decoder.init()
    while True:
        dialed_number = pulse_decoder.retrieve_dialed_number(as_string=True)
        if dialed_number:
            print("Detected dialed phone number:", dialed_number)

        # Sleep for a bit to avoid excessive polling
        time.sleep(0.1)


main()
