"""
eyes.py — entry point for RoboEyes.

Run directly:  python3 eyes.py
Then control via HTTP:
    curl http://localhost:5009/emotion/HAPPY
    curl http://localhost:5009/look/top-right
    curl http://localhost:5009/mode/auto
    curl http://localhost:5009/overlay/text/HELLO
    curl -X POST http://localhost:5009/api/robot \\
         -H "Content-Type: application/json" \\
         -d '{"emotion": "HAPPY", "overlay": {"text": "YAY!", "duration": 2}}'
"""

# --- SETUP: DETECT ENVIRONMENT ---
try:
    from luma.oled.device import ssd1306
    from luma.core.interface.serial import i2c
    device = ssd1306(i2c(port=1, address=0x3C))
    print("Running on Raspberry Pi")
except Exception as e:
    print(f"Hardware init failed ({e}), falling back to emulator.")
    from luma.emulator.device import pygame as pygame_device
    device = pygame_device(width=128, height=64, mode="1")
    print("Running on Laptop")

from robo_eyes import RoboEyes
from robo_eyes.api.flask_api import RoboEyesFlaskAPI


def main():
    eyes = RoboEyes(device)
    eyes.set_auto(True)

    # Flask runs in a background thread — must be started BEFORE eyes.run()
    api = RoboEyesFlaskAPI(eyes, port=5009)
    api.start()

    print("RoboEyes running. Control via:")
    print("  http://localhost:5009/emotion/HAPPY")
    print("  http://localhost:5009/look/top-right")
    print("  http://localhost:5009/mode/auto")
    print("  http://localhost:5009/overlay/text/HELLO")
    print("  http://localhost:5009/blink")
    print("  http://localhost:5009/reset")

    # run() blocks the main thread — required on macOS for pygame/SDL.
    # On Raspberry Pi (luma.oled hardware) you can use eyes.start() instead.
    try:
        eyes.run()
    except KeyboardInterrupt:
        eyes.stop()
        print("Stopping...")


if __name__ == "__main__":
    main()