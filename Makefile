.PHONY: setup data cache split eval api test freeze
setup:
	python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
data:
	python scripts/download_data.py
cache:
	python scripts/cache_models.py
split:
	python scripts/build_split.py
eval:
	python scripts/run_eval.py --seeds 0 1 2 3 4
api:
	uvicorn api.main:app --host 0.0.0.0 --port 8000
test:
	pytest -q
freeze:
	@git rev-parse HEAD && echo "Write this SHA into EVAL_REPORT.md, then: git tag freeze-final"
