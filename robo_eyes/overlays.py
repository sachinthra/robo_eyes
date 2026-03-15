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
    Displays a centered text message on the OLED.

    Args:
        text:     The string to display.
        duration: How long (seconds) to show it. Default 2.0.
        font:     Optional PIL ImageFont. Defaults to built-in small font.
    """
    def __init__(self, text: str, duration: float = 2.0, font=None):
        self.text = text
        self.duration = duration
        self._font = font or ImageFont.load_default()

    def render(self, draw, oled_w: int, oled_h: int) -> None:
        draw.rectangle((0, 0, oled_w, oled_h), fill="black")
        draw.text((oled_w // 2, oled_h // 2), self.text,
                  fill="white", font=self._font, anchor="mm")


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
    def __init__(self, text: str, duration: float = 4.0, font=None):
        self.text = text
        self.duration = duration
        self._font = font or ImageFont.load_default()
        self._start_time = None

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
