# RoboEyes

A smooth, thread-safe animation engine for robot eyes on a 128×64 I2C OLED display.  
Runs a virtual emulator on your laptop for development, switches to hardware drivers automatically on Raspberry Pi.  
Controlled via a REST API — change emotions, gaze direction, pupil shape, and trigger text overlays on the fly.

Built as an extensible Python library: subclass `RoboEyes`, add custom emotions, and plug in your own overlay types.

---

## Features

- Smooth interpolated transitions between all emotions and directions
- Autonomous blinking with randomised intervals
- Auto/random mode — cycles through emotions and directions independently
- Text overlays — display a message or scroll text, then automatically resume
- Dual environment — pygame emulator on laptop, `luma.oled` hardware on Pi
- Fully thread-safe REST API (Flask)
- Subclassable: add custom emotions, directions, and high-level robot behaviours
- Overlay system: `TextOverlay`, `ScrollingTextOverlay`, `IconOverlay`, or write your own

---

## Hardware

- Raspberry Pi (any model with I2C)
- SSD1306 128×64 OLED display (I2C, default address `0x3C`)

Wiring:

| OLED Pin | Pi Pin |
|----------|--------|
| VCC | 3.3V (Pin 1) |
| GND | GND (Pin 6) |
| SDA | GPIO 2 / SDA (Pin 3) |
| SCL | GPIO 3 / SCL (Pin 5) |

Enable I2C on the Pi: `sudo raspi-config` → Interface Options → I2C → Enable.

---

## Installation

### Mac / Windows / Linux — development with emulator

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
```

### Raspberry Pi — hardware mode

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-pi.txt
```

---

## Quick Start

```bash
python3 eyes.py
```

- **Laptop:** a Pygame window opens showing the eyes in auto mode.
- **Raspberry Pi:** the eyes render directly to the connected OLED.

The REST API starts automatically on port `5009`. Open a second terminal and try:

```bash
curl http://localhost:5009/emotion/HAPPY
curl http://localhost:5009/look/top-right
curl http://localhost:5009/overlay/text/HELLO
```

---

## REST API Reference

All endpoints return JSON. The server runs on port `5009`.

### GET endpoints — quick control

| Endpoint | Description |
|----------|-------------|
| `GET /emotion/<name>` | Set emotion. See emotion list below. |
| `GET /look/<direction>` | Set gaze direction. See direction list below. |
| `GET /look/<px>/<py>` | Set pupil offset directly (integers). |
| `GET /shape/<shape>` | Set pupil shape: `square`, `round`, `ellipse`, `none`, `random`. |
| `GET /mode/auto` | Enable autonomous random mode. |
| `GET /mode/manual` | Disable auto mode. |
| `GET /blink` | Trigger a single manual blink. |
| `GET /reset` | Return to NORMAL, center look, disable auto mode. |
| `GET /overlay/text/<message>` | Display a text overlay. Add `?duration=3.0` to set seconds. |
| `GET /status` | Full engine status snapshot. |

### POST /api/robot — combined control

Send multiple commands in a single request:

```bash
curl -X POST http://localhost:5009/api/robot \
  -H "Content-Type: application/json" \
  -d '{"emotion": "HAPPY", "look": "top-right", "shape": "round"}'
```

**All fields are optional:**

| Field | Type | Description |
|-------|------|-------------|
| `emotion` | string | Emotion name (case-insensitive) |
| `look` | string or object | Direction name, or `{"px": 5, "py": -2, "ox": 3, "oy": 0}` |
| `shape` | string | Pupil shape |
| `auto` | boolean | Enable/disable auto mode |
| `overlay` | object | `{"text": "Hi!", "align": "center", "wrap": true, "duration": 2.0}` — `duration` auto-calculated if omitted |

**Examples:**

```bash
# Emotion + direction together
curl -X POST http://localhost:5009/api/robot \
  -d '{"emotion": "SAD", "look": "bottom-right"}' \
  -H "Content-Type: application/json"

# Display a message overlay
curl -X POST http://localhost:5009/api/robot \
  -d '{"emotion": "HAPPY", "overlay": {"text": "GOAL!", "duration": 3.0}}' \
  -H "Content-Type: application/json"

# Enable auto mode
curl -X POST http://localhost:5009/api/robot \
  -d '{"auto": true}' \
  -H "Content-Type: application/json"

# Custom pupil coordinates
curl -X POST http://localhost:5009/api/robot \
  -d '{"look": {"px": 5, "py": -2, "ox": 8}}' \
  -H "Content-Type: application/json"
```

