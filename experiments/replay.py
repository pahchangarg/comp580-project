"""Offline end-to-end check, no LLM: a scripted agent replays a repetitive call sequence on each task.

Each task runs through NanoAgent's real plugin path (plugin process, per-call verification, the
task's verifier) three times with the same script: cache off, cache on, and cache on with audit
(every served call also runs, and a stale serve is counted). The script submits the reference
answer, so every run must pass its verifier; what differs is how many tool calls execute and how
many observation characters reach the model. Each run's trajectory goes to
<output folder>/runs/scripted/<task>/<arm>/1/, the layout analyze.py reads.

    nanoagent/.venv/bin/python experiments/replay.py <output folder>
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from typing import Any

from nanoagent.core.agent import Agent, Reply, ToolCall
from nanoagent.plugin import load_manifest
from nanoagent.plugin.runtime import call_tool_async
from nanoagent.plugin.tasks import run_task
from nanoagent.trajectory.atif import to_atif

from tasks import PLUGINS, TASKS


def script(name: str, args: dict[str, Any], ref: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """A repetitive but plausible agent: it re-reads what it already saw, as real agents do."""
    seed = args["seed"]
    if name == "min-cut":
        calls = [("graph_summary", {"seed": seed})]
        calls += [("neighbors", {"seed": seed, "node": n}) for n in range(12)]
        calls += [("neighbors", {"seed": seed, "node": n}) for n in (ref["side"][0], 0, 5)]
        calls += [("graph_summary", {"seed": seed}), ("cut_weight", {"seed": seed, "side": ref["side"]})]
        calls += [("cut_weight", {"seed": seed, "side": ref["side"]})]
    elif name == "distinct-users":
        shards, days = ["central", "east", "west"], ["2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05", "2026-11-06"]
        calls = [("list_shards", {"seed": seed})]
        calls += [("read_shard", {"seed": seed, "shard": s, "day": d}) for d in days for s in shards]
        calls += [("list_shards", {"seed": seed})]
        calls += [("read_shard", {"seed": seed, "shard": s, "day": d}) for d in days[:2] for s in shards[:2]]
    elif name == "heavy-hitters":
        calls = [("stream_info", {"seed": seed})]
        for page in range(8):
            calls.append(("count_page", {"seed": seed, "page": page}))
            if page % 2 == 1:
                calls.append(("read_tally", {"path": "tally.json"}) if page > 1 else ("stream_info", {"seed": seed}))
                calls.append(("record_tally", {"path": "tally.json", "items": [{"item": "fig", "count": page}]}))
        calls += [("read_tally", {"path": "tally.json"}), ("read_tally", {"path": "tally.json"})]
        calls += [("count_page", {"seed": seed, "page": 0}), ("count_page", {"seed": seed, "page": 3}), ("stream_info", {"seed": seed})]
    elif name == "near-duplicates":
        ids = [f"d{n:02d}" for n in range(10)]
        calls = [("list_documents", {"seed": seed})]
        calls += [("read_document", {"seed": seed, "doc_id": d}) for d in ids]
        for pair in ref["pairs"]:
            calls.append(("read_document", {"seed": seed, "doc_id": pair["doc_a"]}))
            calls.append(("read_document", {"seed": seed, "doc_id": pair["doc_b"]}))
            calls.append(("compare_documents", {"seed": seed, "doc_a": pair["doc_a"], "doc_b": pair["doc_b"]}))
        calls += [("compare_documents", {"seed": seed, "doc_a": "d00", "doc_b": "d01"}), ("list_documents", {"seed": seed})]
        first = ref["pairs"][0]
        calls += [("compare_documents", {"seed": seed, "doc_a": first["doc_b"], "doc_b": first["doc_a"]})]
    elif name == "bloom-filter":
        path = args["path"]
        calls = [("key_count", {"seed": seed}), ("bloom_parameters", {"keys": 1, "target_fpr": args["target_fpr"]})]
        calls += [("build_filter", {"seed": seed, "bits": 512, "hashes": 1, "path": path})]
        calls += [("check_members", {"seed": seed, "path": path}), ("measure_fpr", {"seed": seed, "path": path})]
        calls += [("key_count", {"seed": seed})]
        calls += [("build_filter", {"seed": seed, "bits": ref["bits"], "hashes": ref["hashes"], "path": path})]
        calls += [("check_members", {"seed": seed, "path": path}), ("measure_fpr", {"seed": seed, "path": path})]
        calls += [("measure_fpr", {"seed": seed, "path": path}), ("key_count", {"seed": seed})]
    else:
        raise ValueError(name)
    return [*calls, ("submit", ref)]


class Replay:
    """A model that makes the scripted calls, one per turn."""

    def __init__(self, calls: list[tuple[str, dict[str, Any]]]) -> None:
        self.calls = calls

    async def query(self, messages, tools, on_delta=None, **_):
        turn = sum(1 for message in messages if message["role"] == "assistant")
        if turn == len(self.calls):
            return Reply(content="submitted")
        name, args = self.calls[turn]
        return Reply(content=None, tool_calls=[ToolCall(f"call-{turn}", name, json.dumps(args))])


async def run_one(name: str, arm: str, out: Path) -> dict[str, Any]:
    folder, task_id, _input, args = TASKS[name]
    manifest = load_manifest(PLUGINS / folder)
    task = manifest.task(task_id)
    reference_ws = out / name / "reference"
    reference_ws.mkdir(parents=True, exist_ok=True)
    reference = await call_tool_async(manifest, task.reference, args, workspace=reference_ws, timeout=120)
    calls = script(name, args, reference)
    workspace = out / name / arm
    workspace.mkdir(parents=True, exist_ok=True)

    def make_agent(system_prompt: str) -> Agent:
        return Agent(
            Replay(calls),
            [],
            system_prompt=system_prompt,
            max_steps=len(calls) + 2,
            tool_cache=arm != "baseline",
            tool_cache_audit=arm == "audit",
        )

    outcome = await run_task(
        manifest, task, args, workspace, make_agent=make_agent, make_decider=None, timeout=120,
        on_event=lambda kind, data: None, stage=lambda folder: None,
    )  # fmt: skip
    # The same run-folder files a real run writes, so analyze.py reads both alike.
    home = out / "runs" / "scripted" / name / arm / "1"
    home.mkdir(parents=True, exist_ok=True)
    trajectory = to_atif(outcome.agent, session_id=f"{name}-{arm}", harness="nanoagent", harness_version=None, model="scripted")
    (home / "messages.json").write_text(json.dumps(trajectory), encoding="utf-8")
    verdict = {"valid": outcome.verdict.valid, "score": outcome.verdict.score, "message": outcome.verdict.message}
    (home / "verdict.json").write_text(json.dumps(verdict), encoding="utf-8")
    (home / "summary.json").write_text(json.dumps({"model": "scripted", "task": name, "arm": arm, "trial": 1, "exit": 0}), encoding="utf-8")
    rows = outcome.agent.tool_calls
    observed = sum(len(str(row["output"])) for row in rows if row["name"] != "submit")
    cache = outcome.agent.tool_cache or {}
    return {
        "task": name,
        "arm": arm,
        "valid": outcome.verdict.valid,
        "message": outcome.verdict.message,
        "tool_calls": len(rows) - 1,
        "executed": len(rows) - 1 - cache.get("hits", 0) - cache.get("near_hits", 0) + cache.get("audited", 0),
        "served": cache.get("hits", 0) + cache.get("near_hits", 0),
        "evictions": cache.get("evictions", 0),
        "observation_chars": observed,
        "false_serves": cache.get("false_serves", 0),
    }


async def main(out: Path) -> None:
    rows = [await run_one(name, arm, out) for name in TASKS for arm in ("baseline", "cache", "audit")]
    (out / "replay.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    print(f"{'task':16} {'arm':9} {'valid':5} {'calls':>5} {'executed':>8} {'served':>6} {'evicted':>7} {'obs chars':>9} {'stale':>5}")
    for r in rows:
        print(
            f"{r['task']:16} {r['arm']:9} {r['valid']!s:5} {r['tool_calls']:>5} {r['executed']:>8} {r['served']:>6}"
            f" {r['evictions']:>7} {r['observation_chars']:>9} {r['false_serves']:>5}"
        )


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1]).resolve()))
