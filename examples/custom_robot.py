"""
Example: Custom robot built on top of RoboEyes.

This shows how to:
  1. Add custom emotions
  2. Add custom directions
  3. Subclass RoboEyes with domain-specific methods
  4. Use the overlay system
  5. Wire up the Flask API

Run:
    python3 examples/custom_robot.py
"""

# --- Device setup (same auto-detect as eyes.py) ---
try:
    from luma.oled.device import ssd1306
    from luma.core.interface.serial import i2c
    device = ssd1306(i2c(port=1, address=0x3C))
except Exception:
    from luma.emulator.device import pygame as pygame_device
    device = pygame_device(width=128, height=64, mode="1")

# --- Import library ---
from robo_eyes import RoboEyes, TextOverlay, ScrollingTextOverlay
from robo_eyes.api.flask_api import RoboEyesFlaskAPI


# --- Subclass to add your own emotions and helper methods ---
class MyRobot(RoboEyes):
    EXTRA_EMOTIONS = {
        # A sleepy, half-closed look
        "SLEEPY": {
            "w": 28, "h": 40,
            "lt_o": 0.45, "lt_i": 0.45,
            "lb_o": 0.0,  "lb_i": 0.0,
            "rt_o": 0.45, "rt_i": 0.45,
            "rb_o": 0.0,  "rb_i": 0.0,
            "cheeks": 0.0,
        },
        # Devious one-sided smirk
        "SMUG": {
            "w": 28, "h": 40,
            "lt_o": 0.0,  "lt_i": 0.3,
            "lb_o": 0.4,  "lb_i": 0.0,
            "rt_o": 0.0,  "rt_i": 0.0,
            "rb_o": 0.6,  "rb_i": 0.6,
            "cheeks": 0.0,
        },
    }

    EXTRA_DIRECTIONS = {
        # Extreme corner glances
        "far-left":  {"px": -8, "py": 0, "ox": -8, "oy": 0},
        "far-right": {"px": 8,  "py": 0, "ox": 8,  "oy": 0},
    }

    def __init__(self, device):
        super().__init__(
            device,
            extra_emotions=self.EXTRA_EMOTIONS,
            extra_directions=self.EXTRA_DIRECTIONS,
        )

    # --- High-level domain methods ---

    def greet(self, name: str = ""):
        """Wave hello: show HAPPY + overlay greeting text."""
        self.set_emotion("HAPPY")
        self.set_look("center")
        msg = f"HI {name.upper()}!" if name else "HELLO!"
        self.trigger_overlay(TextOverlay(msg, duration=2.5))

    def announce(self, message: str):
        """Scroll a message across the screen."""
        self.trigger_overlay(ScrollingTextOverlay(message, duration=4.0))

    def sleep(self):
        """Enter sleep mode — slow blink then hold SLEEPY."""
        self.set_auto(False)
        self.set_emotion("SLEEPY")
        self.set_look("center")

    def wake_up(self):
        """Wake up with a blink and return to NORMAL."""
        self.set_emotion("NORMAL")
        self.trigger_blink()


# --- Wire it up ---
if __name__ == "__main__":
    robot = MyRobot(device)

    api = RoboEyesFlaskAPI(robot, port=5009)
    api.start()

    # Demo sequence runs after Flask is up, before blocking on run()
    import threading
    def demo():
        import time
        time.sleep(1)
        robot.greet("World")
        time.sleep(3)
        robot.announce("RoboEyes library demo!")
        time.sleep(5)
        robot.set_auto(True)
    threading.Thread(target=demo, daemon=True).start()

    print("Running. Ctrl+C to stop.")
    try:
        robot.run()
    except KeyboardInterrupt:
        robot.stop()
        print("Done.")
