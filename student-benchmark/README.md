# Tool-call cache for the course benchmark (final version)

This folder is the final version of the project, built for the course's `student-benchmark`
(RUSH-LAB/nanoagent, branch `student-benchmark`, benchmark 0.6.2). The rest of this repository is the
earlier design, a patch to NanoAgent with its own task plugins.

Pahchan Garg (pp63) and Raghav Bollaman.

## What is here

```text
harnesses/pi-toolcache/        version 3: pi plus an MCP server that answers a repeated read or command with "[cached]"
harnesses/pi-toolcache-batch/  version 4: pi plus one MCP tool, read(paths), that returns the skill and every input in one call
reports/pp63/                  the report (report.tex) and the scripts that make its numbers, tables and figures
benchmark/add-gemini-model.patch  adds google/gemini-3.1-flash-lite, the second model, to the benchmark's config
```

Both variants change only what the course allows for a harness variant: the base harness (`pi`), a system prompt
and an MCP server. Version 3's server is `toolcache_server.py` (exact and normalized repeat keys, SimHash/LSH near
repeats, an audit mode and a log). Version 4's server is a 260-line file with one tool: it reads files, folders
and globs in one call, answers an unchanged reread with a short `[cached]` note (SHA-256), points to repeated
8-line blocks instead of resending them, and keeps a log.

## How to run

In a checkout of the course benchmark (`./install.sh` done, an OpenRouter key in `.env`):

```bash
cp -r harnesses/pi-toolcache harnesses/pi-toolcache-batch <benchmark>/harnesses/
cp -r reports/pp63 <benchmark>/reports/
cd <benchmark> && git apply <this folder>/benchmark/add-gemini-model.patch
./run.sh sweep 'tasks=[meeting-slot-finder,memory-pressure-planner,netcode-delay-replay,prereq-semester-planner,timeclock-overtime-pay]' \
  'harnesses=[pi,pi-toolcache-batch]' 'models=[deepseek/deepseek-v4.1-flash-1017]' repeats=3
uv run --with matplotlib reports/pp63/make_numbers.py   # numbers.tex, task0.tex, repeats.tex, census.tex, batch.tex, figures
```

## Results so far

Our 5 tasks, 10 cases each, 3 runs per case (150 runs per row). Means per run; a run that ended in an error
counts as a failure.

| Model | Harness | Right | Errors | Input tokens | Model calls | Cost per run |
|---|---|---|---|---|---|---|
| DeepSeek v4.1 Flash | pi | 148 | 0 | 11,373 | 3.94 | $0.0039 |
| DeepSeek v4.1 Flash | pi-toolcache (v3) | 143 | 5 | 15,495 | 4.38 | $0.0039 |
| DeepSeek v4.1 Flash | pi-toolcache-batch (v4) | 142 | 0 | 9,508 | 3.08 | $0.0033 |
| Gemini 3.1 Flash Lite | pi | 104 | 0 | 44,941 | 9.65 | $0.0112 |
| Gemini 3.1 Flash Lite | pi-toolcache-batch (v4) | 137 | 0 | 66,910 | 9.91 | $0.0130 |

- Exact repeats are rare on these tasks: across every reference harness and both models, serving every repeat
  that returned the same output would have saved under 1% of the input tokens, so version 3 could not save.
- Version 4 targets turns instead. On DeepSeek it uses 16% fewer input tokens, 22% fewer model calls and costs
  15% less than pi, but answers 6 fewer runs right (most on `netcode-delay-replay`).
- On Gemini, version 4 answers 33 more runs right than pi but uses 49% more input tokens: Gemini takes as many
  turns as before, and now carries every input file through all of them.

The report in `reports/pp63/` has the full comparison, per task and per model.
