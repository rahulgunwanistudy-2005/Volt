PYTHON ?= .venv/bin/python
export PYTHONPATH := packages/engine:.

.PHONY: install api web check evals sample
install:
	uv sync
	npm ci --prefix apps/web
api:
	$(PYTHON) -m uvicorn services.api.main:app --port 8026 --env-file .env
web:
	npm run dev --prefix apps/web
check:
	$(PYTHON) -m ruff check packages services tests evals study
	$(PYTHON) -m mypy --strict packages/engine
	$(PYTHON) -m pytest -q
	npm run check --prefix apps/web
	npm run lint --prefix apps/web
	npm test --prefix apps/web
	npm run build --prefix apps/web
evals:
	$(PYTHON) -m evals.run
sample:
	$(PYTHON) -m qm.generate_sample
