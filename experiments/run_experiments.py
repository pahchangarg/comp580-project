"""Run every task with each model, with the tool cache off (baseline) and on, a few trials each.

Each run is NanoAgent's own `nanoagent plugin agent` on OpenRouter: same model, same task input,
same settings; the only difference between the arms is `harness.tool_cache`. Runs go to
<out>/<model>/<task>/<arm>/<trial>/, each with NanoAgent's run folder (messages.json, verdict.json,
result.json ...) plus summary.json with the wall-clock time.

    OPENROUTER_API_KEY=... nanoagent/.venv/bin/python experiments/run_experiments.py runs \
        --models deepseek/deepseek-v4-flash --trials 3
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from tasks import PLUGINS, TASKS

ARMS = {"baseline": False, "cache": True}

CONFIG = """_ > nanoagent.cli.plugin.PluginOpenRouterAgentConfig:
plugin: {plugin}
task: {task}
arguments: {arguments}
inputs: []
timeout: 120.0
llm > nanoagent.llm.openrouter.OpenRouterConfig:
  model: {model}
  max_tokens: null
  temperature: {temperature}
  max_attempts: 3
  read_timeout: 180.0
  input_price: 0.0
  output_price: 0.0
harness > nanoagent.harness.nanoagent.NanoAgentConfig:
  max_steps: {max_steps}
  cost_limit: null
  token_limit: null
  context_window: null
  hooks: []
  skills: null
  context_files: []
  events: null
  tool_cache: {tool_cache}
  tool_cache_threshold: 0
  tool_cache_audit: false
"""


def run(nanoagent: Path, out: Path, model: str, name: str, arm: str, trial: int, temperature: float, max_steps: int) -> None:
    folder, task, input_class, arguments = TASKS[name]
    home = out / model.replace("/", "__") / name / arm / str(trial)
    if (home / "summary.json").is_file():
        return  # already done: reruns resume
    configs = out / "_configs" / model.replace("/", "__") / name / arm / str(trial)
    configs.mkdir(parents=True, exist_ok=True)
    (configs / "arguments.json").write_text(json.dumps({"_": f"contract.{input_class}", **arguments}), encoding="utf-8")
    (configs / "run.yaml").write_text(
        CONFIG.format(
            plugin=PLUGINS / folder,
            task=task,
            arguments=configs / "arguments.json",
            model=model,
            temperature=temperature,
            max_steps=max_steps,
            tool_cache=str(ARMS[arm]).lower(),
        ),
        encoding="utf-8",
    )
    started = time.monotonic()
    done = subprocess.run(
        [str(nanoagent), "plugin", "agent", f"config={configs / 'run.yaml'}", f"home={home}"],
        capture_output=True,
        text=True,
    )
    wall = time.monotonic() - started
    home.mkdir(parents=True, exist_ok=True)
    (home / "summary.json").write_text(
        json.dumps({"model": model, "task": name, "arm": arm, "trial": trial, "exit": done.returncode, "wall_seconds": wall,
                    "stderr_tail": done.stderr[-2000:]}, indent=2),
        encoding="utf-8",
    )  # fmt: skip
    print(f"{model} {name} {arm} #{trial}: exit {done.returncode}, {wall:.1f}s", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--models", nargs="+", required=True)
    parser.add_argument("--tasks", nargs="+", default=list(TASKS))
    parser.add_argument("--trials", type=int, default=3)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--max-steps", type=int, default=60)
    parser.add_argument("--nanoagent", type=Path, default=Path(sys.executable).with_name("nanoagent"))
    args = parser.parse_args()
    if "OPENROUTER_API_KEY" not in os.environ:
        raise SystemExit("set OPENROUTER_API_KEY")
    # Trials outermost and arms alternating, so drift in the provider over time hits both arms alike.
    for trial in range(1, args.trials + 1):
        for model in args.models:
            for name in args.tasks:
                for arm in ARMS:
                    run(args.nanoagent, args.out.resolve(), model, name, arm, trial, args.temperature, args.max_steps)


if __name__ == "__main__":
    main()
