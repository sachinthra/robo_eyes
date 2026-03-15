import time
import threading
import random
from copy import deepcopy
from flask import Flask, jsonify, request
from luma.core.render import canvas

# --- SETUP: DETECT ENVIRONMENT ---
try:
    from luma.oled.device import ssd1306
    from luma.core.interface.serial import i2c
    device = ssd1306(i2c(port=1, address=0x3C))
    print("Running on Raspberry Pi")
except Exception as e:
    print(f"Hardware init failed ({e}), falling back to emulator.")
    from luma.emulator.device import pygame
    device = pygame(width=128, height=64, mode="1")
    print("Running on Laptop")

app = Flask(__name__)

# --- DEFINITIONS ---
EMOTIONS = {
    "NORMAL":    {"w": 28, "h": 40, "lt_o": 0.0, "lt_i": 0.0, "lb_o": 0.0, "lb_i": 0.0, "rt_i": 0.0, "rt_o": 0.0, "rb_i": 0.0, "rb_o": 0.0},
    "HAPPY":     {"w": 28, "h": 40, "lt_o": 0.0, "lt_i": 0.0, "lb_o": 0.7, "lb_i": 0.7, "rt_i": 0.0, "rt_o": 0.0, "rb_i": 0.7, "rb_o": 0.7},
    "ANGRY":     {"w": 28, "h": 40, "lt_o": 0.0, "lt_i": 0.6, "lb_o": 0.0, "lb_i": 0.0, "rt_i": 0.6, "rt_o": 0.0, "rb_i": 0.0, "rb_o": 0.0},
    "SAD":       {"w": 28, "h": 40, "lt_o": 0.5, "lt_i": 0.0, "lb_o": 0.0, "lb_i": 0.0, "rt_i": 0.0, "rt_o": 0.5, "rb_i": 0.0, "rb_o": 0.0},
    "SQUINTING": {"w": 28, "h": 40, "lt_o": 0.55, "lt_i": 0.55, "lb_o": 0.55, "lb_i": 0.55, "rt_i": 0.55, "rt_o": 0.55, "rb_i": 0.55, "rb_o": 0.55},
    "SURPRISED": {"w": 34, "h": 46, "lt_o": 0.0, "lt_i": 0.0, "lb_o": 0.0, "lb_i": 0.0, "rt_i": 0.0, "rt_o": 0.0, "rb_i": 0.0, "rb_o": 0.0},
    "CONFUSED":  {"w": 28, "h": 40, "lt_o": 0.0, "lt_i": 0.6, "lb_o": 0.0, "lb_i": 0.0, "rt_i": 0.0, "rt_o": 0.4, "rb_i": 0.0, "rb_o": 0.0},
    "CLOSED":    {"w": 28, "h": 40, "lt_o": 1.0, "lt_i": 1.0, "lb_o": 1.0, "lb_i": 1.0, "rt_i": 1.0, "rt_o": 1.0, "rb_i": 1.0, "rb_o": 1.0}
}

