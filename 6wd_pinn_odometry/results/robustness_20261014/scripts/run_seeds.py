from pathlib import Path
import subprocess
import sys
root=Path(__file__).resolve().parents[1]
for seed in (20261015,20261016,20261017,20261018):
    run=root/"seeds"/str(seed)
    if (run/"logs/training_summary.json").exists():
        raise RuntimeError("Refusing to replace trained seed "+str(seed))
    print("TRAINING SEED",seed,flush=True)
    with (run/"logs/training_console.txt").open("w") as log:
        subprocess.run([sys.executable,str(root/"scripts/train_seed.py"),
                        "--run",str(run),"--epochs","120","--physics-weight","1.0"],
                       stdout=log,stderr=subprocess.STDOUT,check=True)
    print("COMPLETE SEED",seed,flush=True)
