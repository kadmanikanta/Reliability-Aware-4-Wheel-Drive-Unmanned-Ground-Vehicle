#!/usr/bin/env python3
"""Check the review text against stored prediction arrays and experiment tables."""
import csv, hashlib, json, re, shutil
from pathlib import Path
import numpy as np
import pymupdf
P=Path(__file__).resolve().parent
R=P.parents[1]
B=R/"sprint_20261014"
E=R/"robustness_20261014"
checks=[]
sources={}
def record(path):
    sources[str(path.relative_to(R))]=hashlib.sha256(path.read_bytes()).hexdigest()
def rows(path):
    record(path)
    with path.open() as f:return list(csv.DictReader(f))
def check(name,condition,detail=None):
    checks.append(dict(name=name,passed=bool(condition),detail=detail))
def pooled(paths,method):
    arrays=[]
    for path in paths:
        record(path)
        with np.load(path) as d:
            arrays.append(np.sum((d[method][:,:2]-d["gt"][:,:2])**2,axis=1))
    return float(np.sqrt(np.mean(np.concatenate(arrays))))
base=rows(B/"tables/summary_metrics.csv")
per=rows(B/"tables/per_trial_metrics.csv")
phys=rows(E/"tables/physical_summary.csv")
physical_per=rows(E/"tables/physical_per_trial.csv")
seeds=rows(E/"tables/multiseed_summary.csv")
seed_per=rows(E/"tables/multiseed_per_seed.csv")
metrics={}
ids=sorted({r["trial"] for r in per if r["condition"]=="C3"})
check("C3 has nine held-out trajectories",len(ids)==9)
for method in ["M2","M3","M4"]:
    val=pooled([B/"data"/i/"evaluation_C3.npz" for i in ids],method)
    tab=next(float(r["position_rmse_m"]) for r in base if r["condition"]=="C3" and r["method"]==method)
    check("C3 predictions match summary "+method,abs(val-tab)<1e-12,dict(recomputed=val,table=tab))
    metrics["C3_"+method]=val
ids=sorted({r["trial"] for r in physical_per if r["environment"]=="low_friction"})
check("Low friction has nine held-out trajectories",len(ids)==9)
for method in ["M2","M3","M4"]:
    val=pooled([E/"low_friction/data"/i/"evaluation_physical.npz" for i in ids],method)
    tab=next(float(r["position_rmse_m"]) for r in phys if r["environment"]=="low_friction" and r["method"]==method)
    check("Physical predictions match summary "+method,abs(val-tab)<1e-12,dict(recomputed=val,table=tab))
    metrics["physical_"+method]=val
tex=(P/"sections_I_III.tex").read_text()
abstract=tex.split(r"\begin{abstract}")[1].split(r"\end{abstract}")[0]
plain=abstract.replace(r"\pm"," ± ").replace("~"," ").replace("$","").replace("--","-")
count=len(plain.split())
check("Abstract at most 200 whitespace-delimited words",count<=200,count)
for label,val in metrics.items():
    check("Abstract contains rounded "+label,f"{val:.4f}" in abstract)
for method in ["M3","M4"]:
    s=next(r for r in seeds if r["condition"]=="C3" and r["method"]==method)
    values=[float(r["position_rmse_m"]) for r in seed_per if r["condition"]=="C3" and r["method"]==method]
    check("Five seed values "+method,len(values)==5)
    mean=float(np.mean(values));sd=float(np.std(values,ddof=1))
    check("Seed mean/SD "+method,abs(mean-float(s["position_rmse_mean_m"]))<1e-12 and abs(sd-float(s["position_rmse_std_m"]))<1e-12,dict(mean=mean,sd=sd))
    check("Abstract includes seed mean/SD "+method, f"{mean:.4f}"+r"\pm"+f"{sd:.4f}" in abstract)
configpath=B/"training_config.json";record(configpath)
config=json.loads(configpath.read_text())
check("Architecture 8-32-32-2",config["architecture"]==[8,32,32,2])
check("Parameter count 1410",sum((a+1)*b for a,b in zip(config["architecture"][:-1],config["architecture"][1:]))==1410)
split=config["split_manifest"]
check("Recording split 6/3/9",list(map(len,[split["train"],split["validation"],split["test"]]))==[6,3,9])
check("Disjoint recordings",len(set(sum(split.values(),[])))==18)
check("M3/M4 physics weights",config["physics_weight_M3"]==0 and config["physics_weight_M4"]==1)
for f in [B/"scripts/train.py",B/"scripts/evaluate.py",P/"sections_I_III.tex",P/"references.bib"]:record(f)
pdf=P/"build/sections_I_III.pdf"
doc=pymupdf.open(pdf)
alltext="\n".join(page.get_text() for page in doc)
check("Review PDF has three pages",len(doc)==3)
check("All requested review sections present",all(x in alltext for x in ["I. INTRODUCTION","II. RELATED WORK","III. ESTIMATION AND LEARNING"]))
check("No later section drafted",r"\section{Experimental Protocol}" not in tex)
log=(P/"build/sections_I_III.log").read_text()
check("No overflow, missing characters, or unresolved references",not any(s in log for s in ["Overfull","Missing character","undefined references","undefined on input"]))
bbl=(P/"build/sections_I_III.bbl").read_text()
check("Nine resolved bibliography entries",bbl.count(r"\bibitem")==9)
fonts={font[0]:font for page in doc for font in page.get_fonts()}
check("All PDF fonts embedded",all(bool(doc.extract_font(x)[3]) for x in fonts))
for i,page in enumerate(doc):
    rect=page.rect
    check("Page text bounds "+str(i+1),all(b[0]>=0 and b[1]>=0 and b[2]<=rect.width+.1 and b[3]<=rect.height+.1 for b in page.get_text("blocks")))
check("Source Word manuscript exists",Path("/mnt/c/Users/MANI/Downloads/IHCSP_6WD_Updated_Manuscript.docx").exists())
report=dict(scope="Abstract and Sections I–III review checkpoint; not the completed six-page manuscript",checks=checks,passed=sum(c["passed"] for c in checks),total=len(checks),abstract_word_count=count,pdf_pages=len(doc),metrics=metrics)
(P/"logs/verification.json").write_text(json.dumps(report,indent=2))
(P/"logs/source_sha256.json").write_text(json.dumps(sources,indent=2,sort_keys=True))
print(json.dumps(report,indent=2))
assert all(c["passed"] for c in checks),"Review checks failed"
shutil.copyfile(pdf,P/"Sections_I_III_Review.pdf")
