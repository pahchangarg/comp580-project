"""The five tasks of the evaluation: which plugin, which task, and the inputs every run uses."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGINS = ROOT / "plugins"

# name -> (plugin folder, task id, contract input class, arguments)
TASKS = {
    "near-duplicates": ("tc-near-duplicates", "find-near-duplicates", "FindInput", {"seed": 3, "threshold": 0.5}),
    "heavy-hitters": ("tc-heavy-hitters", "find-heavy-hitters", "HittersInput", {"seed": 6, "threshold_percent": 5}),
    "bloom-filter": ("tc-bloom-builder", "build-bloom-filter", "TaskInput", {"seed": 8, "target_fpr": 0.01, "path": "filter.json"}),
    "distinct-users": ("tc-distinct-users", "count-distinct-users", "LogInput", {"seed": 9}),
    "min-cut": ("tc-min-cut", "find-min-cut", "GraphInput", {"seed": 11}),
}
