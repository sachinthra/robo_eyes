"""
robo_eyes — OLED robot eyes animation library.

Public surface:
    RoboEyes          — the core animation engine
    Overlay           — base class for custom overlays
    TextOverlay       — display a text message
    IconOverlay       — display a 1-bit image
    ScrollingTextOverlay — scroll text across the display
    RoboEyesFlaskAPI  — optional Flask REST API wrapper

Typical usage:
    from robo_eyes import RoboEyes
    from robo_eyes.overlays import TextOverlay
    from robo_eyes.api.flask_api import RoboEyesFlaskAPI
"""

from .engine import RoboEyes
from .overlays import Overlay, TextOverlay, IconOverlay, ScrollingTextOverlay

__all__ = [
    "RoboEyes",
    "Overlay",
    "TextOverlay",
    "IconOverlay",
    "ScrollingTextOverlay",
]
