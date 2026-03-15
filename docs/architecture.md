# Architecture

This document describes how RoboEyes is structured internally — the threading model, animation pipeline, and how all the pieces fit together.

---

## High-level overview

```
┌──────────────────────────────────────────────────────────────┐
│  eyes.py  (entry point)                                      │
│  • Auto-detects luma device (hardware vs emulator)           │
│  • Wires RoboEyes + RoboEyesFlaskAPI together                │
│  • Calls eyes.run() — blocks main thread (macOS requirement) │
└────────────────────┬─────────────────────────────────────────┘
                     │
         ┌───────────▼──────────────┐
         │  RoboEyes  (engine.py)   │
         │  • Animation state       │
         │  • Threading lock        │
         │  • Lerp loop @ ~60 fps   │
         │  • Overlay queue         │
         └───────────┬──────────────┘
                     │ uses
         ┌───────────▼──────────────┐    ┌──────────────────────────┐
         │  luma device             │    │  RoboEyesFlaskAPI         │
         │  (ssd1306 / pygame)      │    │  (api/flask_api.py)       │
         └──────────────────────────┘    │  • Flask app              │
                                         │  • Daemon thread          │
         ┌──────────────────────────┐    │  • Calls RoboEyes API     │
         │  Overlays  (overlays.py) │    └──────────────────────────┘
         │  • TextOverlay           │
         │  • ScrollingTextOverlay  │
         │  • IconOverlay           │
         │  • (your custom ones)    │
         └──────────────────────────┘
```

---

## Threading model

| Thread | Owner | Responsibility |
|--------|-------|----------------|
| **Main thread** | `eyes.run()` | Animation loop + pygame event pump (required by macOS / SDL) |
| **Flask daemon thread** | `RoboEyesFlaskAPI.start()` | Handles all HTTP requests |
| *(optional)* **Pi background thread** | `eyes.start()` | Animation loop when you need non-blocking start on Pi |

### Why `run()` vs `start()`

- **macOS**: The pygame/SDL backend (used by `luma.emulator`) requires all rendering calls on the main OS thread. If you call `start()` on macOS it will crash with `NSInternalInconsistencyException`. Use `run()` — it blocks the calling thread and keeps pygame happy.
- **Raspberry Pi**: `luma.oled` has no thread restrictions. You can use `start()` for a non-blocking launch, or `run()` if your script has nothing else to do.

Always start Flask (and any other services) **before** calling `run()`.

---

## Animation loop

The loop runs at approximately 60 fps (`time.sleep(0.016)`):

```
while running:
  1. Snapshot shared state under lock (auto_mode, pending_overlay, ...)
  2. Overlay handling:
       if pending_overlay → activate it, force eyes CLOSED
       if active overlay and not expired → render overlay, continue
       if overlay just expired → restore pre-overlay emotion target
  3. Auto mode:
       if auto and interval elapsed → pick random emotion + direction
  4. Blink:
       if blink interval elapsed (or manual blink) → animate blink
  5. Lerp current_state → target_state  (per-key, speed = lerp_speed)
  6. Draw eyes (whites, pupils, eyelids, cheeks)
```

### Lerp (linear interpolation)

Every numeric key in the state (`w`, `h`, `lt_o`, ..., `px`, `py`, `ox`, `oy`) is lerped independently each frame:

```python
current[k] += (target[k] - current[k]) * lerp_speed
```

Default `lerp_speed = 0.35`. Higher values = snappier transitions. Lower = smoother / slower.

---

## Shared state

All mutable engine state lives in `self._current_state` and `self._target_state`, both protected by `self._lock` (a `threading.Lock`). Flask route handlers and the animation loop share this lock — Flask sets targets, the animation loop reads targets and writes current.

```python
# example of the lock discipline:
with self._lock:
    self._target_state.update(self._emotions["HAPPY"])
```

---

## State dict keys

Each state dict contains both emotion keys and direction keys:

| Key | Type | Description |
|-----|------|-------------|
| `w` | float | Eye width (px) |
| `h` | float | Eye height (px) |
| `lt_o`, `lt_i` | float | Left top-lid outer/inner coverage (0.0–0.93) |
| `lb_o`, `lb_i` | float | Left bottom-lid outer/inner coverage (0.0–0.93) |
| `rt_o`, `rt_i` | float | Right top-lid outer/inner coverage (0.0–0.93) |
| `rb_o`, `rb_i` | float | Right bottom-lid outer/inner coverage (0.0–0.93) |
| `cheeks` | float | Cheek blush intensity (0.0–1.0) |
| `px` | float | Pupil X offset (clamped ±8 px) |
| `py` | float | Pupil Y offset (clamped ±15 px) |
| `ox` | float | Whole-eye X offset (clamped ±10 px) |
| `oy` | float | Whole-eye Y offset (clamped ±10 px) |

---

## Eye geometry

Two eyes are drawn symmetrically:

```
left eye centre:  (oled_w/2 - gap/2 - w/2, oled_h/2)
right eye centre: (oled_w/2 + gap/2 + w/2, oled_h/2)
```

For each eye:
1. Draw white rounded-rectangle background (`w × h`)
2. Draw pupil inside (ellipse / round / square / none)
3. Draw 4 eyelid masks (black rectangles) — top-outer, top-inner, bottom-outer, bottom-inner
4. If `cheeks > 0` draw two small blush marks below each eye

---

## Device auto-detection (`eyes.py`)

```python
try:
    from luma.oled.device import ssd1306
    from luma.core.interface.serial import i2c
    device = ssd1306(i2c(port=1, address=0x3C))
except Exception as e:
    print(f"Hardware not found ({e}), falling back to emulator")
    from luma.emulator.device import pygame as pygame_device
    device = pygame_device(width=128, height=64, scale=4, mode="1")
```

No configuration file needed — it just works on both platforms.
