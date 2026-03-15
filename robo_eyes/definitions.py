"""
Default emotion and direction definitions for RoboEyes.

Users can pass custom dicts to RoboEyes(extra_emotions={...}) to extend
or override these without modifying this file.

Emotion keys:
  w, h          — eye width and height in pixels
  lt_o, lt_i    — left eye top-lid outer/inner coverage (0.0–1.0)
  lb_o, lb_i    — left eye bottom-lid outer/inner coverage (0.0–1.0)
  rt_o, rt_i    — right eye top-lid outer/inner coverage (0.0–1.0)
  rb_o, rb_i    — right eye bottom-lid outer/inner coverage (0.0–1.0)
  cheeks        — cheek blush intensity (0.0–1.0), drawn below each eye

Direction keys:
  px, py        — pupil offset (pixels)
  ox, oy        — whole-eye offset (pixels)
"""

DEFAULT_EMOTIONS = {
    "NORMAL":    {"w": 28, "h": 40, "lt_o": 0.0, "lt_i": 0.0, "lb_o": 0.0, "lb_i": 0.0,
                  "rt_i": 0.0, "rt_o": 0.0, "rb_i": 0.0, "rb_o": 0.0, "cheeks": 0.0},
    "HAPPY":     {"w": 32, "h": 44, "lt_o": 0.0, "lt_i": 0.0, "lb_o": 0.82, "lb_i": 0.82,
                  "rt_i": 0.0, "rt_o": 0.0, "rb_i": 0.82, "rb_o": 0.82, "cheeks": 1.0},
    "ANGRY":     {"w": 28, "h": 40, "lt_o": 0.0, "lt_i": 0.6, "lb_o": 0.0, "lb_i": 0.0,
                  "rt_i": 0.6, "rt_o": 0.0, "rb_i": 0.0, "rb_o": 0.0, "cheeks": 0.0},
    "SAD":       {"w": 28, "h": 40, "lt_o": 0.5, "lt_i": 0.0, "lb_o": 0.0, "lb_i": 0.0,
                  "rt_i": 0.0, "rt_o": 0.5, "rb_i": 0.0, "rb_o": 0.0, "cheeks": 0.0},
    "SQUINTING": {"w": 28, "h": 40, "lt_o": 0.55, "lt_i": 0.55, "lb_o": 0.55, "lb_i": 0.55,
                  "rt_i": 0.55, "rt_o": 0.55, "rb_i": 0.55, "rb_o": 0.55, "cheeks": 0.0},
    "SURPRISED": {"w": 34, "h": 46, "lt_o": 0.0, "lt_i": 0.0, "lb_o": 0.0, "lb_i": 0.0,
                  "rt_i": 0.0, "rt_o": 0.0, "rb_i": 0.0, "rb_o": 0.0, "cheeks": 0.0},
    "CONFUSED":  {"w": 28, "h": 40, "lt_o": 0.0, "lt_i": 0.6, "lb_o": 0.0, "lb_i": 0.0,
                  "rt_i": 0.0, "rt_o": 0.4, "rb_i": 0.0, "rb_o": 0.0, "cheeks": 0.0},
    "CLOSED":    {"w": 28, "h": 40, "lt_o": 0.93, "lt_i": 0.93, "lb_o": 0.93, "lb_i": 0.93,
                  "rt_i": 0.93, "rt_o": 0.93, "rb_i": 0.93, "rb_o": 0.93, "cheeks": 0.0},
    "WINK_LEFT": {"w": 28, "h": 40, "lt_o": 0.93, "lt_i": 0.93, "lb_o": 0.93, "lb_i": 0.93,
                  "rt_i": 0.0, "rt_o": 0.0, "rb_i": 0.0, "rb_o": 0.0, "cheeks": 0.0},
    "WINK_RIGHT":{"w": 28, "h": 40, "lt_o": 0.0, "lt_i": 0.0, "lb_o": 0.0, "lb_i": 0.0,
                  "rt_i": 0.93, "rt_o": 0.93, "rb_i": 0.93, "rb_o": 0.93, "cheeks": 0.0},
}

DEFAULT_DIRECTIONS = {
    "center":       {"px": 0,  "py": 0,  "ox": 0,  "oy": 0},
    "up":           {"px": 0,  "py": -8, "ox": 0,  "oy": -4},
    "top":          {"px": 0,  "py": -8, "ox": 0,  "oy": -4},
    "down":         {"px": 0,  "py": 8,  "ox": 0,  "oy": 4},
    "bottom":       {"px": 0,  "py": 8,  "ox": 0,  "oy": 4},
    "left":         {"px": -6, "py": 0,  "ox": -5, "oy": 0},
    "right":        {"px": 6,  "py": 0,  "ox": 5,  "oy": 0},
    "top-left":     {"px": -6, "py": -8, "ox": -4, "oy": -4},
    "up-left":      {"px": -6, "py": -8, "ox": -4, "oy": -4},
    "top-right":    {"px": 6,  "py": -8, "ox": 4,  "oy": -4},
    "up-right":     {"px": 6,  "py": -8, "ox": 4,  "oy": -4},
    "bottom-left":  {"px": -6, "py": 8,  "ox": -4, "oy": 4},
    "down-left":    {"px": -6, "py": 8,  "ox": -4, "oy": 4},
    "bottom-right": {"px": 6,  "py": 8,  "ox": 4,  "oy": 4},
    "down-right":   {"px": 6,  "py": 8,  "ox": 4,  "oy": 4},
}

# Keys that must exist in every emotion dict (used for lerp safety)
EMOTION_KEYS = list(DEFAULT_EMOTIONS["NORMAL"].keys())
# Keys that must exist in every direction dict
DIRECTION_KEYS = list(DEFAULT_DIRECTIONS["center"].keys())
