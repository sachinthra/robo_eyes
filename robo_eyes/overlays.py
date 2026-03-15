"""
Overlay system for RoboEyes.

Overlays are full-screen takeovers that interrupt the eye animation,
display something (text, icon, custom drawing), then return control.

Usage:
    eyes.trigger_overlay(TextOverlay("HELLO!", duration=2.0))
    eyes.trigger_overlay(IconOverlay("/path/to/icon.bmp", duration=3.0))

Subclassing:
    class MyOverlay(Overlay):
        duration = 1.5
        def render(self, draw, w, h):
            draw.rectangle((0, 0, w, h), fill="black")
            draw.text((w//2, h//2), "CUSTOM", fill="white", anchor="mm")
"""

from PIL import ImageFont


class Overlay:
    """
    Base class for all overlays. Subclass and implement render().
    The eyes will close, show your overlay for `duration` seconds,
    then reopen with the previous emotion.
    """
    duration: float = 2.0

    def render(self, draw, oled_w: int, oled_h: int) -> None:
        raise NotImplementedError("Subclasses must implement render(draw, oled_w, oled_h)")


class TextOverlay(Overlay):
    """
    Displays a text message on the OLED with automatic word-wrapping.

    Short messages are centred on one line (same as before).
    Long messages are word-wrapped across multiple lines and the display
    duration auto-scales with content unless explicitly set.

    Args:
        text:         The string to display. Use \\n for explicit line breaks.
        duration:     Seconds to show. ``None`` = auto (1.0 + 0.6 s per line, min 1.5 s).
        font:         Optional PIL ImageFont. Defaults to built-in small font.
        wrap:         Auto word-wrap to fit the display width. Default ``True``.
        align:        ``'center'`` or ``'left'``. Default ``'center'``.
        line_spacing: Extra pixels between lines. Default 2.
        padding:      Horizontal margin in pixels. Default 4.
    """

    def __init__(
        self,
        text: str,
        duration: float | None = None,
        font=None,
        wrap: bool = True,
        align: str = "center",
        line_spacing: int = 2,
        padding: int = 4,
    ):
        self.text = text
        self._font = font or ImageFont.load_default()
        self.wrap = wrap
        self.align = align
        self.line_spacing = line_spacing
        self.padding = padding

        # Pre-compute lines against standard 128 px display for auto-duration
        lines = self._compute_lines(text, 128, padding)
        self.duration = max(1.5, 1.0 + 0.6 * len(lines)) if duration is None else duration

    # ------------------------------------------------------------------

    def _text_width(self, s: str) -> int:
        """Return pixel width of string *s* using the current font."""
        try:
            return int(self._font.getlength(s))
        except AttributeError:
            pass
        try:
            bb = self._font.getbbox(s)
            return bb[2] - bb[0]
        except AttributeError:
            return len(s) * 6  # ~6 px/char fallback for old bitmap fonts

    def _compute_lines(self, text: str, display_w: int, padding: int) -> list[str]:
        """Word-wrap *text* to fit within *display_w* minus *padding* on each side."""
        if not self.wrap:
            return text.splitlines() or [text]

        max_w = display_w - 2 * padding
        result: list[str] = []

        for paragraph in (text.splitlines() or [text]):
            words = paragraph.split()
            if not words:
                result.append("")
                continue
            current = ""
            for word in words:
                candidate = f"{current} {word}".strip()
                if self._text_width(candidate) <= max_w:
                    current = candidate
                else:
                    if current:
                        result.append(current)
                    current = word
            if current:
                result.append(current)

        return result or [text]

    def render(self, draw, oled_w: int, oled_h: int) -> None:
        draw.rectangle((0, 0, oled_w, oled_h), fill="black")

        lines = self._compute_lines(self.text, oled_w, self.padding)

        try:
            bb = self._font.getbbox("Ag")
            line_h = (bb[3] - bb[1]) + self.line_spacing
        except AttributeError:
            line_h = 8 + self.line_spacing

        total_h = line_h * len(lines)
        y = (oled_h - total_h) // 2

        for line in lines:
            if self.align == "center":
                draw.text((oled_w // 2, y), line, fill="white",
                          font=self._font, anchor="mt")
            else:
                draw.text((self.padding, y), line, fill="white",
                          font=self._font, anchor="lt")
            y += line_h


class IconOverlay(Overlay):
    """
    Displays a 1-bit BMP/PNG icon centred on the OLED.

    The image will be resized to fit within the display while preserving
    aspect ratio. Use small (<=64px) pre-designed pixel art for best results.

    Args:
        image_path: Absolute or relative path to the image file.
        duration:   How long (seconds) to show it. Default 2.0.
    """
    def __init__(self, image_path: str, duration: float = 2.0):
        from PIL import Image
        self.duration = duration
        img = Image.open(image_path).convert("1")
        img.thumbnail((128, 64))
        self._image = img

    def render(self, draw, oled_w: int, oled_h: int) -> None:
        draw.rectangle((0, 0, oled_w, oled_h), fill="black")
        iw, ih = self._image.size
        x = (oled_w - iw) // 2
        y = (oled_h - ih) // 2
        draw._image.paste(self._image, (x, y))


class ScrollingTextOverlay(Overlay):
    """
    Scrolls a text message horizontally across the display.

    Args:
        text:     The string to scroll.
        duration: Total scroll duration in seconds.
        font:     Optional PIL ImageFont.
    """
    def __init__(self, text: str, duration: float | None = None, font=None):
        self.text = text
        self._font = font or ImageFont.load_default()
        self._start_time = None
        # Auto-duration: comfortable 60 px/s scroll speed
        if duration is None:
            try:
                text_w = int(self._font.getlength(text))
            except AttributeError:
                text_w = len(text) * 6
            self.duration = max(3.0, (128 + text_w) / 60)
        else:
            self.duration = duration

    def render(self, draw, oled_w: int, oled_h: int) -> None:
        import time
        if self._start_time is None:
            self._start_time = time.time()

        elapsed = time.time() - self._start_time
        progress = min(elapsed / self.duration, 1.0)

        bbox = self._font.getbbox(self.text)
        text_w = bbox[2] - bbox[0]
        total_travel = oled_w + text_w
        x = int(oled_w - progress * total_travel)
        y = oled_h // 2

        draw.rectangle((0, 0, oled_w, oled_h), fill="black")
        draw.text((x, y), self.text, fill="white", font=self._font, anchor="lm")
