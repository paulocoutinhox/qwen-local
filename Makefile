.DEFAULT_GOAL := help
UV := uv
PY := $(UV) run --locked main.py

.PHONY: help setup download verify start stop restart status logs run demo smoke test doctor clean format lint check profiles monitor benchmark optimize command

help:
	$(PY) --help

setup:
	$(UV) sync --locked

download verify start stop restart status logs run demo smoke test doctor format lint check profiles monitor benchmark optimize command clean:
	$(PY) $@
