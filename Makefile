PY := .venv/bin/python
RUFF := .venv/bin/ruff
.PHONY: check test lint build integration
check: lint test integration

lint:
	$(RUFF) check custom_components scripts tests
	$(RUFF) format --check custom_components scripts tests
	npm run lint

test:
	$(PY) -m unittest discover -s tests -v
	npm test

build:
	$(PY) -m compileall -q custom_components/urdash
	$(PY) scripts/build.py

integration: build
	$(PY) tests/ha_acceptance.py
