#!/usr/bin/env python3
"""Check documentation, reproducibility copies, ignored artifacts and final delivery."""
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess
from datetime import datetime, timezone

EXT=Path(__file__).resolve().parents[1]
BASE=EXT.parent/"sprint_20261014"
PROJECT=EXT.parents[1]
REPO=PROJECT.parent
checks=[]
def check(name,ok,**details):
    checks.append(dict(check=name,status="PASS" if ok else "FAIL",**details))
    if not ok:raise AssertionError(name)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
docs=[PROJECT/"README.md",EXT.parent/"EXPERIMENT_REPORT.md",EXT.parent/"MODIFIED_FILES.md",EXT/"figures/CAPTIONS.md"]
links=0
for doc in docs:
    broken=[]
    for href in re.findall(r"\]\(([^)]+)\)",doc.read_text()):
        if href.startswith(("http:","https:","#")):continue
        target=href.split("#")[0]
        links+=1
        if not (doc.parent/target).exists():broken.append(href)
    check("relative_links_"+doc.name,not broken,broken=broken)
for source in (EXT/"scripts").glob("*.py"):ast.parse(source.read_text())
check("all_extension_scripts_parse",True)
manifest=json.loads((EXT/"provenance/frozen_baseline_artifact_sha256.json").read_text())
check("frozen_baseline_still_unchanged",all(sha(BASE/p)==h for p,h in manifest.items()),files=len(manifest))
cfg=json.loads((BASE/"experiment_config.json").read_text())
for seed in (20261015,20261016,20261017,20261018):
    copy=EXT/"provenance/verified_seed_reproduction"/str(seed)
    expected=dict(cfg,seed=seed)
    check("reproduction_config_"+str(seed),json.loads((copy/"experiment_config.json").read_text())==expected)
    for trial in cfg["trials"]:
        if trial["split"]=="pilot" or trial["id"] in cfg.get("excluded_trials",{}):continue
        folder=copy/"data"/trial["id"]
        if trial["split"]=="test":
            check("reproduction_test_metadata_only_"+str(seed)+"_"+trial["id"],
                  {p.name for p in folder.iterdir()}=={"metadata.json"})
        else:
            check("reproduction_dataset_hash_"+str(seed)+"_"+trial["id"],
                  sha(folder/"synchronized.npz")==sha(BASE/"data"/trial["id"]/"synchronized.npz"))
def ignored(path):
    return subprocess.run(["git","check-ignore","-q",str(path.relative_to(REPO))],cwd=REPO).returncode==0
protected=[BASE/".venv/bin/python",BASE/"models/M3.pt",EXT/"seeds/20261015/models/M4.pt",
           EXT/"seeds/20261015/data/train_straight_1/gt.csv",
           EXT/"provenance/verified_seed_reproduction/20261015/data/train_straight_1/gt.csv",
           PROJECT/"experiments/bags/placeholder.mcap",PROJECT/".env",PROJECT/"ros2_ws/build/placeholder"]
check("large_generated_and_sensitive_paths_ignored",all(ignored(p) for p in protected))
publish=[PROJECT/"README.md",EXT/"tables/physical_summary.csv",EXT/"control/data/control_straight_1/gt.csv",BASE/"data/test_straight_1/gt.csv"]
check("documentation_and_original_measurements_not_ignored",all(not ignored(p) for p in publish))
pdfs=list((BASE/"figures").glob("*.pdf"))+list((EXT/"figures").glob("*.pdf"))
check("nine_figure_pdf_png_pairs",len(pdfs)==9 and all(p.with_suffix(".png").exists() for p in pdfs))
check("no_type3_fonts_in_publication_pdfs",all(b"/Subtype /Type3" not in p.read_bytes() for p in pdfs))
for env in ("control","low_friction"):
    check("empty_final_graph_"+env,(EXT/env/"logs/graph_after_shutdown.txt").read_text().strip()=="")
    for folder in (EXT/env/"data").iterdir():
        check("physical_recording_audited_"+folder.name,
              json.loads((folder/"synchronization_audit.json").read_text())["status"]=="PASS")
raw_count=sum(1 for root in (BASE/"data",EXT/"control/data",EXT/"low_friction/data") for _ in root.glob("*/metadata.json"))
check("forty_raw_recordings_preserved",raw_count==40,recordings=raw_count)
for name in ("extended_faults.tex","physical_friction.tex","multiseed.tex"):
    check("paper_table_"+name,(EXT/"tables"/name).stat().st_size>100)
scientific=json.loads((EXT/"logs/integrity_audit.json").read_text())
check("scientific_integrity_passed",scientific["status"]=="PASS",checks=scientific["check_count"])
check("extension_numeric_tests_passed","\nOK\n" in (EXT/"logs/numerical_tests_after.txt").read_text())
result=dict(status="PASS",generated_utc=datetime.now(timezone.utc).isoformat(),
            checks=checks,check_count=len(checks),relative_links_checked=links,
            scientific_checks=scientific["check_count"],raw_recordings=raw_count,
            figure_pairs=len(pdfs),commit_or_push_performed=False)
(EXT/"logs/delivery_audit.json").write_text(json.dumps(result,indent=2))
files={}
for subtree in ("scripts","tables","figures","encoder_faults","control/data","low_friction/data"):
    for p in sorted((EXT/subtree).rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:files[str(p.relative_to(EXT))]=sha(p)
for p in (EXT/"seeds").glob("*/*"):
    if p.is_file():files[str(p.relative_to(EXT))]=sha(p)
for sub in ("models","logs"):
    for p in (EXT/"seeds").glob("*/"+sub+"/*"):
        if p.is_file():files[str(p.relative_to(EXT))]=sha(p)
for name in ("protocol.json","control/experiment_config.json","low_friction/experiment_config.json",
             "control/worlds/empty.sdf","low_friction/worlds/empty.sdf"):
    files[name]=sha(EXT/name)
(EXT/"artifact_sha256.json").write_text(json.dumps(files,indent=2))
summary={k:v for k,v in result.items() if k!="checks"}
summary["artifact_files"]=len(files)
print(json.dumps(summary,indent=2))