---

## Available Emotions

| Name | Description |
|------|-------------|
| `NORMAL` | Neutral, open eyes |
| `HAPPY` | Arched eyes with cheek blush marks |
| `ANGRY` | Inner top lids lowered |
| `SAD` | Outer top lids drooped |
| `SQUINTING` | All lids half-closed — horizontal slit |
| `SURPRISED` | Wider, taller eyes |
| `CONFUSED` | Left eye inner lid down, right outer up |
| `CLOSED` | Eyes closed (visible slit, not invisible) |
| `WINK_LEFT` | Left eye closed, right open |
| `WINK_RIGHT` | Right eye closed, left open |

## Available Directions

`center`, `up`, `down`, `left`, `right`,  
`top-left`, `top-right`, `bottom-left`, `bottom-right`  
(also accepts `up-left`, `up-right`, `down-left`, `down-right`)

## Available Pupil Shapes

`ellipse` (default), `round`, `square`, `none`, `random`

---

## Overlay System

Overlays interrupt the eye animation — the eyes close, the overlay displays for a set duration, then the eyes reopen with the same emotion as before.

### Text overlay (via API)

`TextOverlay` auto word-wraps long messages to fit the 128×64 display and auto-scales duration based on line count (1.0 s + 0.6 s × lines, minimum 1.5 s).

```bash
# Short message — centered, auto-duration (~1.5 s)
curl http://localhost:5009/overlay/text/HELLO

# Long message — auto word-wrapped, left aligned, 5 s
curl "http://localhost:5009/overlay/text/Hello%20Sachinthra,%20have%20a%20great%20day?align=left&duration=5"

# Explicit duration
curl "http://localhost:5009/overlay/text/System%20ready?duration=3.0"

# Disable auto-wrap (single line, clips at display edge)
curl "http://localhost:5009/overlay/text/Short?wrap=false"
```

**GET `/overlay/text/<message>` query params:**

| Param | Default | Description |
|-------|---------|-------------|
| `duration` | auto | Seconds to show. Omit for auto-calculated duration. |
| `align` | `center` | `center` or `left` |
| `wrap` | `true` | `false` to disable word-wrap |

### Text overlay (via POST)

```bash
curl -X POST http://localhost:5009/api/robot \
  -H "Content-Type: application/json" \
  -d '{"overlay": {"text": "System ready!", "align": "left", "duration": 3.0}}'
```

**POST `overlay` object fields:**

| Field | Default | Description |
|-------|---------|-------------|
| `text` | — | The message to display |
| `duration` | auto | Seconds. Omit for auto-calculated. |
| `align` | `center` | `center` or `left` |
| `wrap` | `true` | Set `false` to disable word-wrap |

### Scrolling text overlay (in code)

Use `ScrollingTextOverlay` for very long messages — scrolls right-to-left. Duration auto-scales with text length at 60 px/s.

```python
from robo_eyes.overlays import ScrollingTextOverlay

eyes.trigger_overlay(ScrollingTextOverlay("Today's weather is sunny and warm!"))
# or with explicit duration:
eyes.trigger_overlay(ScrollingTextOverlay("Long message...", duration=6.0))
```

### Custom overlay in code

```python
from robo_eyes.overlays import Overlay

class HeartOverlay(Overlay):
    duration = 2.0

    def render(self, draw, oled_w, oled_h):
        draw.rectangle((0, 0, oled_w, oled_h), fill="black")
        # draw your pixel art here using Pillow's ImageDraw API
        draw.text((oled_w // 2, oled_h // 2), "♥", fill="white", anchor="mm")

eyes.trigger_overlay(HeartOverlay())
```

> See [docs/overlays.md](docs/overlays.md) for the full overlay API reference.

---

## Using as a Library

### Basic usage

