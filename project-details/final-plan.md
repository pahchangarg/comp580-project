# Final project plan: sound tool-call caching in nanoagent

Due **Dec 15, 11:59 pm CT**. Submit a PDF on Canvas, and check the code in (or send a zip with a Makefile, run instructions, and a script for the main plot). The report must list both NetIDs (Pahchan: pp63, Raghav: rrb6).

## What changed from the abstract
- **Harness:** the course harness, RUSH-LAB/nanoagent (https://github.com/RUSH-LAB/nanoagent), instead of OpenClaw. It is also the baseline the report has to link.
- **Dataset:** **5 tasks** (Rush Lab plugins) instead of 20 SWE-bench/Toolathlon trajectories. Each task is run several times per model.
- **Unchanged:** the four repeat buckets, Bloom-filter invalidation, SimHash/LSH lookup, and the false-serve rate.

## Where the cache plugs in
`nanoagent/src/nanoagent/core/agent.py`, `Agent._run_one`, calls `invoke_tool_call` (`core/dispatch.py`) for every tool call. The cache wraps that call:
1. Normalize `(tool name, args)` and compute a SimHash, then do an LSH lookup.
2. On a hit, check the entry's read set against the Bloom filter of write targets. If it is clean, return the cached text plus a short "same as call N" note and skip execution.
3. On a miss, run the tool, record its read/write sets, and add the writes to the Bloom filter.

A flag (for example `--tool-cache on|off`) switches it, so the baseline and the cache runs use the same code path otherwise.
The call log (`name`, `arguments`, `output`, `is_error`) is already saved with each trajectory, so Step 1 (counting repeats into the four buckets) runs offline on saved trajectories.

## Schedule
| Day | Pahchan | Raghav |
|---|---|---|
| Dec 11 | Pick the 5 tasks. Start the Section 0 baseline runs on Rush Lab (each task x each model: cached/input/output tokens, success, failure point, latency) | Read/write-set inference per tool (from the schema and the args) |
| Dec 12 | Repeat classifier over the baseline trajectories (the four buckets) | Cache wrapper: SimHash/LSH plus Bloom filter, behind the flag |
| Dec 13 | Paired runs, baseline vs. cache, same model and inputs, 3+ trials each | False-serve oracle (re-execute a sample of hits and diff the results) |
| Dec 14 | Main plot plus Sections 0, 1, 4, 5, 7, 8 | Sections 2, 3, 6, Makefile, and the run instructions |
| Dec 15 | Buffer, proofread, submit | |

## Primary metrics (Section 7)
1. Repeated tool calls executed (reducible buckets), baseline vs. cache
2. Total input tokens per task
3. False-serve rate, with task success rate as a guard

## Task selection rule
Pick the 5 tasks where the baseline agent actually repeats itself: tasks with multiple files or steps where it re-reads or re-lists. Also include 1 or 2 tasks with genuine writes, so the invalidation path gets exercised. A task with zero repeats can't show the effect.
