PYTHON ?= python3
VENV := .venv
ifeq ($(OS),Windows_NT)
BIN := $(VENV)/Scripts
else
BIN := $(VENV)/bin
endif
PY := $(BIN)/python
CONFIG ?= config.json
MAZE_WHEEL ?= $(wildcard vendor/mazegenerator-*.whl)
MYPY_FLAGS := --warn-return-any --warn-unused-ignores \
	--ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

.PHONY: install run debug clean lint lint-strict test package

$(PY):
	$(PYTHON) -m venv --without-pip --system-site-packages $(VENV)

install: $(PY)
	@if ! $(PY) -m pip --version >/dev/null 2>&1; then \
		if ! $(PY) -m ensurepip --upgrade --default-pip; then \
			site_packages=$$($(PY) -c 'import sysconfig; print(sysconfig.get_path("purelib"))'); \
			$(PYTHON) -m pip install --target "$$site_packages" pip; \
		fi; \
	fi
	$(PY) -m pip install -r requirements.txt
	$(PY) -m pip install --force-reinstall $(MAZE_WHEEL)

run:
	$(PY) pac-man.py $(CONFIG)

debug:
	$(PY) -m pdb pac-man.py $(CONFIG)

clean:
	rm -rf build dist .mypy_cache .pytest_cache
	find . -name __pycache__ -type d -prune -exec rm -rf {} +

lint:
	$(PY) -m flake8 .
	$(PY) -m mypy . $(MYPY_FLAGS)

lint-strict:
	$(PY) -m flake8 .
	$(PY) -m mypy . --strict

test:
	$(PY) -m pytest -q

package:
	$(PY) package.py
