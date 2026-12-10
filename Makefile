# Thin wrapper over scripts/dev.py (plan §9.2). Use from WSL, Linux or CI.
# Every target runs `python3 scripts/dev.py <target>`; pass extra arguments with ARGS=,
# e.g. `make logs ARGS=backend`. All logic lives in dev.py, so this file adds nothing.

PYTHON ?= python3
ARGS ?=
COMMANDS := up presentation down refresh reset docs ingest test eval api-types logs timings help

.DEFAULT_GOAL := help
.PHONY: $(COMMANDS)

$(COMMANDS):
	@$(PYTHON) scripts/dev.py $@ $(ARGS)
