# REST API Reference

The Flask API runs by default on `http://0.0.0.0:5009`. All responses are JSON. All endpoints are safe to call concurrently from any number of clients.

---

## GET endpoints (quick control)

### `GET /emotion/<name>`

Set the active emotion. Disables auto mode.

```bash
curl http://localhost:5009/emotion/HAPPY
curl http://localhost:5009/emotion/angry    # case-insensitive
```

**Response:**
```json
{ "status": "success", "emotion": "HAPPY" }
```

**Error (unknown emotion):** `404`
```json
{ "status": "error", "message": "Unknown emotion 'FOO'. Available: [...]" }
```

---

### `GET /look/<direction>`

Set gaze direction. Disables auto mode.

```bash
curl http://localhost:5009/look/top-right
curl http://localhost:5009/look/center
```

Available: `center`, `up`, `down`, `left`, `right`, `top-left`, `top-right`, `bottom-left`, `bottom-right` (and aliases `up-left`, `up-right`, etc.)

**Response:**
```json
{ "status": "success", "look": "top-right" }
```

---

### `GET /look/<px>/<py>`

Set pupil position directly in pixels.

```bash
curl http://localhost:5009/look/5/-3
```

Clamped to `px ∈ [-8, 8]`, `py ∈ [-15, 15]`.

**Response:**
```json
{ "status": "success", "pupil": "5, -3" }
```

---

### `GET /shape/<shape>`

Set pupil shape.

```bash
curl http://localhost:5009/shape/round
curl http://localhost:5009/shape/random   # auto-vary shape in auto mode
```

Available: `ellipse`, `round`, `square`, `none`, `random`

**Response:**
```json
{ "status": "success", "shape": "round" }
```

---

### `GET /mode/auto`

Enable autonomous random mode — eyes cycle through emotions and directions automatically.

```bash
curl http://localhost:5009/mode/auto
```

---

### `GET /mode/manual`

Disable auto mode (return to manual control).

```bash
curl http://localhost:5009/mode/manual
```

---

### `GET /blink`

Trigger a single manual blink.

```bash
curl http://localhost:5009/blink
```

**Response:**
```json
{ "status": "success", "message": "Blink triggered." }
```

---

### `GET /reset`

Return to `NORMAL` emotion, center look, disable auto mode.

```bash
curl http://localhost:5009/reset
```

**Response:**
```json
{ "status": "success", "message": "Reset to NORMAL." }
```

---

### `GET /overlay/text/<message>`

Display a text overlay. The message is URL-decoded automatically.

```bash
# Short message, auto-duration
curl http://localhost:5009/overlay/text/HELLO

# Long message — auto word-wraps
curl "http://localhost:5009/overlay/text/Hello%20Sachinthra,%20great%20day!"

# Left-aligned, 5 s duration
curl "http://localhost:5009/overlay/text/System%20ready?align=left&duration=5"

# Disable word-wrap
curl "http://localhost:5009/overlay/text/OK?wrap=false"
```

**Query parameters:**

| Param | Default | Description |
|-------|---------|-------------|
| `duration` | auto | Float (seconds). Omit for auto-calculated duration based on line count. |
| `align` | `center` | `center` or `left` |
| `wrap` | `true` | `false` to disable word-wrap (text clips at edge) |

**Response:**
```json
{ "status": "success", "overlay": "Hello Sachinthra, great day!", "duration": "auto" }
```

---

### `GET /status`

Return a full snapshot of the current engine state.

```bash
curl http://localhost:5009/status
```

**Response:**
```json
{
  "target_state": {
    "w": 28.0, "h": 40.0,
    "lt_o": 0.0, "lt_i": 0.0,
    "lb_o": 0.0, "lb_i": 0.0,
    "rt_o": 0.0, "rt_i": 0.0,
    "rb_o": 0.0, "rb_i": 0.0,
    "cheeks": 0.0,
    "px": 0.0, "py": 0.0,
    "ox": 0.0, "oy": 0.0
  },
  "pupil_shape": "ellipse",
  "shape_locked": false,
  "auto_mode": false,
  "available_emotions": ["NORMAL", "HAPPY", "ANGRY", "SAD", "SQUINTING",
                          "SURPRISED", "CONFUSED", "CLOSED", "WINK_LEFT", "WINK_RIGHT"],
  "available_directions": ["center", "up", "down", "left", "right",
                            "top-left", "top-right", "bottom-left", "bottom-right"],
  "available_shapes": ["square", "round", "ellipse", "none", "random"]
}
```

---

## POST `/api/robot` — combined control

Send multiple commands in one request. All fields are optional.

```bash
curl -X POST http://localhost:5009/api/robot \
  -H "Content-Type: application/json" \
  -d '{"emotion": "HAPPY", "look": "top-right", "shape": "round"}'
```

### Request body fields

| Field | Type | Description |
|-------|------|-------------|
| `emotion` | `string` | Emotion name (case-insensitive). |
| `look` | `string` | Direction name. |
| `look` | `object` | `{"px": 5, "py": -2, "ox": 3, "oy": 0}` — direct coord override. Any subset of keys. |
| `shape` | `string` | Pupil shape. |
| `auto` | `boolean` | `true` enables auto mode. `false` disables. |
| `overlay` | `object` | See overlay object below. |

### `overlay` object fields

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `text` | `string` | required | The message to display. |
| `duration` | `float` | auto | Seconds. Omit for auto-calculated. |
| `align` | `string` | `"center"` | `"center"` or `"left"`. |
| `wrap` | `bool` | `true` | `false` disables word-wrap. |

### Examples

```bash
# Emotion + direction
curl -X POST http://localhost:5009/api/robot \
  -H "Content-Type: application/json" \
  -d '{"emotion": "SAD", "look": "bottom-right"}'

# Overlay with custom alignment
curl -X POST http://localhost:5009/api/robot \
  -H "Content-Type: application/json" \
  -d '{"emotion": "HAPPY", "overlay": {"text": "GOAL!", "duration": 3.0, "align": "center"}}'

# Long overlay — auto word-wrap, auto duration
curl -X POST http://localhost:5009/api/robot \
  -H "Content-Type: application/json" \
  -d '{"overlay": {"text": "Hello Sachinthra, this is a great day. Have a party!"}}'

# Enable auto mode
curl -X POST http://localhost:5009/api/robot \
  -H "Content-Type: application/json" \
  -d '{"auto": true}'

# Custom pupil position
curl -X POST http://localhost:5009/api/robot \
  -H "Content-Type: application/json" \
  -d '{"look": {"px": 5, "py": -2, "ox": 8}}'
```

### Response

```json
{
  "status": "success",
  "state": { ... },
  "auto_mode": false
}
```

Error responses include `"status": "error"` and `"message"` with HTTP `400`.

---

## Error handling

All endpoints return structured errors:

```json
{ "status": "error", "message": "Unknown emotion 'FOO'. Available: [...]" }
```

HTTP status codes:
- `200` — success
- `400` — invalid parameters (POST body validation)
- `404` — unknown resource name (emotion, direction, shape)
