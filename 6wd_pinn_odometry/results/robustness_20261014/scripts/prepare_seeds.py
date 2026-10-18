#!/usr/bin/env python3
"""Rebuild disposable training copies, with test measurements deliberately absent."""
import argparse
import json
from pathlib import Path
import shutil

p=argparse.ArgumentParser()
p.add_argument("--destination", type=Path, required=True)
a=p.parse_args()
base=Path(__file__).resolve().parents[2]/"sprint_20261014"
config=json.loads((base/"experiment_config.json").read_text())
a.destination.mkdir(parents=True,exist_ok=False)
for seed in (20261015,20261016,20261017,20261018):
    run=a.destination/str(seed)
    for folder in ("data","logs","figures","models","tables"):
        (run/folder).mkdir(parents=True,exist_ok=False)
    seeded=dict(config, seed=seed)
    (run/"experiment_config.json").write_text(json.dumps(seeded,indent=2))
    for trial in config["trials"]:
        if trial["split"]=="pilot" or trial["id"] in config.get("excluded_trials",{}):
            continue
        original=base/"data"/trial["id"]
        target=run/"data"/trial["id"]
        if trial["split"]=="test":
            target.mkdir()
            shutil.copy2(original/"metadata.json",target/"metadata.json")
        else:
            shutil.copytree(original,target)
print("Prepared four seed datasets; test folders contain metadata only.")