```python
from robo_eyes import RoboEyes, TextOverlay
from robo_eyes.api.flask_api import RoboEyesFlaskAPI

# device = your luma display device
eyes = RoboEyes(device)

api = RoboEyesFlaskAPI(eyes, port=5009)
api.start()  # Flask runs in background

eyes.set_emotion("HAPPY")
eyes.set_look("top-right")
eyes.trigger_overlay(TextOverlay("HELLO!", duration=2.0))

eyes.run()   # blocks main thread (required for pygame on macOS)
             # use eyes.start() on Raspberry Pi if you need non-blocking
```

### Adding custom emotions

```python
eyes = RoboEyes(device, extra_emotions={
    "SLEEPY": {
        "w": 28, "h": 40,
        "lt_o": 0.45, "lt_i": 0.45, "lb_o": 0.0, "lb_i": 0.0,
        "rt_o": 0.45, "rt_i": 0.45, "rb_o": 0.0, "rb_i": 0.0,
        "cheeks": 0.0,
    }
})
```

Emotion keys: `w`, `h`, `lt_o`, `lt_i`, `lb_o`, `lb_i`, `rt_o`, `rt_i`, `rb_o`, `rb_i`, `cheeks`  
Lid values are `0.0` (fully open) → `0.93` (fully closed, visible slit).

### Subclassing

```python
from robo_eyes import RoboEyes, TextOverlay

class MyRobot(RoboEyes):
    EXTRA_EMOTIONS = {
        "SMUG": {
            "w": 28, "h": 40,
            "lt_o": 0.0, "lt_i": 0.3, "lb_o": 0.4, "lb_i": 0.0,
            "rt_o": 0.0, "rt_i": 0.0, "rb_o": 0.6, "rb_i": 0.6,
            "cheeks": 0.0,
        }
    }

    def __init__(self, device):
        super().__init__(device, extra_emotions=self.EXTRA_EMOTIONS)

    def greet(self, name=""):
        self.set_emotion("HAPPY")
        self.trigger_overlay(TextOverlay(f"HI {name.upper()}!", duration=2.5))

    def sleep(self):
        self.set_auto(False)
        self.set_emotion("SLEEPY")
```

See [examples/custom_robot.py](examples/custom_robot.py) for a full working example.

---

## Project Structure

```
robot-eyes/
├── eyes.py                       # Entry point — run this
├── requirements-dev.txt          # Mac/Linux/Windows dev deps
├── requirements-pi.txt           # Raspberry Pi hardware deps
├── Makefile                      # Developer convenience targets
├── pyproject.toml                # Installable package config
├── docs/                         # Developer documentation
│   ├── index.md                  # Docs overview and navigation
│   ├── architecture.md           # System design and threading model
│   ├── overlays.md               # Full overlay API reference
│   ├── emotions.md               # Emotion keys and customisation
│   ├── api-reference.md          # Full REST API reference
│   └── extending.md              # Subclassing and advanced usage
├── examples/
│   └── custom_robot.py           # Subclassing + overlay demo
└── robo_eyes/
    ├── __init__.py               # Public API surface
    ├── definitions.py            # Default EMOTIONS and DIRECTIONS
    ├── engine.py                 # RoboEyes class — animation core
    ├── overlays.py               # Overlay, TextOverlay, IconOverlay, ScrollingTextOverlay
    └── api/
        └── flask_api.py          # Optional Flask REST API adapter
```

> Full developer docs: **[docs/index.md](docs/index.md)**

---

## Running as a Service on Raspberry Pi

**1. Clone and install on the Pi:**

```bash
git clone https://github.com/<your-username>/robot-eyes.git
cd robot-eyes
make install-pi
```

**2. To update later:**

```bash
cd ~/robot-eyes
git pull
```

**3. Set up autostart on boot:**

```bash
make service
```

This installs a systemd service that starts automatically on boot and restarts on crash.

**Managing the service:**

| Goal | Command |
|------|---------|
| Start now | `sudo systemctl start robot-eyes` |
| Stop now | `sudo systemctl stop robot-eyes` |
| Enable autostart on boot | `sudo systemctl enable robot-eyes` |
| Disable autostart on boot | `sudo systemctl disable robot-eyes` |
| Restart | `sudo systemctl restart robot-eyes` |
| Check status | `sudo systemctl status robot-eyes` |
| Live logs | `journalctl -u robot-eyes -f` |

> `enable`/`disable` controls boot autostart only — it does **not** start or stop the service immediately.

To remove the service entirely:

```bash
make unservice
```

---

## License

MIT

