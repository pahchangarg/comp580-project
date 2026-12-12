"""Turn run folders into the report's tables and plots.

Reads <runs>/<model>/<task>/<arm>/<trial>/ (from run_experiments.py or replay.py) and writes to <out>:

* ``section0.md``: per task and model, the baseline harness's cached, input and output tokens,
  success, where a failure happened, and latency (mean over trials, and every trial).
* ``comparison.md`` / ``comparison.csv``: baseline vs cache within each model, per task: tool calls
  executed, reducible repeats executed, input tokens, latency, success rate.
* ``buckets.md``: every tool call of every baseline trajectory sorted into four buckets (below).
* ``sweep.md`` / ``sweep.png``: repeats removed vs false serves as the near-repeat threshold grows,
  replayed offline over the baseline trajectories, with each run's own outputs as the oracle.
* ``main.png``: reducible repeats executed per task, baseline vs cache.

The four buckets, for a call with an earlier call of the same tool:

* exact repeat: byte-identical arguments, and nothing it reads was written since;
* normalized repeat: the same call once normalized (key order, whitespace), nothing written since;
* near repeat: different arguments within SimHash distance NEAR of an earlier call;
* legitimate repeat: the same call again after a write to what it reads, which a correct agent must redo.

Exact and normalized repeats are the reducible baseline, the waste the cache targets.

    nanoagent/.venv/bin/python experiments/analyze.py <runs> <out>
"""

from __future__ import annotations

import csv
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from nanoagent.core.toolcache import IMPLICIT, ToolCache, call_key, effects, simhash  # noqa: E402

NEAR = 12  # SimHash bits: the near-repeat bucket's radius
THRESHOLDS = [0, 2, 4, 6, 8, 10, 12, 16, 20, 24, 32]
CACHED = "[cached]"
BUCKETS = ("first", "exact repeat", "normalized repeat", "near repeat", "legitimate repeat")


def load(runs: Path) -> list[dict[str, Any]]:
    found = []
    for summary_file in sorted(runs.glob("*/*/*/*/summary.json")):
        home = summary_file.parent
        summary = json.loads(summary_file.read_text())
        messages = home / "messages.json"
        verdict = home / "verdict.json"
        trajectory = json.loads(messages.read_text()) if messages.is_file() else None
        judged = json.loads(verdict.read_text()) if verdict.is_file() else None
        found.append({**summary, "home": home, "trajectory": trajectory, "verdict": judged})
    return found