DIRECTIONS = {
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

current_state = deepcopy(EMOTIONS["NORMAL"])
current_state.update({"ox": 0.0, "oy": 0.0, "px": 0.0, "py": 0.0})
target_state = deepcopy(current_state)
current_pupil_shape = "ellipse"
shape_locked = False
auto_mode = True
state_lock = threading.Lock()

# --- THE DRAWING ENGINE ---
def draw_eyes(device, state, pupil_shape):
    oled_w, oled_h = 128, 64
    center_x = (oled_w // 2) + int(state.get("ox", 0))
    center_y = (oled_h // 2) + int(state.get("oy", 0))
    
    spacing, w, h = 22, state["w"], state["h"]
    lx_center, rx_center = center_x - spacing, center_x + spacing
    lx_left, lx_right = lx_center - (w//2) - 2, lx_center + (w//2) + 2
    rx_left, rx_right = rx_center - (w//2) - 2, rx_center + (w//2) + 2
    
    y_top, y_bottom = center_y - (h//2), center_y + (h//2)
    max_drop = h / 2  

    with canvas(device) as draw:
        # 1. Base Eyes
        draw.rounded_rectangle((lx_center - w//2, y_top, lx_center + w//2, y_bottom), radius=8, fill="white")
        draw.rounded_rectangle((rx_center - w//2, y_top, rx_center + w//2, y_bottom), radius=8, fill="white")

        # 2. DRAW PUPILS (Dynamic Shapes!)
        px, py = int(state.get("px", 0)), int(state.get("py", 0))
        
        if pupil_shape == "square":
            pw, ph = 10, 10
            draw.rectangle((lx_center - pw//2 + px, center_y - ph//2 + py, lx_center + pw//2 + px, center_y + ph//2 + py), fill="black")
            draw.rectangle((rx_center - pw//2 + px, center_y - ph//2 + py, rx_center + pw//2 + px, center_y + ph//2 + py), fill="black")
        
        elif pupil_shape == "round":
            pw, ph = 12, 12
            draw.ellipse((lx_center - pw//2 + px, center_y - ph//2 + py, lx_center + pw//2 + px, center_y + ph//2 + py), fill="black")
            draw.ellipse((rx_center - pw//2 + px, center_y - ph//2 + py, rx_center + pw//2 + px, center_y + ph//2 + py), fill="black")
            
        elif pupil_shape == "ellipse":
            pw, ph = 8, 18
            draw.ellipse((lx_center - pw//2 + px, center_y - ph//2 + py, lx_center + pw//2 + px, center_y + ph//2 + py), fill="black")
            draw.ellipse((rx_center - pw//2 + px, center_y - ph//2 + py, rx_center + pw//2 + px, center_y + ph//2 + py), fill="black")

        # 3. Eyelids
        draw.polygon([(lx_left, 0), (lx_right, 0), (lx_right, y_top + max_drop * state["lt_i"]), (lx_left, y_top + max_drop * state["lt_o"])], fill="black")
        draw.polygon([(rx_left, 0), (rx_right, 0), (rx_right, y_top + max_drop * state["rt_o"]), (rx_left, y_top + max_drop * state["rt_i"])], fill="black")
        draw.polygon([(lx_left, oled_h), (lx_right, oled_h), (lx_right, y_bottom - max_drop * state["lb_i"]), (lx_left, y_bottom - max_drop * state["lb_o"])], fill="black")
        draw.polygon([(rx_left, oled_h), (rx_right, oled_h), (rx_right, y_bottom - max_drop * state["rb_o"]), (rx_left, y_bottom - max_drop * state["rb_i"])], fill="black")

# --- THE BACKGROUND SERVICE LOOP ---
def animation_daemon():
    global current_state, target_state, auto_mode, current_pupil_shape
    lerp_speed = 0.35
    last_blink, blink_interval = time.time(), random.uniform(3.0, 6.0)
    is_blinking, blink_end_time = False, 0
    blink_target = None
    last_auto_change = time.time()
    auto_change_interval = random.uniform(2.0, 5.0)

    while True:
        current_time = time.time()

        with state_lock:
            local_auto = auto_mode
            local_shape_locked = shape_locked

        # Auto Mode Randomizer
        if local_auto and not is_blinking and (current_time - last_auto_change) > auto_change_interval:
            random_emo = random.choice([e for e in EMOTIONS.keys() if e != "CLOSED"])
            random_dir = random.choice(list(DIRECTIONS.values()))
            with state_lock:
                for k, v in EMOTIONS[random_emo].items(): target_state[k] = v
                for k, v in random_dir.items(): target_state[k] = v
                if not local_shape_locked:
                    current_pupil_shape = random.choice(["square", "round", "ellipse", "none"])
            last_auto_change = current_time
            auto_change_interval = random.uniform(2.0, 5.0)

        # Autonomic Blinking
        if not is_blinking and (current_time - last_blink) > blink_interval:
            is_blinking = True
            blink_end_time = current_time + 0.35
            with state_lock:
                blink_target = deepcopy(target_state)
            blink_target.update({"lt_o": 1.0, "lt_i": 1.0, "lb_o": 1.0, "lb_i": 1.0,
                                  "rt_i": 1.0, "rt_o": 1.0, "rb_i": 1.0, "rb_o": 1.0})
            active_target = blink_target
        elif is_blinking and current_time > blink_end_time:
            is_blinking, last_blink = False, current_time
            blink_interval = random.uniform(3.0, 6.0)
            with state_lock:
                active_target = deepcopy(target_state)
        elif is_blinking:
            active_target = blink_target
        else:
            with state_lock:
                active_target = deepcopy(target_state)

        # Smooth Interpolation
        for key in current_state.keys():
            current_state[key] += (active_target[key] - current_state[key]) * lerp_speed

        with state_lock:
            current_shape = current_pupil_shape
        draw_eyes(device, current_state, current_shape)
        time.sleep(0.016)

# --- THE MASTER POST ENDPOINT ---
@app.route('/api/robot', methods=['POST'])
def command_robot():
    global target_state, auto_mode
    data = request.get_json() or {}

    # 1. Handle Auto Mode
    if "auto" in data:
        new_auto = bool(data["auto"])
        with state_lock:
            auto_mode = new_auto
        if new_auto:
            return jsonify({"status": "success", "message": "Auto mode activated."})

    # Disable auto mode if manual commands are sent
    if "emotion" in data or "look" in data:
        with state_lock:
            auto_mode = False

    # 2. Handle Emotion
    if "emotion" in data:
        emo = str(data["emotion"]).upper()
        if emo in EMOTIONS:
            with state_lock:
                for k, v in EMOTIONS[emo].items():
                    target_state[k] = v

    # 3. Handle Looking (String OR Coordinate Dictionary)
    if "look" in data:
        look_data = data["look"]
        if isinstance(look_data, str) and look_data.lower() in DIRECTIONS:
            with state_lock:
                target_state.update(DIRECTIONS[look_data.lower()])
        elif isinstance(look_data, dict):
            with state_lock:
                if "px" in look_data: target_state["px"] = max(-8, min(8, float(look_data["px"])))
                if "py" in look_data: target_state["py"] = max(-15, min(15, float(look_data["py"])))
                if "ox" in look_data: target_state["ox"] = max(-10, min(10, float(look_data["ox"])))
                if "oy" in look_data: target_state["oy"] = max(-10, min(10, float(look_data["oy"])))
    
    # 4. Handle Pupil Shape
    if "shape" in data:
        global current_pupil_shape, shape_locked
        shape_req = str(data["shape"]).lower()
        with state_lock:
            if shape_req == "random":
                shape_locked = False
            elif shape_req in ["square", "round", "ellipse", "none"]:
                current_pupil_shape = shape_req
                shape_locked = True

    with state_lock:
        response_state = deepcopy(target_state)
        response_auto = auto_mode
    return jsonify({"status": "success", "state": response_state, "auto_mode": response_auto})


# =================================================================
# --- QUICK GET ENDPOINTS (EASY BROWSER TESTING) ---
# You can comment this entire section out later for production!
# =================================================================

@app.route('/emotion/<emotion_name>', methods=['GET'])
def get_set_emotion(emotion_name):
    global target_state, auto_mode
    auto_mode = False 
    emo = emotion_name.upper()
    if emo in EMOTIONS:
        with state_lock:
            for k, v in EMOTIONS[emo].items(): target_state[k] = v
        return jsonify({"status": "success", "emotion": emo})
    return jsonify({"status": "error", "message": "Emotion not found."}), 404

@app.route('/look/<direction>', methods=['GET'])
def get_set_look_dir(direction):
    global target_state, auto_mode
    auto_mode = False
    d = direction.lower()
    if d in DIRECTIONS:
        with state_lock:
            target_state.update(DIRECTIONS[d])
        return jsonify({"status": "success", "look": d})
    return jsonify({"status": "error", "message": f"Direction not found. Try: {list(DIRECTIONS.keys())}"}), 404

@app.route('/look/<int:px>/<int:py>', methods=['GET'])
def get_set_look_coords(px, py):
    global target_state, auto_mode
    auto_mode = False
    with state_lock:
        target_state["px"] = max(-8, min(8, float(px)))
        target_state["py"] = max(-15, min(15, float(py)))
    return jsonify({"status": "success", "pupil": f"{px}, {py}"})

@app.route('/mode/<mode_type>', methods=['GET'])
def get_set_mode(mode_type):
    global auto_mode
    m = mode_type.lower()
    if m == "auto":
        with state_lock:
            auto_mode = True
        return jsonify({"status": "success", "mode": "AUTO"})
    elif m == "manual":
        with state_lock:
            auto_mode = False
        return jsonify({"status": "success", "mode": "MANUAL"})
    return jsonify({"status": "error"}), 404

@app.route('/shape/<shape_name>', methods=['GET'])
def get_set_shape(shape_name):
    global current_pupil_shape, shape_locked
    s = shape_name.lower()
    if s == "random":
        with state_lock:
            shape_locked = False
        return jsonify({"status": "success", "shape": "randomized"})
    elif s in ["square", "round", "ellipse", "none"]:
        with state_lock:
            current_pupil_shape = s
            shape_locked = True
        return jsonify({"status": "success", "shape": s, "locked": True})
    return jsonify({"status": "error", "message": "Shape not found."}), 404

@app.route('/status', methods=['GET'])
def get_status():
    with state_lock:
        snapshot = deepcopy(target_state)
        shape = current_pupil_shape
        locked = shape_locked
        mode = auto_mode
    return jsonify({
        "current_target_state": snapshot,
        "current_shape": shape,
        "shape_locked": locked,
        "auto_mode": mode,
        "available_emotions": list(EMOTIONS.keys()),
        "available_directions": list(DIRECTIONS.keys()),
        "available_shapes": ["square", "round", "ellipse", "none", "random"]
    })

# =================================================================


if __name__ == "__main__":
    print("API Server running! Try sending commands from your browser:")
    print("http://<YOUR_PI_IP_ADDRESS>:5009/emotion/HAPPY")
    print("http://<YOUR_PI_IP_ADDRESS>:5009/look/top-right")
    print("http://<YOUR_PI_IP_ADDRESS>:5009/mode/auto")
    
    flask_thread = threading.Thread(target=lambda: app.run(host='0.0.0.0', port=5009, use_reloader=False, threaded=True), daemon=True)
    flask_thread.start()
    
    try:
        animation_daemon()
    except KeyboardInterrupt:
        print("Stopping...")