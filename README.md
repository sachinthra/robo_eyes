# 🤖 RoboEyes: API-Driven OLED Animation Engine

This project runs a smooth, interruptible animation engine for robot eyes on a 128x64 I2C OLED display. 
It features a dual-environment architecture: it runs a virtual display emulator on laptops for easy testing, and automatically switches to hardware I2C drivers when deployed on a Raspberry Pi.

An asynchronous Flask API runs in the background, allowing you to change the robot's emotions on the fly via HTTP requests without interrupting the animation loop.

## 🛠️ Installation

### For Mac/Windows/Linux (Testing Mode)
This will install the `luma` emulator and Pygame to create a virtual OLED window on your screen.
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

```

### For Raspberry Pi (Hardware Mode)

This installs the `luma.oled` hardware drivers to communicate over I2C pins.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-pi.txt

```

## 🚀 Usage

Start the engine:

```bash
python3 eyes.py

```

* **On Laptop:** A Pygame window will open displaying the eyes.
* **On Raspberry Pi:** The eyes will render directly to the connected SSD1306 OLED (Default Address: `0x3C`).

## 🌐 API Endpoints

The animation engine is controlled via a local Flask server running on port `5001`.

**Change Emotion:**
Send a GET request to the `/emotion/<state>` endpoint.

```bash
curl [http://127.0.0.1:5001/emotion/HAPPY](http://127.0.0.1:5001/emotion/HAPPY)

```

**Available States:**

* `NORMAL`
* `HAPPY`
* `ANGRY`
* `SAD`
* `SQUINTING`
* `SURPRISED`
* `CONFUSED`
* `CLOSED`


---

### 🎮 How to control it now using POST `curl` commands:

**1. Set an emotion AND a look direction at the same time:**

```bash
curl -X POST http://<YOUR_PI_IP_ADDRESS>:5009/api/robot \
-H "Content-Type: application/json" \
-d '{"emotion": "SAD", "look": "bottom-right", "auto": false}'

```

**2. Turn on Auto/Random Mode:**

```bash
curl -X POST http://<YOUR_PI_IP_ADDRESS>:5009/api/robot \
-H "Content-Type: application/json" \
-d '{"auto": true}'

```

**3. Manually provide exact custom coordinates:**

```bash
curl -X POST http://<YOUR_PI_IP_ADDRESS>:5009/api/robot \
-H "Content-Type: application/json" \
-d '{"look": {"px": 5, "py": -2, "ox": 10}}'

```
