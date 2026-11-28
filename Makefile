modules = src/ tests/


.PHONY: init
init:
	uv sync --group docs

.PHONY: clean
clean:
	rm -rf .coverage .hypothesis .mypy_cache .pytest_cache *.egg-info
	rm -rf dist
	find . | grep -E "(__pycache__|docs_.*$$|\.pyc|\.pyo$$)" | xargs rm -rf

.PHONY: format
format:
	uv run black $(modules)
	uv run isort $(modules)

.PHONY: mypy
mypy:
	uv run mypy --pretty $(modules)

.PHONY: flake8
flake8:
	uv run flake8 $(modules) --max-line-length=120

.PHONY: format-check
format-check:
	uv run black --check --diff $(modules)
	uv run isort --check-only --diff $(modules)

.PHONY: check
check: format-check flake8 mypy

nice: format check

.PHONY: test
test:
	uv run pytest --cov=pyintervals --cov-fail-under=95 --ignore-glob='*_benchmark.py'

.PHONY: benchmark
benchmark:
	uv run pytest --benchmark-enable --benchmark-group-by=group -p no:cacheprovider --no-cov $(wildcard tests/*_benchmark.py)

.PHONY: docs
docs:
	@touch docs/api.rst
	uv run --group docs make -C docs/ html

.PHONY: publish
publish:
	rm -rf dist/*
	uv build
	uv publish
