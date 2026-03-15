# Emotions & Directions

---

## Built-in emotions

| Name | Description | Visual notes |
|------|-------------|--------------|
| `NORMAL` | Neutral open eyes | Baseline |
| `HAPPY` | Bottom lids raised, cheeks shown | `lb/rb = 0.82`, `cheeks = 1.0` |
| `ANGRY` | Inner top lids lowered, furrowed brow look | `lt_i / rt_i = 0.6` |
| `SAD` | Outer top lids drooped | `lt_o / rt_o = 0.5` |
| `SQUINTING` | All lids half-closed — horizontal slit | All lids `= 0.55` |
| `SURPRISED` | Wider, taller eyes, fully open | `w=34, h=46` |
| `CONFUSED` | Asymmetric — left inner down, right outer up | `lt_i=0.6`, `rt_o=0.4` |
| `CLOSED` | Both eyes closed (thin visible slit) | All lids `= 0.93` |
| `WINK_LEFT` | Left eye closed, right open | Left lids `= 0.93` |
| `WINK_RIGHT` | Right eye closed, left open | Right lids `= 0.93` |

---

## Built-in directions

| Name | Aliases | Notes |
|------|---------|-------|
| `center` | — | Pupils centred |
| `up` | `top` | |
| `down` | `bottom` | |
| `left` | — | |
| `right` | — | |
| `top-left` | `up-left` | |
| `top-right` | `up-right` | |
| `bottom-left` | `down-left` | |
| `bottom-right` | `down-right` | |

---

## Emotion key reference

Every emotion is a flat dict with these keys:

| Key | Type | Range | Description |
|-----|------|-------|-------------|
| `w` | float | pixels | Eye rectangle width |
| `h` | float | pixels | Eye rectangle height |
| `lt_o` | float | 0.0 – 0.93 | Left eye **top** lid, **outer** edge coverage |
| `lt_i` | float | 0.0 – 0.93 | Left eye **top** lid, **inner** edge coverage |
| `lb_o` | float | 0.0 – 0.93 | Left eye **bottom** lid, **outer** edge coverage |
| `lb_i` | float | 0.0 – 0.93 | Left eye **bottom** lid, **inner** edge coverage |
| `rt_o` | float | 0.0 – 0.93 | Right eye **top** lid, **outer** edge coverage |
| `rt_i` | float | 0.0 – 0.93 | Right eye **top** lid, **inner** edge coverage |
| `rb_o` | float | 0.0 – 0.93 | Right eye **bottom** lid, **outer** edge coverage |
| `rb_i` | float | 0.0 – 0.93 | Right eye **bottom** lid, **inner** edge coverage |
| `cheeks` | float | 0.0 – 1.0 | Cheek blush intensity |

**Lid coverage semantics:**  
`0.0` = lid fully open (not visible). `0.93` = lid fully closed (tiny white slit still visible). Values in between produce partial coverage across the outer/inner edge. The outer and inner values can differ to create angled/slanted lids, which is what makes ANGRY, SAD, and CONFUSED look distinct from each other.

**Outer vs inner:**  
"Outer" = the side closer to the edge of the face. "Inner" = the side closer to the nose / centre. Raising only the inner top lid (ANGRY) creates a furrowed inward slant. Raising only the outer top lid (SAD) droops the outside.

---

## Direction key reference

| Key | Range | Description |
|-----|-------|-------------|
| `px` | ±8 px | Pupil horizontal offset |
| `py` | ±15 px | Pupil vertical offset |
| `ox` | ±10 px | Whole eye horizontal shift |
| `oy` | ±10 px | Whole eye vertical shift |

---

## Adding custom emotions at runtime

### Via constructor

```python
eyes = RoboEyes(device, extra_emotions={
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
})
```

### Dynamically at runtime

```python
eyes.add_emotion("SCARED", {
    "w": 36, "h": 48,
    "lt_o": 0.0, "lt_i": 0.0, "lb_o": 0.0, "lb_i": 0.0,
    "rt_o": 0.0, "rt_i": 0.0, "rb_o": 0.0, "rb_i": 0.0,
    "cheeks": 0.0,
})
eyes.set_emotion("SCARED")
```

Both validate that all required keys are present and raise `ValueError` if any are missing.

---

## Adding custom directions

### Via constructor

```python
eyes = RoboEyes(device, extra_directions={
    "far-left":  {"px": -12, "py": 0, "ox": -8, "oy": 0},
    "far-right": {"px": 12,  "py": 0, "ox": 8,  "oy": 0},
})
```

### Dynamically

```python
eyes.add_direction("cross-eyed", {"px": 4, "py": 2, "ox": 0, "oy": 0})
```

---

## Designing new emotions — tips

- Start from `NORMAL` (`w=28, h=40`, all lids `0.0`) and adjust 1–2 keys at a time.
- Use the emulator (laptop) to iterate quickly — changes take effect immediately via the REST API.
- Lid values above `~0.6` start to look very closed. `0.3–0.5` gives subtle angles.
- Making the eyes bigger (`w=34+, h=46+`) combined with all-zero lids reads as surprise/alert.
- Asymmetric lids (different left/right values) create interesting character expressions.
- The `cheeks` key draws small rounded marks below each eye — values `0.5–1.0` are noticeable.

```bash
# Fast iteration cycle — set emotion via curl while emulator is running
curl http://localhost:5009/emotion/HAPPY
curl http://localhost:5009/emotion/ANGRY

# Then add a new emotion at runtime:
curl -X POST http://localhost:5009/api/robot \
  -H "Content-Type: application/json" \
  -d '{"emotion": "NORMAL"}'
```
