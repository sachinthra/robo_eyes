"""
Optional Flask REST API adapter for RoboEyes.

This is fully decoupled from the engine — you can run RoboEyes
without Flask if you want to use a different interface (serial,
MQTT, WebSockets, etc.).

Usage:
    from robo_eyes import RoboEyes
    from robo_eyes.api.flask_api import RoboEyesFlaskAPI

    eyes = RoboEyes(device)
    eyes.start()

    api = RoboEyesFlaskAPI(eyes, port=5009)
    api.start()          # starts Flask in a background thread
"""

import threading
from copy import deepcopy
from pathlib import Path

from flask import Flask, jsonify, request

from ..overlays import TextOverlay


class RoboEyesFlaskAPI:
    """
    Wraps a RoboEyes instance with a Flask REST API.

    All endpoints from the original eyes.py are preserved plus
    new overlay endpoints. The Flask server runs in a background
    daemon thread so it never blocks the animation loop.

    Args:
        eyes: A RoboEyes instance (must already be configured).
        host: Bind address. Default '0.0.0.0'.
        port: Port to listen on. Default 5009.
    """

    def __init__(self, eyes, host: str = "0.0.0.0", port: int = 5009):
        self._eyes = eyes
        self._host = host
        self._port = port
        self._app = Flask(__name__)
        self._register_routes()

    def start(self):
        """Start Flask in a background daemon thread."""
        thread = threading.Thread(
            target=lambda: self._app.run(
                host=self._host, port=self._port,
                use_reloader=False, threaded=True,
            ),
            daemon=True,
        )
        thread.start()
        print(f"RoboEyes API listening on {self._host}:{self._port}")

    @property
    def app(self) -> Flask:
        """Access the raw Flask app (e.g. for testing or wsgi servers)."""
        return self._app

    # ------------------------------------------------------------------
    # Route registration
    # ------------------------------------------------------------------

    def _register_routes(self):
        app = self._app
        eyes = self._eyes

        # ---- Master POST ----

        @app.route("/api/robot", methods=["POST"])
        def command_robot():
            data = request.get_json() or {}

            if "auto" in data:
                eyes.set_auto(bool(data["auto"]))
                if data["auto"]:
                    return jsonify({"status": "success", "message": "Auto mode activated."})

            if "emotion" in data or "look" in data:
                eyes.set_auto(False)

            if "emotion" in data:
                emo = str(data["emotion"]).upper()
                try:
                    eyes.set_emotion(emo)
                except ValueError as e:
                    return jsonify({"status": "error", "message": str(e)}), 400

            if "look" in data:
                try:
                    eyes.set_look(data["look"])
                except (ValueError, TypeError) as e:
                    return jsonify({"status": "error", "message": str(e)}), 400

            if "shape" in data:
                try:
                    eyes.set_pupil_shape(str(data["shape"]))
                except ValueError as e:
                    return jsonify({"status": "error", "message": str(e)}), 400

            if "overlay" in data:
                text = str(data["overlay"].get("text", ""))
                duration_val = data["overlay"].get("duration")
                duration = float(duration_val) if duration_val is not None else None
                align = str(data["overlay"].get("align", "center"))
                wrap = bool(data["overlay"].get("wrap", True))
                if text:
                    eyes.trigger_overlay(TextOverlay(text, duration=duration,
                                                     align=align, wrap=wrap))

            status = eyes.get_status()
            return jsonify({"status": "success", "state": status["target_state"],
                            "auto_mode": status["auto_mode"]})

        # ---- Quick GET endpoints ----

        @app.route("/emotion/<emotion_name>", methods=["GET"])
        def get_set_emotion(emotion_name):
            try:
                eyes.set_emotion(emotion_name)
                return jsonify({"status": "success", "emotion": emotion_name.upper()})
            except ValueError as e:
                return jsonify({"status": "error", "message": str(e)}), 404

        @app.route("/look/<direction>", methods=["GET"])
        def get_set_look_dir(direction):
            try:
                eyes.set_look(direction)
                return jsonify({"status": "success", "look": direction.lower()})
            except ValueError as e:
                return jsonify({"status": "error", "message": str(e)}), 404

        @app.route("/look/<int:px>/<int:py>", methods=["GET"])
        def get_set_look_coords(px, py):
            eyes.set_look({"px": px, "py": py})
            return jsonify({"status": "success", "pupil": f"{px}, {py}"})

        @app.route("/mode/<mode_type>", methods=["GET"])
        def get_set_mode(mode_type):
            m = mode_type.lower()
            if m == "auto":
                eyes.set_auto(True)
                return jsonify({"status": "success", "mode": "AUTO"})
            elif m == "manual":
                eyes.set_auto(False)
                return jsonify({"status": "success", "mode": "MANUAL"})
            return jsonify({"status": "error", "message": "Use 'auto' or 'manual'"}), 404

        @app.route("/shape/<shape_name>", methods=["GET"])
        def get_set_shape(shape_name):
            try:
                eyes.set_pupil_shape(shape_name)
                return jsonify({"status": "success", "shape": shape_name.lower()})
            except ValueError as e:
                return jsonify({"status": "error", "message": str(e)}), 404

        @app.route("/blink", methods=["GET"])
        def manual_blink():
            eyes.trigger_blink()
            return jsonify({"status": "success", "message": "Blink triggered."})

        @app.route("/reset", methods=["GET"])
        def reset():
            eyes.reset()
            return jsonify({"status": "success", "message": "Reset to NORMAL."})

        @app.route("/overlay/text/<message>", methods=["GET"])
        def overlay_text(message):
            duration_str = request.args.get("duration")
            duration = float(duration_str) if duration_str else None
            align = request.args.get("align", "center")
            wrap = request.args.get("wrap", "true").lower() != "false"
            eyes.trigger_overlay(TextOverlay(message, duration=duration,
                                             align=align, wrap=wrap))
            return jsonify({"status": "success", "overlay": message,
                            "duration": duration or "auto"})

        @app.route("/status", methods=["GET"])
        def get_status():
            return jsonify(eyes.get_status())

        @app.route("/", methods=["GET"])
        def index():
            return _UI_HTML


# ---------------------------------------------------------------------------
# Web UI — single-page controller served at http://<host>:5009/
# Loaded from ui.html next to this file so the HTML has full editor support.
# ---------------------------------------------------------------------------

_UI_HTML = (Path(__file__).parent / "ui.html").read_text(encoding="utf-8")

