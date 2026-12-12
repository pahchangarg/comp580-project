# Sound tool-call caching for NanoAgent: plugins, harness change, experiments and analysis.
#
#   make setup                      # clone NanoAgent at the baseline commit, apply the cache patch, install everything
#   make test                       # every plugin's tests and the cache's tests
#   make replay                     # offline end-to-end check with a scripted agent (no LLM, no key)
#   make run MODELS="deepseek/deepseek-v4-flash" TRIALS=3   # real runs on OpenRouter (needs OPENROUTER_API_KEY)
#   make analyze                    # tables and plots from runs/ into results/  (main plot: results/main.png)

NANOAGENT_REPO := https://github.com/RUSH-LAB/nanoagent
NANOAGENT_COMMIT := 189454718dad10404b92147b52dc07b3e6a8e598
NANOAGENT := nanoagent-src/nanoagent
PY := $(NANOAGENT)/.venv/bin/python
PLUGINS := $(wildcard plugins/tc-*)
MODELS ?= deepseek/deepseek-v4-flash
TRIALS ?= 3
RUNS ?= runs
RESULTS ?= results

.PHONY: setup test replay run analyze clean

setup:
	test -d nanoagent-src || git clone $(NANOAGENT_REPO) nanoagent-src
	cd nanoagent-src && git checkout -q $(NANOAGENT_COMMIT) && (git apply --check ../harness/nanoagent-tool-cache.patch 2>/dev/null && git apply ../harness/nanoagent-tool-cache.patch || echo "patch already applied")
	cd $(NANOAGENT) && uv sync --extra dev
	uv pip install --python $(PY) "matplotlib>=3.8,<4"
	for p in $(PLUGINS); do (cd $$p && uv sync --extra dev); done

test:
	for p in $(PLUGINS); do (cd $$p && uv run pytest -q && uv run ruff check . && uv lock --check) || exit 1; done
	for p in $(PLUGINS); do $(NANOAGENT)/.venv/bin/nanoagent plugin inspect $$p > /dev/null || exit 1; done
	cd $(NANOAGENT) && .venv/bin/python -m pytest -q test/test_toolcache.py

replay:
	cd experiments && ../$(PY) replay.py ../replay
	cd experiments && ../$(PY) analyze.py ../replay/runs ../replay/analysis

run:
	cd experiments && ../$(PY) run_experiments.py ../$(RUNS) --models $(MODELS) --trials $(TRIALS)

analyze:
	cd experiments && ../$(PY) analyze.py ../$(RUNS) ../$(RESULTS)

clean:
	rm -rf replay $(RESULTS)
