# Final project: Sound Tool-Call Caching for Agent Harnesses

COMP 480/580, Fall 2026. Team: Pahchan Garg (pp63) and Raghav Bollaman (NetID TBD).
**Due: Dec 15, 2026, 11:59 pm CT.** Submit the report PDF on Canvas and check in the code (or send a zip
with the code, Makefile, run instructions and the main-plot script). Full requirements:
[FINAL_REPORT_REQUIREMENTS.md](FINAL_REPORT_REQUIREMENTS.md).
Code repo: https://github.com/pp63-rgb/probabilisitc-final-project
Last updated: Dec 12, 2026.

## Abstract (Oct 29)

Agents repeat tool calls they have already made: they re-read files, re-list folders, re-run the same
checks. We add a cache inside the agent harness that skips repeated tool calls and returns the earlier
result. A Bloom filter of write targets invalidates stale entries, and SimHash with LSH catches
near-repeats. Following the professor's feedback, the plan is to measure repeats on agent trajectories,
sort them into four buckets (exact, normalized, near, legitimate), then rerun with the cache, aiming for
a 50% drop in reducible repeats. A literature check found LSH lookup itself is not new; the contribution
is keeping the cache correct (sound) for tools that change state. The LaTeX abstract (one page) lives on
Pahchan's Mac, not in project files.

## What changed from the abstract

- **Harness:** the course harness RUSH-LAB/nanoagent (https://github.com/RUSH-LAB/nanoagent) instead of
  OpenClaw. It is also the baseline the report links.
- **Dataset:** 5 task plugins run several times per model, instead of 20 SWE-bench/Toolathlon trajectories.
- **Unchanged:** the four repeat buckets, Bloom-filter invalidation, SimHash/LSH lookup, the false-serve rate.

## Hypothesis and mechanism

The agent wastes tool executions and input tokens by repeating reads it has already done. The cache
wraps `invoke_tool_call` inside `Agent._run_one` (`core/agent.py`), the one place every tool call goes:
1. Normalize `(tool name, args)`, compute a SimHash, and look it up with LSH.
2. On a hit, check the entry's read set against the Bloom filter of write targets. If clean, return the
   cached text plus a short "same as call N" note and skip execution.
3. On a miss, run the tool, record its read/write sets, and add the writes to the Bloom filter.

Config flags: `harness.tool_cache` (default off, so the baseline is the unchanged harness),
`tool_cache_threshold` (SimHash bits for near repeats, default 0 = exact only), `tool_cache_audit`
(re-run served calls to count stale serves).

## The five tasks (each with an LLM-free verifier)

| Plugin | What the agent does |
|---|---|
| tc-near-duplicates | Find near-duplicate documents (3-word shingle Jaccard) |
| tc-heavy-hitters | Find heavy items of an event stream, with a read/write tally file |
| tc-bloom-builder | Size, build and check a Bloom filter (writes and rereads a filter file) |
| tc-distinct-users | Count daily distinct users across a sharded log with malformed rows |
| tc-min-cut | Find a global minimum cut of a weighted graph (Stoer-Wagner reference) |

## Primary metrics

1. Reducible repeated tool calls executed, baseline vs. cache
2. Total input tokens per task
3. False-serve rate, with task success rate as a guard

## Status

**Done:** 5 plugins with verifiers (52 tests pass), the cache in nanoagent (11 new tests), the Makefile
(`setup`, `test`, `replay`, `run`, `analyze`), the analysis scripts and plots. Everything is in
`tool-cache/tool-cache-project.zip`.

**Scripted-agent check (no LLM, not report results):** 23% to 30% of calls per task were reducible
repeats; the cache skipped all of them with every task still passing and 0 stale serves. Near-repeat
matching stays at 0 false serves up to 6 bits, then rises (3.8% at 8 bits, 25.8% at 20+).
See `tool-cache/replay-results/`.

**Still to do:**
- Real-model runs (Section 0 table, and paired baseline vs. cache, 3+ trials per model). Needs an
  OpenRouter key and the model choice (suggested: DeepSeek V4 Flash plus one other).
- Push the code to the team repo (link above).
- Raghav's NetID for the report.
- Write report Sections 0 to 9.

## Report section map

| Section | Source |
|---|---|
| 0. App exploration | `make run` then `make analyze` → `results/section0.md` |
| 1. Task selection / 4. Dataset | The five tasks above |
| 2. Task validation | Each plugin's `verifier/` and `tests/` |
| 3. Idea and hypothesis / 6. Harness changes | Sections above; `harness/nanoagent-tool-cache.patch` |
| 5. Baseline | Unmodified nanoagent, same model and inputs, flag off |
| 7. Metrics | Primary metrics above |
| 8. Results | `comparison.md`, `buckets.md`, `sweep.md`, `main.png` |
| 9. Conclusion | After the real runs |
