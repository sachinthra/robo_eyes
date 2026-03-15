# Overlay System

Overlays are full-screen interrupts. When triggered:

1. The eyes animate to `CLOSED`
2. Your overlay renders for `duration` seconds
3. The eyes reopen and resume the emotion that was active before

---

## Built-in overlay types

### `TextOverlay`

Displays one or more lines of text. Supports **auto word-wrap**, text alignment, and auto-calculated display duration.

```python
from robo_eyes.overlays import TextOverlay

# Simplest use — centered, auto-duration, auto-wrapped
eyes.trigger_overlay(TextOverlay("Hello world!"))

# Long message — auto word-wraps to multiple lines
eyes.trigger_overlay(TextOverlay(
    "Hello Sachinthra, this is a great day. Have a party!",
))

# Left-aligned, fixed duration
eyes.trigger_overlay(TextOverlay(
    "System ready.",
    align="left",
    duration=3.0,
))

# Explicit line breaks
eyes.trigger_overlay(TextOverlay("Line 1\nLine 2\nLine 3"))
```

**Constructor parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `text` | `str` | required | The message. Use `\n` for explicit line breaks. |
| `duration` | `float \| None` | `None` | Seconds to display. `None` = auto-calculated: `max(1.5, 1.0 + 0.6 × lines)`. |
| `font` | `PIL.ImageFont` | built-in | Custom Pillow font (see [Custom fonts](#custom-fonts)). |
| `wrap` | `bool` | `True` | Auto word-wrap to fit display width. |
| `align` | `str` | `"center"` | `"center"` or `"left"`. |
| `line_spacing` | `int` | `2` | Extra pixels between lines. |
| `padding` | `int` | `4` | Horizontal margin in pixels (affects wrap width). |

**Auto-duration table:**

| Lines | Auto duration |
|-------|--------------|
| 1 | 1.6 s |
| 2 | 2.2 s |
| 3 | 2.8 s |
| 4 | 3.4 s |

---

### `ScrollingTextOverlay`

Scrolls text horizontally right-to-left across the full display width. Ideal for long messages that would need too many wrapped lines.

```python
from robo_eyes.overlays import ScrollingTextOverlay

# Auto-duration (scales at 60 px/s, minimum 3.0 s)
eyes.trigger_overlay(ScrollingTextOverlay(
    "Today's weather: sunny and warm, 24°C. Enjoy your day!"
))

# Fixed duration
eyes.trigger_overlay(ScrollingTextOverlay("System update complete.", duration=5.0))
```

**Constructor parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `text` | `str` | required | The message to scroll. |
| `duration` | `float \| None` | `None` | Seconds. `None` = auto: `max(3.0, (128 + text_width) / 60)`. |
| `font` | `PIL.ImageFont` | built-in | Custom Pillow font. |

---

### `IconOverlay`

Displays a 1-bit BMP or PNG image centred on the display.

```python
from robo_eyes.overlays import IconOverlay

eyes.trigger_overlay(IconOverlay("/path/to/icon.bmp", duration=2.0))
```

**Constructor parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `image_path` | `str` | required | Path to a 1-bit BMP or PNG file. |
| `duration` | `float` | `2.0` | Seconds to show. |

The image is resized to fit within 128×64 while preserving aspect ratio. Design icons at ≤64 px for the sharpest result on a 128×64 OLED.

---

## Triggering overlays via REST API

### GET `/overlay/text/<message>`

```bash
# Short message, auto-duration
curl http://localhost:5009/overlay/text/HELLO

# Long message, left-aligned, 5 s
curl "http://localhost:5009/overlay/text/Hello%20Sachinthra?align=left&duration=5"

# Disable wrap
curl "http://localhost:5009/overlay/text/OK?wrap=false"
```

Query parameters:

| Param | Default | Values |
|-------|---------|--------|
| `duration` | auto | Float (seconds) |
| `align` | `center` | `center`, `left` |
| `wrap` | `true` | `true`, `false` |

### POST `/api/robot` — overlay field

```json
{
  "overlay": {
    "text": "Hello!",
    "duration": 3.0,
    "align": "left",
    "wrap": true
  }
}
```

`duration` is optional — omit it for auto-calculated duration.

---

## Writing a custom overlay

Subclass `Overlay` and implement `render()`. The `draw` argument is a Pillow `ImageDraw` object.

```python
from robo_eyes.overlays import Overlay

class CountdownOverlay(Overlay):
    """Shows a 3-2-1 countdown."""
    duration = 3.0

    def __init__(self):
        self._start_time = None

    def render(self, draw, oled_w: int, oled_h: int) -> None:
        import time
        if self._start_time is None:
            self._start_time = time.time()

        elapsed = time.time() - self._start_time
        number = max(1, 3 - int(elapsed))

        draw.rectangle((0, 0, oled_w, oled_h), fill="black")
        draw.text(
            (oled_w // 2, oled_h // 2),
            str(number),
            fill="white",
            anchor="mm",
        )
```

```python
eyes.trigger_overlay(CountdownOverlay())
```

**`Overlay` base class:**

```python
class Overlay:
    duration: float = 2.0

    def render(self, draw, oled_w: int, oled_h: int) -> None:
        """Called every frame while the overlay is active."""
        raise NotImplementedError
```

The `render()` method is called every ~16 ms (60 fps) for the full `duration`. The overlay is responsible for drawing the entire screen (clear the background first with `draw.rectangle`).

---

## Custom fonts

Pass any Pillow `ImageFont` to `TextOverlay` or `ScrollingTextOverlay`:

```python
from PIL import ImageFont
from robo_eyes.overlays import TextOverlay

# TrueType font (needs a .ttf file)
font = ImageFont.truetype("/path/to/font.ttf", size=10)
eyes.trigger_overlay(TextOverlay("Hello!", font=font))

# Bitmap font bundled with Pillow
font = ImageFont.load_default()   # 8×8 px, ~16 chars wide

# For OLED (128×64), sizes 8–12 px work best with TrueType
```

> **Tip:** The built-in default font is 8 px tall and fits ~21 characters per line on a 128 px display. A 10 px TrueType fits ~16–18 characters depending on the typeface.

---

## Overlay queue behaviour

Only one overlay is active at a time. If you call `trigger_overlay()` while another overlay is running, the new overlay replaces it — the previous one's remaining time is discarded. The pre-overlay emotion is always the one captured at the moment `trigger_overlay()` is first called.
