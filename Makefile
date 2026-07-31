.PHONY: install install-dev test test-cov lint format typecheck check-env clean

install:
	pip install -r requirements.txt

install-dev:
	pip install -r requirements.txt -r requirements-dev.txt

test:
	pytest tests/unit

test-cov:
	pytest tests/unit --cov=. --cov-report=term-missing

lint:
	ruff check .

format:
	black .

typecheck:
	mypy .

check-env:
	python3 scripts/validate_environment.py

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache .mypy_cache .ruff_cache htmlcov .coverage
