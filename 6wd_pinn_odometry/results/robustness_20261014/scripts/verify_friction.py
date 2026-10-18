#!/usr/bin/env python3
"""Verify the runtime ground model and loaded physics library."""
import argparse
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

p=argparse.ArgumentParser()
p.add_argument("--run",type=Path,required=True)
a=p.parse_args()
raw=(a.run/"logs/runtime_world.sdf").read_text()
# Gazebo emits an unescaped <urdf-string> URI for the spawned model.
# Preserve the original response; parse only the independently valid ground model.
match=re.search(r"<model name=['\"]ground_plane['\"]>.*?</model>",raw,re.S)
if not match: raise RuntimeError("Ground model missing in runtime export")
(a.run/"logs/runtime_ground_model.xml").write_text(match.group(0))
model=ET.fromstring(match.group(0))
ode=model.find("./link/collision/surface/friction/ode")
mu=float(ode.findtext("mu"));mu2=float(ode.findtext("mu2"))
config=json.loads((a.run/"experiment_config.json").read_text())
expected=config["physical_intervention"]["ground_mu"]
if mu!=expected or mu2!=expected: raise RuntimeError("Runtime friction mismatch")
engines=[]
for proc in Path("/proc").iterdir():
 if proc.name.isdigit():
  try:
   if b"gz sim" in (proc/"cmdline").read_bytes():
    maps=(proc/"maps").read_text()
    engines += [line.split()[-1] for line in maps.splitlines()
                if "libgz-physics" in line or "libdart" in line]
  except OSError: pass
if not any("dartsim" in x for x in engines): raise RuntimeError("DART plugin not identified")
evidence=dict(status="PASS",runtime_ground_mu=mu,runtime_ground_mu2=mu2,
              loaded_physics_libraries=sorted(set(engines)),
              source="Gazebo generate_world_sdf service and loaded server libraries",
              parsing_note="Ground model extracted separately; spawned URDF include URI is not XML-escaped by Gazebo")
(a.run/"logs/friction_verification.json").write_text(json.dumps(evidence,indent=2))
print(json.dumps(evidence,indent=2))
