# RoboEyes — Developer Documentation

Welcome to the developer docs for **RoboEyes** — a smooth, thread-safe animation engine for robot eyes on a 128×64 I2C OLED display.

---

## Contents

| Document | What's inside |
|----------|---------------|
| [architecture.md](architecture.md) | System design, threading model, animation loop, data flow |
| [emotions.md](emotions.md) | Emotion key reference, built-in emotions, adding custom emotions |
| [overlays.md](overlays.md) | Full overlay API: `TextOverlay`, `ScrollingTextOverlay`, `IconOverlay`, custom overlays |
| [api-reference.md](api-reference.md) | Complete REST API reference — all endpoints, params, response schemas |
| [extending.md](extending.md) | Subclassing `RoboEyes`, adding behaviors, integrating with MQTT / serial / other backends |

---

## Quick Orientation

```
eyes.py                ← entry point  (device auto-detect, wires everything together)
robo_eyes/
  engine.py            ← RoboEyes class  (all animation state + public API)
  definitions.py       ← DEFAULT_EMOTIONS, DEFAULT_DIRECTIONS  (pure data)
  overlays.py          ← Overlay base class + built-in overlay types
  api/
    flask_api.py       ← RoboEyesFlaskAPI  (optional REST adapter, fully decoupled)
```

The library is intentionally layered:

1. **`RoboEyes`** — knows nothing about HTTP. Works standalone with any luma device.
2. **`RoboEyesFlaskAPI`** — wraps a `RoboEyes` instance and exposes a REST interface.  
   You can replace this with MQTT, serial, WebSockets, or any other transport.
3. **Overlays** — pluggable rendering units. Write one by subclassing `Overlay`.

---

## Running the emulator (Mac / Linux)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python3 eyes.py
```

A Pygame window opens. The REST API starts on `http://localhost:5009`.

## Running on Raspberry Pi

```bash
git clone https://github.com/<your-username>/robot-eyes.git
cd robot-eyes
make install-pi
python3 eyes.py     # or: make service  (systemd autostart)
```

---

## Useful make targets

| Target | What it does |
|--------|-------------|
| `make install-dev` | Install dev deps into `.venv` |
| `make install-pi` | Install Pi hardware deps into `.venv` |
| `make run` | Start `eyes.py` via the venv |
| `make service` | Install + enable a systemd service (Pi only) |
| `make unservice` | Disable and remove the systemd service |
| `make clean` | Remove `__pycache__`, `.egg-info`, `dist/` |

**Managing the service after install:**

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
