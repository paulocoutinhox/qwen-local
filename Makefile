.DEFAULT_GOAL := help
UV := uv
PY := $(UV) run --locked main.py

.PHONY: help setup install deps download verify start stop restart status logs run demo smoke all test doctor clean format lint check profiles hardware monitor benchmark benchmark-all optimize performance command

help:
	$(PY) --help

install setup deps:
	$(UV) sync --locked

all: setup
	$(PY) smoke

download verify start stop restart status logs run demo smoke test doctor format lint check profiles hardware monitor benchmark benchmark-all optimize performance command:
	$(PY) $@

clean:
	$(PY) clean
