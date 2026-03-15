.PHONY: install-dev install-pi run clean service unservice

PYTHON     := python3
VENV       := .venv
PIP        := $(VENV)/bin/pip
PYTHON_BIN := $(VENV)/bin/python3
SERVICE    := robot-eyes
SERVICE_FILE := /etc/systemd/system/$(SERVICE).service

# ── Development (Mac / Linux / Windows emulator) ──────────────────────────────

install-dev:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -e ".[dev]"

# ── Raspberry Pi (hardware OLED) ──────────────────────────────────────────────

install-pi:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -e ".[pi]"

# ── Run ───────────────────────────────────────────────────────────────────────

run:
	$(PYTHON_BIN) eyes.py

# ── Systemd service (Raspberry Pi only) ───────────────────────────────────────

service:
	@echo "Installing systemd service to $(SERVICE_FILE) ..."
	@printf '[Unit]\nDescription=RoboEyes Animation Engine\nAfter=network.target\n\n[Service]\nExecStart=$(CURDIR)/$(VENV)/bin/python3 $(CURDIR)/eyes.py\nWorkingDirectory=$(CURDIR)\nRestart=always\nRestartSec=3\nUser=$(shell whoami)\n\n[Install]\nWantedBy=multi-user.target\n' \
		| sudo tee $(SERVICE_FILE) > /dev/null
	sudo systemctl daemon-reload
	sudo systemctl enable $(SERVICE)
	sudo systemctl restart $(SERVICE)
	@echo "Done. Check status with: sudo systemctl status $(SERVICE)"

unservice:
	sudo systemctl stop $(SERVICE) || true
	sudo systemctl disable $(SERVICE) || true
	sudo rm -f $(SERVICE_FILE)
	sudo systemctl daemon-reload
	@echo "Service removed."

# ── Clean ─────────────────────────────────────────────────────────────────────

clean:
	rm -rf $(VENV) __pycache__ robo_eyes/__pycache__ robo_eyes/api/__pycache__ \
	       *.egg-info dist build
