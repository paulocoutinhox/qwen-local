.DEFAULT_GOAL := help
SHELL := /bin/bash
PY := uv run --locked --no-sync python
RUFF := uvx ruff@0.14.14

.PHONY: help install setup deps download verify start stop restart status logs run demo all test doctor clean format lint check profiles hardware monitor benchmark benchmark-all optimize performance command

help:
	@printf '%s\n' \
		'make help      List tasks' \
		'make setup     Install tools and sync Python environment' \
		'make install   Install uv and llama.cpp with Homebrew' \
		'make deps      Create the locked Python environment' \
		'make download  Download missing GGUF weights and verify new files' \
		'make verify    Recalculate SHA-256 checksums' \
		'make start     Start the local server and wait for readiness' \
		'make stop      Stop only the server owned by this project' \
		'make restart   Restart the server with current settings' \
		'make status    Show server status' \
		'make logs      Follow server logs (Ctrl+C exits tail only)' \
		'make run       Run the Python client (server must be running)' \
		'make demo      Start, run client, then stop if started by demo' \
		'make all       Install, diagnose, download, and run demo' \
		'make doctor    Show runtime and system diagnostics' \
		'make command   Print the native server command without starting it' \
		'make profiles  List execution profiles' \
		'make hardware  Show system information' \
		'make monitor   Follow memory pressure, swap and RSS (Ctrl+C exits)' \
		'make benchmark Measure a selected profile (server stopped)' \
		'make benchmark-all Compare all four profiles' \
		'make optimize  Save the fastest eligible profile as auto' \
		'make performance Show the saved optimization report' \
		'make test      Run offline unit tests' \
		'make format    Format and sort imports with Ruff' \
		'make lint      Check lint and formatting' \
		'make check     Run lint and offline tests' \
		'make clean     Remove environment and Python caches (keep models/state)'

install:
	@command -v brew >/dev/null || { echo 'Install Homebrew first: https://brew.sh'; exit 1; }
	@command -v uv >/dev/null || brew install uv
	@command -v llama-server >/dev/null || brew install llama.cpp
	@llama-server --version

setup: install
	@$(MAKE) deps

deps:
	uv sync --locked

download:
	$(PY) main.py download

verify:
	$(PY) main.py verify

start:
	$(PY) main.py start

stop:
	$(PY) main.py stop

restart:
	$(PY) main.py restart

status:
	$(PY) main.py status

logs:
	@test -f .runtime/server.log || { echo "No server log. Run make start first."; exit 1; }
	tail -f .runtime/server.log

run:
	$(PY) main.py run

demo:
	$(PY) main.py demo

all: setup
	@$(MAKE) doctor
	@$(MAKE) download
	@$(MAKE) demo

test:
	$(PY) -m unittest discover -s tests -v

doctor:
	$(PY) main.py doctor

clean:
	rm -rf .venv .ruff_cache __pycache__
	find qwen_local tests -type d -name __pycache__ -prune -exec rm -rf {} +

format:
	$(RUFF) check --select I --fix .
	$(RUFF) format .

lint:
	$(RUFF) check .
	$(RUFF) format --check --diff .

check: lint test

profiles hardware monitor benchmark benchmark-all optimize performance command:
	$(PY) main.py $@
