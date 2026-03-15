"""
RoboEyes — core animation engine.

Quick start:
    from robo_eyes import RoboEyes
    from robo_eyes.overlays import TextOverlay

    eyes = RoboEyes(device)
    eyes.start()

    eyes.set_emotion("HAPPY")
    eyes.set_look("top-right")
    eyes.trigger_overlay(TextOverlay("HI!", duration=2.0))

Extending emotions/directions:
    eyes = RoboEyes(device, extra_emotions={"SLEEPY": {...}})

Subclassing:
    class MyRobot(RoboEyes):
        EXTRA_EMOTIONS = {"EVIL": {...}}
        def __init__(self, device):
            super().__init__(device, extra_emotions=self.EXTRA_EMOTIONS)
        def do_evil_laugh(self):
            self.set_emotion("EVIL")
            self.trigger_overlay(TextOverlay("MUAHAHAHA"))
"""

import time
import threading
import random
from copy import deepcopy

from luma.core.render import canvas

from .definitions import (
    DEFAULT_EMOTIONS, DEFAULT_DIRECTIONS,
    EMOTION_KEYS, DIRECTION_KEYS,
)
from .overlays import Overlay


class RoboEyes:
    """
    Self-contained robot eye animation engine.

    All animation runs in a background daemon thread. The public API is
    fully thread-safe — call any method from Flask handlers, MQTT callbacks,
    or any other thread.

    Args:
        device:           A luma display device (ssd1306, pygame emulator, etc.)
        extra_emotions:   Dict of extra emotion definitions to merge on top of defaults.
        extra_directions: Dict of extra direction definitions to merge on top of defaults.
        lerp_speed:       Animation interpolation speed (0.0–1.0). Default 0.35.
        oled_w:           Display width in pixels. Default 128.
        oled_h:           Display height in pixels. Default 64.
    """

    PUPIL_SHAPES = ("square", "round", "ellipse", "none")

    def __init__(self, device, extra_emotions=None, extra_directions=None,
                 lerp_speed=0.35, oled_w=128, oled_h=64):
        self._device = device
        self._oled_w = oled_w
        self._oled_h = oled_h
        self._lerp_speed = lerp_speed

        # Build merged emotion/direction tables
        self._emotions = {**DEFAULT_EMOTIONS, **(extra_emotions or {})}
        self._directions = {**DEFAULT_DIRECTIONS, **(extra_directions or {})}

        # Validate extra entries have all required keys
        self._validate_definitions()

        # Animation state (all access must hold _lock)
        self._lock = threading.Lock()
        self._current_state = self._make_base_state("NORMAL")
        self._target_state = deepcopy(self._current_state)
        self._pupil_shape = "ellipse"
        self._shape_locked = False
        self._auto_mode = False

        # Overlay queue (thread-safe via _lock)
        self._pending_overlay: Overlay | None = None
        self._active_overlay: Overlay | None = None
        self._overlay_end_time: float = 0.0
        self._pre_overlay_target = None  # emotion to restore after overlay

        # Daemon thread handle
        self._thread: threading.Thread | None = None
        self._running = False

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def start(self):
        """
        Start the animation loop in a background daemon thread (non-blocking).

        Use this on Raspberry Pi (luma.oled hardware driver has no thread
        restrictions). On macOS with the pygame emulator, use run() instead
        so pygame stays on the main thread.
        """
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._animation_loop, daemon=True)
        self._thread.start()

    def run(self):
        """
        Start the animation loop on the CALLING thread (blocking).

        Required on macOS because pygame/SDL (used by the luma emulator)
        must run on the main thread. Start Flask and any other background
        services BEFORE calling this.

        Raises KeyboardInterrupt cleanly on Ctrl+C.
        """
        self._running = True
        try:
            self._animation_loop()
        finally:
            self._running = False

    def stop(self):
        """Stop the animation loop (works for both start() and run())."""
        self._running = False

    def set_emotion(self, name: str):
        """
        Transition to a named emotion.
        Disables auto mode. Raises ValueError for unknown emotions.
        """
        key = name.upper()
        if key not in self._emotions:
            raise ValueError(f"Unknown emotion '{name}'. Available: {list(self._emotions)}")
        with self._lock:
            self._auto_mode = False
            self._target_state.update(self._emotions[key])

    def set_look(self, direction):
        """
        Set the gaze direction.

        direction can be:
          - A string name: "top-left", "center", etc.
          - A dict with any of: px, py, ox, oy

        Disables auto mode.
        """
        with self._lock:
            self._auto_mode = False
            if isinstance(direction, str):
                key = direction.lower()
                if key not in self._directions:
                    raise ValueError(f"Unknown direction '{direction}'. Available: {list(self._directions)}")
                self._target_state.update(self._directions[key])
            elif isinstance(direction, dict):
                if "px" in direction:
                    self._target_state["px"] = max(-8,  min(8,  float(direction["px"])))
                if "py" in direction:
                    self._target_state["py"] = max(-15, min(15, float(direction["py"])))
                if "ox" in direction:
                    self._target_state["ox"] = max(-10, min(10, float(direction["ox"])))
                if "oy" in direction:
                    self._target_state["oy"] = max(-10, min(10, float(direction["oy"])))
            else:
                raise TypeError("direction must be a string name or a dict with px/py/ox/oy")

    def set_pupil_shape(self, shape: str):
        """
        Set pupil shape. One of: 'square', 'round', 'ellipse', 'none', 'random'.
        'random' unlocks shape so auto mode can randomise it.
        """
        s = shape.lower()
        with self._lock:
            if s == "random":
                self._shape_locked = False
            elif s in self.PUPIL_SHAPES:
                self._pupil_shape = s
                self._shape_locked = True
            else:
                raise ValueError(f"Unknown shape '{shape}'. Use: {self.PUPIL_SHAPES + ('random',)}")

    def set_auto(self, enabled: bool):
        """Enable or disable autonomous random emotion/direction cycling."""
        with self._lock:
            self._auto_mode = bool(enabled)

    def reset(self):
        """Return to NORMAL emotion, center look, disable auto mode."""
        with self._lock:
            self._auto_mode = False
            self._target_state = self._make_base_state("NORMAL")

    def trigger_overlay(self, overlay: Overlay):
        """
        Queue an overlay to display immediately.
        The eyes will close, the overlay renders for overlay.duration seconds,
        then the eyes reopen with the previous emotion.
        """
        with self._lock:
            self._pending_overlay = overlay
            self._pre_overlay_target = deepcopy(self._target_state)

    def trigger_blink(self):
        """Trigger a single manual blink."""
        with self._lock:
            self._manual_blink = True

    def get_status(self) -> dict:
        """Return a snapshot of the current engine state."""
        with self._lock:
            return {
                "target_state": deepcopy(self._target_state),
                "pupil_shape": self._pupil_shape,
                "shape_locked": self._shape_locked,
                "auto_mode": self._auto_mode,
                "available_emotions": list(self._emotions),
                "available_directions": list(self._directions),
                "available_shapes": list(self.PUPIL_SHAPES) + ["random"],
            }

    def add_emotion(self, name: str, definition: dict):
        """Dynamically add or override an emotion at runtime."""
        self._validate_emotion(name, definition)
        with self._lock:
            self._emotions[name.upper()] = definition

    def add_direction(self, name: str, definition: dict):
        """Dynamically add or override a direction at runtime."""
        self._validate_direction(name, definition)
        with self._lock:
            self._directions[name.lower()] = definition

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _make_base_state(self, emotion_name: str) -> dict:
        """Build a full state dict from an emotion, adding position keys."""
        state = deepcopy(self._emotions[emotion_name])
        state.setdefault("ox", 0.0)
        state.setdefault("oy", 0.0)
        state.setdefault("px", 0.0)
        state.setdefault("py", 0.0)
        return state

    def _validate_definitions(self):
        for name, defn in (self._emotions or {}).items():
            self._validate_emotion(name, defn)
        for name, defn in (self._directions or {}).items():
            self._validate_direction(name, defn)

    def _validate_emotion(self, name, defn):
        missing = [k for k in EMOTION_KEYS if k not in defn]
        if missing:
            raise ValueError(f"Emotion '{name}' is missing keys: {missing}")

    def _validate_direction(self, name, defn):
        missing = [k for k in DIRECTION_KEYS if k not in defn]
        if missing:
            raise ValueError(f"Direction '{name}' is missing keys: {missing}")

    # ------------------------------------------------------------------
    # Animation loop
    # ------------------------------------------------------------------

    def _animation_loop(self):
        lerp = self._lerp_speed
        last_blink = time.time()
        blink_interval = random.uniform(3.0, 6.0)
        is_blinking = False
        blink_end_time = 0.0
        blink_target = None
        last_auto_change = time.time()
        auto_change_interval = random.uniform(2.0, 5.0)
        # Manual blink flag
        self._manual_blink = False

        while self._running:
            now = time.time()

            # --- Snapshot shared state under lock ---
            with self._lock:
                auto = self._auto_mode
                shape_locked = self._shape_locked
                pending_overlay = self._pending_overlay
                self._pending_overlay = None

            # --- Overlay handling ---
            if pending_overlay is not None:
                self._active_overlay = pending_overlay
                self._overlay_end_time = now + pending_overlay.duration
                # Force eyes closed while overlay plays
                with self._lock:
                    closed = deepcopy(self._emotions.get("CLOSED", {}))
                    self._target_state.update(closed)

            if self._active_overlay is not None:
                if now < self._overlay_end_time:
                    # Render overlay instead of eyes
                    self._render_overlay(self._active_overlay)
                    time.sleep(0.016)
                    continue
                else:
                    # Overlay finished — restore previous target
                    with self._lock:
                        if self._pre_overlay_target:
                            self._target_state = self._pre_overlay_target
                            self._pre_overlay_target = None
                    self._active_overlay = None

            # --- Auto mode ---
            if auto and not is_blinking and (now - last_auto_change) > auto_change_interval:
                emo = random.choice([e for e in self._emotions if e != "CLOSED"])
                direction = random.choice(list(self._directions.values()))
                with self._lock:
                    self._target_state.update(self._emotions[emo])
                    self._target_state.update(direction)
                    if not shape_locked:
                        self._pupil_shape = random.choice(list(self.PUPIL_SHAPES))
                last_auto_change = now
                auto_change_interval = random.uniform(2.0, 5.0)

            # --- Blinking ---
            manual_blink = self._manual_blink
            self._manual_blink = False

            if not is_blinking and (manual_blink or (now - last_blink) > blink_interval):
                is_blinking = True
                blink_end_time = now + 0.35
                with self._lock:
                    blink_target = deepcopy(self._target_state)
                blink_target.update({
                    "lt_o": 0.93, "lt_i": 0.93, "lb_o": 0.93, "lb_i": 0.93,
                    "rt_i": 0.93, "rt_o": 0.93, "rb_i": 0.93, "rb_o": 0.93,
                })
                active_target = blink_target
            elif is_blinking and now > blink_end_time:
                is_blinking, last_blink = False, now
                blink_interval = random.uniform(3.0, 6.0)
                with self._lock:
                    active_target = deepcopy(self._target_state)
            elif is_blinking:
                active_target = blink_target
            else:
                with self._lock:
                    active_target = deepcopy(self._target_state)

            # --- Interpolate ---
            for key in self._current_state:
                if key in active_target:
                    self._current_state[key] += (
                        active_target[key] - self._current_state[key]
                    ) * lerp

            # --- Render eyes ---
            with self._lock:
                shape = self._pupil_shape
            self._draw_eyes(self._current_state, shape)
            time.sleep(0.016)

    def _render_overlay(self, overlay: Overlay):
        with canvas(self._device) as draw:
            overlay.render(draw, self._oled_w, self._oled_h)

    def _draw_eyes(self, state: dict, pupil_shape: str):
        w_half = self._oled_w // 2
        h_half = self._oled_h // 2
        center_x = w_half + int(state.get("ox", 0))
        center_y = h_half + int(state.get("oy", 0))

        spacing = 22
        w, h = state["w"], state["h"]
        lx = center_x - spacing
        rx = center_x + spacing
        lx_left,  lx_right  = lx - w // 2 - 2, lx + w // 2 + 2
        rx_left,  rx_right  = rx - w // 2 - 2, rx + w // 2 + 2

        y_top    = center_y - h // 2
        y_bottom = center_y + h // 2
        max_drop = h / 2

        px = int(state.get("px", 0))
        py = int(state.get("py", 0))

        with canvas(self._device) as draw:
            # 1. Base eye whites
            draw.rounded_rectangle((lx - w//2, y_top, lx + w//2, y_bottom), radius=8, fill="white")
            draw.rounded_rectangle((rx - w//2, y_top, rx + w//2, y_bottom), radius=8, fill="white")

            # 2. Pupils
            if pupil_shape == "square":
                pw, ph = 10, 10
                draw.rectangle((lx - pw//2 + px, center_y - ph//2 + py,
                                 lx + pw//2 + px, center_y + ph//2 + py), fill="black")
                draw.rectangle((rx - pw//2 + px, center_y - ph//2 + py,
                                 rx + pw//2 + px, center_y + ph//2 + py), fill="black")
            elif pupil_shape == "round":
                pw, ph = 12, 12
                draw.ellipse((lx - pw//2 + px, center_y - ph//2 + py,
                               lx + pw//2 + px, center_y + ph//2 + py), fill="black")
                draw.ellipse((rx - pw//2 + px, center_y - ph//2 + py,
                               rx + pw//2 + px, center_y + ph//2 + py), fill="black")
            elif pupil_shape == "ellipse":
                pw, ph = 8, 18
                draw.ellipse((lx - pw//2 + px, center_y - ph//2 + py,
                               lx + pw//2 + px, center_y + ph//2 + py), fill="black")
                draw.ellipse((rx - pw//2 + px, center_y - ph//2 + py,
                               rx + pw//2 + px, center_y + ph//2 + py), fill="black")
            # "none" → no pupils drawn

            # 3. Eyelids (black polygons covering top/bottom of eye whites)
            draw.polygon([(lx_left, 0), (lx_right, 0),
                           (lx_right, y_top + max_drop * state["lt_i"]),
                           (lx_left,  y_top + max_drop * state["lt_o"])], fill="black")
            draw.polygon([(rx_left, 0), (rx_right, 0),
                           (rx_right, y_top + max_drop * state["rt_o"]),
                           (rx_left,  y_top + max_drop * state["rt_i"])], fill="black")
            draw.polygon([(lx_left, self._oled_h), (lx_right, self._oled_h),
                           (lx_right, y_bottom - max_drop * state["lb_i"]),
                           (lx_left,  y_bottom - max_drop * state["lb_o"])], fill="black")
            draw.polygon([(rx_left, self._oled_h), (rx_right, self._oled_h),
                           (rx_right, y_bottom - max_drop * state["rb_o"]),
                           (rx_left,  y_bottom - max_drop * state["rb_i"])], fill="black")

            # 4. Cheek blush marks (used by HAPPY etc.)
            cheek = state.get("cheeks", 0.0)
            if cheek > 0.05:
                cw = int(8 * cheek)
                ch = int(3 * cheek)
                cy_cheek = y_bottom + 5
                draw.ellipse((lx - cw, cy_cheek - ch, lx + cw, cy_cheek + ch), fill="white")
                draw.ellipse((rx - cw, cy_cheek - ch, rx + cw, cy_cheek + ch), fill="white")
