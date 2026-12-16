# Tool-call cache for the course benchmark (final version)

This folder is the final version of the project, built for the course's `student-benchmark`
(RUSH-LAB/nanoagent, branch `student-benchmark`, benchmark 0.6.2). The rest of this repository is the
earlier design, a patch to NanoAgent with its own task plugins.

Pahchan Garg (pp63) and Raghav Bollam (rrb6).

## What is here

```text
harnesses/pi-toolcache/        version 3: pi plus an MCP server that answers a repeated read or command with "[cached]"
harnesses/pi-toolcache-batch/  version 4: pi plus one MCP tool, read(paths), that returns the skill and every input in one call
harnesses/pi-toolcache-v5/     version 5: the same tool as version 4, with a prompt to compute and check in one program, then stop
results/runs.csv               one row per run: task, case, harness, model, right, error, tokens, calls, seconds, cost
reports/pp63/                  the report (report.tex) and the scripts that make its numbers, tables and figures
benchmark/add-gemini-model.patch  adds google/gemini-3.1-flash-lite, the second model, to the benchmark's config
```

All three variants change only what the course allows for a harness variant: the base harness (`pi`), a system prompt
and an MCP server. Version 3's server is `toolcache_server.py` (exact and normalized repeat keys, SimHash/LSH near
repeats, an audit mode and a log). Version 4's server is a 260-line file with one tool: it reads files, folders
and globs in one call, answers an unchanged reread with a short `[cached]` note (SHA-256), points to repeated
8-line blocks instead of resending them, and keeps a log. Version 5 uses the same server, byte for byte, and only
changes the system prompt.

The ten tasks, with all ten cases each, are on our forks of the course repository: Pahchan's five on the branch
`tasks-10-cases` of `pahchangarg/nanoagent`, submitted as [pull request #102](https://github.com/RUSH-LAB/nanoagent/pull/102), Raghav's five on the branch `rrb6` of `raghavbollam/nanoagent`, submitted as [pull request #98](https://github.com/RUSH-LAB/nanoagent/pull/98).
We have also packaged version 3's cache as a standalone MCP server, `toolcache-mcp`, for use outside the benchmark. It is not public yet.

## How to run

In a checkout of the course benchmark (`./install.sh` done, an OpenRouter key in `.env`):

```bash
cp -r harnesses/pi-toolcache harnesses/pi-toolcache-batch harnesses/pi-toolcache-v5 <benchmark>/harnesses/
cp -r reports/pp63 <benchmark>/reports/
cd <benchmark> && git apply <this folder>/benchmark/add-gemini-model.patch
./run.sh sweep 'tasks=[meeting-slot-finder,memory-pressure-planner,netcode-delay-replay,prereq-semester-planner,timeclock-overtime-pay]' \
  'harnesses=[pi,pi-toolcache-batch,pi-toolcache-v5]' 'models=[deepseek/deepseek-v4.1-flash-1017]' repeats=3
uv run --with matplotlib reports/pp63/make_numbers.py   # numbers.tex, task0.tex, repeats.tex, census.tex, batch.tex, figures
```

## Results

All ten tasks of the team (Pahchan's five and Raghav's five), 10 cases each, 3 runs per case (300 runs per row).
Means per run. A run that ended in an error counts as a failure.

| Model | Harness | Right | Errors | Input tokens | Model calls | Cost per run |
|---|---|---|---|---|---|---|
| DeepSeek v4.1 Flash | pi | 293 | 0 | 11,682 | 4.2 | $0.0036 |
| DeepSeek v4.1 Flash | pi-toolcache (v3) | 289 | 5 | 15,903 | 4.7 | $0.0037 |
| DeepSeek v4.1 Flash | pi-toolcache-batch (v4) | 284 | 0 | 8,920 | 3.1 | $0.0031 |
| DeepSeek v4.1 Flash | pi-toolcache-v5 (v5) | 295 | 0 | 9,835 | 3.3 | $0.0033 |
| Gemini 3.1 Flash Lite | pi | 209 | 6 | 36,082 | 9.0 | $0.0101 |
| Gemini 3.1 Flash Lite | pi-toolcache-batch (v4) | 267 | 6 | 52,012 | 9.2 | $0.0117 |
| Gemini 3.1 Flash Lite | pi-toolcache-v5 (v5) | 249 | 32 | 28,924 | 6.3 | $0.0086 |

- Exact repeats are rare on these tasks. Across every reference harness and both models, serving every repeat
  that returned the same output would have saved at most 0.63% of the input tokens, so version 3 could not save.
- Version 4 targets turns instead. On DeepSeek it uses 24% fewer input tokens and 27% fewer model calls, and costs
  16% less than pi, but answers 9 fewer runs right (most on `netcode-delay-replay`). On Gemini it answers 58 more
  runs right than pi but uses 44% more input, because Gemini takes as many turns as before.
- Version 5 cuts those turns. On Gemini it makes 30% fewer model calls than pi, uses 20% less input and costs 14%
  less. On DeepSeek it uses 16% less input and costs 9% less, with 295 runs right against 293.
- Version 5's 32 errors on Gemini are network timeouts, most while the computer running the sweep was asleep.
  Apart from errors, it answered 19 Gemini runs wrong, against 27 for version 4 and 85 for pi.

The report in `reports/pp63/` (`report.pdf`) has the full comparison, per task and per model.
