# Extending RoboEyes

---

## Using RoboEyes as a library

`RoboEyes` and `RoboEyesFlaskAPI` are fully decoupled — you can use either or both.

```python
from robo_eyes import RoboEyes, TextOverlay
from robo_eyes.api.flask_api import RoboEyesFlaskAPI

# 1. Create your device (or use the auto-detect pattern from eyes.py)
try:
    from luma.oled.device import ssd1306
    from luma.core.interface.serial import i2c
    device = ssd1306(i2c(port=1, address=0x3C))
except Exception:
    from luma.emulator.device import pygame as pygame_device
    device = pygame_device(width=128, height=64, scale=4, mode="1")

# 2. Instantiate the engine
eyes = RoboEyes(device)

# 3. Optionally attach a REST API
api = RoboEyesFlaskAPI(eyes, port=5009)
api.start()   # starts Flask in a background daemon thread

# 4. Control the eyes
eyes.set_emotion("HAPPY")
eyes.set_look("top-right")
eyes.trigger_overlay(TextOverlay("Hello!"))

# 5. Run (blocking — keeps pygame on main thread)
eyes.run()    # use eyes.start() on Pi if you need non-blocking
```

---

## `RoboEyes` public API

```python
# Lifecycle
eyes.start()                # non-blocking (background thread) — Pi
eyes.run()                  # blocking (main thread) — macOS / script entry
eyes.stop()                 # stop the animation loop

# Control
eyes.set_emotion("HAPPY")
eyes.set_look("top-right")
eyes.set_look({"px": 5, "py": -2})   # direct coordinate
eyes.set_pupil_shape("round")         # or "square", "ellipse", "none", "random"
eyes.set_auto(True)                   # random cycling mode
eyes.reset()                          # back to NORMAL, center, manual

# Overlays
eyes.trigger_overlay(TextOverlay("Hi!"))
eyes.trigger_blink()

# Introspection
status = eyes.get_status()   # returns dict snapshot

# Dynamic extension
eyes.add_emotion("SLEEPY", {...})
eyes.add_direction("far-left", {"px": -12, "py": 0, "ox": -8, "oy": 0})
```

---

## Subclassing RoboEyes

Subclassing lets you bundle custom emotions, directions, and high-level behaviours in a single class — the cleanest pattern for a dedicated robot personality.

```python
from robo_eyes import RoboEyes, TextOverlay
from robo_eyes.overlays import ScrollingTextOverlay


class MyRobot(RoboEyes):

    EXTRA_EMOTIONS = {
        "SLEEPY": {
            "w": 28, "h": 40,
            "lt_o": 0.45, "lt_i": 0.45,
            "lb_o": 0.0,  "lb_i": 0.0,
            "rt_o": 0.45, "rt_i": 0.45,
            "rb_o": 0.0,  "rb_i": 0.0,
            "cheeks": 0.0,
        },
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
        "far-left":  {"px": -12, "py": 0, "ox": -8, "oy": 0},
        "far-right": {"px":  12, "py": 0, "ox":  8, "oy": 0},
    }

    def __init__(self, device):
        super().__init__(
            device,
            extra_emotions=self.EXTRA_EMOTIONS,
            extra_directions=self.EXTRA_DIRECTIONS,
        )

    def greet(self, name: str = ""):
        self.set_emotion("HAPPY")
        self.set_look("center")
        self.trigger_overlay(TextOverlay(f"Hi {name}!" if name else "Hello!", duration=2.5))

    def announce(self, message: str):
        self.set_emotion("SURPRISED")
        self.trigger_overlay(ScrollingTextOverlay(message))

    def sleep(self):
        self.set_auto(False)
        self.set_emotion("SLEEPY")
        self.set_look("down")

    def wake_up(self):
        self.set_emotion("SURPRISED")
        self.set_look("center")
        self.set_auto(True)
```

Usage:

```python
robot = MyRobot(device)
robot.greet("Sachinthra")
robot.run()
```

See [examples/custom_robot.py](../examples/custom_robot.py) for a runnable version.

---

## Replacing the Flask API

`RoboEyesFlaskAPI` is just one possible frontend. Because `RoboEyes` exposes a clean Python API you can drive it from anything:

### MQTT

```python
import paho.mqtt.client as mqtt

def on_message(client, userdata, msg):
    payload = json.loads(msg.payload)
    if "emotion" in payload:
        eyes.set_emotion(payload["emotion"])
    if "overlay" in payload:
        eyes.trigger_overlay(TextOverlay(payload["overlay"]))

client = mqtt.Client()
client.on_message = on_message
client.connect("localhost")
client.subscribe("robot/eyes")
client.loop_start()     # runs in background thread

eyes.run()
```

### Serial / UART

```python
import serial, threading, json

def serial_listener(eyes, port="/dev/ttyUSB0"):
    with serial.Serial(port, 9600) as ser:
        for line in ser:
            cmd = json.loads(line.strip())
            if cmd.get("type") == "emotion":
                eyes.set_emotion(cmd["value"])

threading.Thread(target=serial_listener, args=(eyes,), daemon=True).start()
eyes.run()
```

### WebSockets (Flask-SocketIO)

```python
from flask_socketio import SocketIO

socketio = SocketIO(flask_app, async_mode="threading")

@socketio.on("command")
def handle_command(data):
    if "emotion" in data:
        eyes.set_emotion(data["emotion"])
    if "overlay" in data:
        eyes.trigger_overlay(TextOverlay(data["overlay"]))
```

---

## Constructor parameters reference

```python
RoboEyes(
    device,                    # required — luma display device
    extra_emotions=None,       # dict of extra emotion definitions
    extra_directions=None,     # dict of extra direction definitions
    lerp_speed=0.35,           # 0.0–1.0, higher = snappier transitions
    oled_w=128,                # display width in pixels
    oled_h=64,                 # display height in pixels
)
```

---

## Thread safety guarantees

All public methods on `RoboEyes` are thread-safe. They acquire an internal `threading.Lock` for the minimum duration needed. You can call any method from Flask routes, MQTT callbacks, timers, or any other thread without external synchronisation.

---

## Testing without hardware

The project uses `luma.emulator` which provides a pygame window. You can also use `luma.emulator`'s `capture` device for headless testing:

```python
from luma.emulator.device import capture

device = capture(width=128, height=64, mode="1", file_template="frame_{0:04d}.png")
eyes = RoboEyes(device)
eyes.set_emotion("HAPPY")
eyes.start()

import time; time.sleep(1)
eyes.stop()
```

This writes PNG frames to disk — useful for CI or visual inspection without a display.
