# Sound tool-call caching for agent harnesses

COMP 480/580 final project: Pahchan Garg (pp63) and Raghav Bollaman (NetID TBD).

**The final version is in [student-benchmark/](student-benchmark/)**: the cache as variants of the course benchmark's
`pi` harness, with the report and its scripts. The rest of this repository is the earlier design.

Agents repeat tool calls they have already made: they reread a document, recount a page, relist
shards. We add a per-run tool-call cache to NanoAgent (the course harness behind RUSH Lab) that answers
a repeated read with a short pointer to the earlier result instead of running it again, and that stays
sound when tools change state: it infers what each call reads and writes from the tool's name and its
path-like arguments, keeps each entry's read set in a Bloom filter, and evicts every entry a write may
have touched. Near repeats can also hit through SimHash and LSH, which we measure but leave off by default.

## Layout

```text
plugins/        the five task plugins (NanoAgent plugin spec v0001), each with an LLM-free verifier and tests
  tc-near-duplicates/   find near-duplicate documents (3-word shingle Jaccard)
  tc-heavy-hitters/     find heavy items of an event stream, with a read/write tally file
  tc-bloom-builder/     size, build and check a Bloom filter (writes and rereads a filter file)
  tc-distinct-users/    count daily distinct users across a sharded log with malformed rows
  tc-min-cut/           find a global minimum cut of a weighted graph (Stoer-Wagner reference)
harness/        nanoagent-tool-cache.patch: the cache, against RUSH-LAB/nanoagent at the commit in the Makefile
experiments/    tasks.py (the task inputs), run_experiments.py (real runs), replay.py (scripted check), analyze.py
```

## The harness change

`harness/nanoagent-tool-cache.patch` adds `nanoagent/core/toolcache.py` and wires it into
`Agent._run_one`, the one place every tool call goes through. It is off unless the run's config sets
`harness.tool_cache: true`, so the baseline is the unchanged harness. Three config fields:

| Field | Default | Meaning |
|---|---|---|
| `tool_cache` | `false` | Serve repeated reads from the cache |
| `tool_cache_threshold` | `0` | SimHash bits within which a near repeat also hits; 0 is exact repeats only |
| `tool_cache_audit` | `false` | Also run every served call, and count served results that were stale |

Every run's `messages.json` records the cache's counters under `final_metrics.extra.tool_cache`.

## Reproduce

Needs git, uv and Python 3.12+.

```bash
make setup
make test        # plugin tests, packaging checks, cache tests
make replay      # scripted agent, no LLM: checks the whole path and that nothing stale is served
export OPENROUTER_API_KEY=...
make run MODELS="deepseek/deepseek-v4-flash <another model>" TRIALS=3
make analyze     # results/section0.md, comparison.md, buckets.md, sweep.md, main.png, sweep.png
```

The baseline and cache arms use the same model, inputs, temperature and step limit; only
`harness.tool_cache` differs. Trials alternate arms so provider drift hits both alike.