def calls(trajectory: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Every tool call in order, with its arguments and the output the model saw."""
    if trajectory is None:
        return []
    found = []
    for step in trajectory["steps"]:
        outputs = {r["source_call_id"]: r["content"] for r in (step.get("observation") or {}).get("results", [])}
        for call in step.get("tool_calls") or []:
            if call["function_name"] == "submit":
                continue
            found.append(
                {"id": call["tool_call_id"], "tool": call["function_name"], "args": call["arguments"], "output": outputs.get(call["tool_call_id"], "")}
            )
    return found


def buckets(sequence: list[dict[str, Any]]) -> list[str]:
    """Each call's bucket, by what came before it in the run."""
    labels = []
    seen: list[tuple[dict[str, Any], int]] = []  # earlier calls and their position
    writes: list[tuple[int, frozenset[str], bool]] = []  # position, resources, flushes everything
    for at, call in enumerate(sequence):
        found = effects(call["tool"], call["args"])
        if found.kind != "read":
            writes.append((at, found.resources, found.kind == "opaque" or IMPLICIT in found.resources))
            labels.append("first")
            seen.append((call, at))
            continue
        key = call_key(call["tool"], call["args"])
        same = [pos for earlier, pos in seen if earlier["tool"] == call["tool"] and call_key(earlier["tool"], earlier["args"]) == key]
        if same:
            last = same[-1]
            written = any(
                last < pos < at and (flush or (found.resources & resources and IMPLICIT not in found.resources))
                for pos, resources, flush in writes
            )
            if written:
                labels.append("legitimate repeat")
            elif any(json.dumps(sequence[pos]["args"]) == json.dumps(call["args"]) for pos in same):
                labels.append("exact repeat")
            else:
                labels.append("normalized repeat")
        else:
            signature = simhash(call["tool"], call["args"])
            near = any(
                earlier["tool"] == call["tool"] and (simhash(earlier["tool"], earlier["args"]) ^ signature).bit_count() <= NEAR
                for earlier, _ in seen
            )
            labels.append("near repeat" if near else "first")
        seen.append((call, at))
    return labels


def executed(sequence: list[dict[str, Any]]) -> int:
    return sum(not call["output"].startswith(CACHED) for call in sequence)


def reducible_executed(sequence: list[dict[str, Any]]) -> int:
    """Reducible repeats that actually ran (in a cache run, the ones the cache did not serve)."""
    labels = buckets(sequence)
    return sum(
        label in ("exact repeat", "normalized repeat") and not call["output"].startswith(CACHED)
        for call, label in zip(sequence, labels, strict=True)
    )


def sweep(sequence: list[dict[str, Any]], threshold: int) -> tuple[int, int]:
    """(calls served, served calls whose cached output differs from what the call really returned)."""
    cache = ToolCache(threshold=threshold)
    served = stale = 0
    for call in sequence:
        hit = cache.lookup(call["tool"], call["args"], 0)
        if hit is not None:
            served += 1
            stale += hit.entry.text != call["output"]
        else:
            cache.observe(call["tool"], call["args"], call["id"], call["output"], call["output"].startswith("Error"), 0)
    return served, stale


def metrics(run: dict[str, Any]) -> dict[str, Any]:
    trajectory = run["trajectory"]
    final = trajectory["final_metrics"] if trajectory else {}
    extra = final.get("extra", {})
    sequence = calls(trajectory)
    verdict = run["verdict"]
    if verdict is not None and verdict.get("valid"):
        failure = ""
    elif verdict is not None:
        failure = f"verifier: {verdict.get('message', '')}"
    elif trajectory is None:
        tail = run.get("stderr_tail", "").strip().splitlines()
        failure = f"no trajectory: {tail[-1] if tail else 'run crashed'}"
    else:
        failure = f"no submission (stop: {extra.get('stop_reason', '?')})"
    return {
        "success": bool(verdict and verdict.get("valid")),
        "failure": failure,
        "input": final.get("total_prompt_tokens", 0),
        "output": final.get("total_completion_tokens", 0),
        "cached": final.get("total_cached_tokens", 0),
        "latency": run.get("wall_seconds") or (extra.get("model_seconds", 0) + extra.get("tool_seconds", 0)),
        "calls": len(sequence),
        "executed": executed(sequence),
        "reducible": reducible_executed(sequence),
        "buckets": Counter(buckets(sequence)),
        "sequence": sequence,
    }


def mean(values: list[float]) -> str:
    if not values:
        return "-"
    if len(values) == 1:
        return f"{values[0]:.1f}"
    return f"{statistics.mean(values):.1f} ± {statistics.stdev(values):.1f}"


def main(runs: Path, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    loaded = load(runs)
    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for run in loaded:
        groups[(run["model"], run["task"], run["arm"])].append(metrics(run))
    models = sorted({m for m, _, _ in groups})
    tasks = list(dict.fromkeys(t for _, t, _ in sorted(groups, key=lambda k: k[1])))

    lines = ["# Section 0: the baseline harness on each task and model", ""]
    for task in tasks:
        lines += [f"## {task}", "", "| Model | Trial | Cached tokens | Input tokens | Output tokens | Success | Failure: where and why | Latency (s) |", "|---|---|---|---|---|---|---|---|"]
        for model in models:
            for trial, m in enumerate(groups.get((model, task, "baseline"), []), 1):
                lines.append(
                    f"| {model} | {trial} | {m['cached']} | {m['input']} | {m['output']} | {'yes' if m['success'] else 'no'} | {m['failure'] or '-'} | {m['latency']:.1f} |"
                )
        lines.append("")
    (out / "section0.md").write_text("\n".join(lines), encoding="utf-8")

    rows = []
    lines = ["# Baseline vs tool cache, same model, same inputs", ""]
    for model in models:
        lines += [f"## {model}", "", "| Task | Arm | Trials | Success | Tool calls executed | Reducible repeats executed | Input tokens | Latency (s) |", "|---|---|---|---|---|---|---|---|"]
        for task in tasks:
            for arm in ("baseline", "cache"):
                group = groups.get((model, task, arm), [])
                if not group:
                    continue
                row = {
                    "model": model,
                    "task": task,
                    "arm": arm,
                    "trials": len(group),
                    "success_rate": sum(m["success"] for m in group) / len(group),
                    "executed": statistics.mean(m["executed"] for m in group),
                    "reducible": statistics.mean(m["reducible"] for m in group),
                    "input": statistics.mean(m["input"] for m in group),
                    "latency": statistics.mean(m["latency"] for m in group),
                }
                rows.append(row)
                lines.append(
                    f"| {task} | {arm} | {len(group)} | {sum(m['success'] for m in group)}/{len(group)} | {mean([m['executed'] for m in group])}"
                    f" | {mean([m['reducible'] for m in group])} | {mean([m['input'] for m in group])} | {mean([m['latency'] for m in group])} |"
                )
        lines.append("")
    (out / "comparison.md").write_text("\n".join(lines), encoding="utf-8")
    if rows:
        with (out / "comparison.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

    lines = ["# Tool calls of the baseline runs, by bucket", "", "| Model | Task | Calls | " + " | ".join(BUCKETS) + " | Reducible share |", "|---|---|---|" + "---|" * len(BUCKETS) + "---|"]
    for model in models:
        for task in tasks:
            total = Counter()
            for m in groups.get((model, task, "baseline"), []):
                total.update(m["buckets"])
            n = sum(total.values())
            if n:
                reducible = total["exact repeat"] + total["normalized repeat"]
                lines.append(f"| {model} | {task} | {n} | " + " | ".join(str(total[b]) for b in BUCKETS) + f" | {reducible / n:.0%} |")
    (out / "buckets.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    baseline_runs = [m for (model, task, arm), group in groups.items() if arm == "baseline" for m in group]
    points = []
    for threshold in THRESHOLDS:
        served = stale = 0
        for m in baseline_runs:
            s, f = sweep(m["sequence"], threshold)
            served, stale = served + s, stale + f
        total = sum(len(m["sequence"]) for m in baseline_runs)
        points.append((threshold, served, stale, total))
    lines = ["# Near-repeat threshold sweep, replayed over the baseline trajectories", "", "| Threshold (bits) | Calls served | Share of all calls | False serves | False-serve rate |", "|---|---|---|---|---|"]
    for threshold, served, stale, total in points:
        lines.append(f"| {threshold} | {served} | {served / total if total else 0:.1%} | {stale} | {stale / served if served else 0:.1%} |")
    (out / "sweep.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    fig, ax = plt.subplots(figsize=(5.5, 3.6))
    ax.plot([p[0] for p in points], [p[1] / p[3] * 100 if p[3] else 0 for p in points], marker="o", label="calls served by the cache (%)")
    ax.plot([p[0] for p in points], [p[2] / p[1] * 100 if p[1] else 0 for p in points], marker="s", label="served calls that were stale (%)")
    ax.set_xlabel("near-repeat threshold (SimHash bits)")
    ax.set_ylabel("%")
    ax.legend(frameon=False)
    ax.set_title("Repeats removed vs stale serves")
    fig.tight_layout()
    fig.savefig(out / "sweep.png", dpi=200)
    plt.close(fig)

    fig, axes = plt.subplots(1, len(models), figsize=(max(5.5, 4.5 * len(models)), 3.8), squeeze=False)
    for ax, model in zip(axes[0], models, strict=True):
        width = 0.38
        for offset, arm in ((-width / 2, "baseline"), (width / 2, "cache")):
            values = [statistics.mean(m["reducible"] for m in groups.get((model, t, arm), [])) if groups.get((model, t, arm)) else 0 for t in tasks]
            ax.bar([i + offset for i in range(len(tasks))], values, width, label=arm)
        ax.set_xticks(range(len(tasks)), tasks, rotation=25, ha="right")
        ax.set_ylabel("reducible repeats executed per run")
        ax.set_title(model)
        ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(out / "main.png", dpi=200)
    plt.close(fig)
    print("\n".join((out / name).read_text() for name in ("comparison.md", "buckets.md", "sweep.md")))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
