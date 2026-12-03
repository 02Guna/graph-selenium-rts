# BAKERY STEP 4: Re-run the ONE run that was interrupted (B02, repetition 5, C2 took 3143 s)
# How to run: open in IDLE, then press F5. It takes about 5 minutes.
import os, sys, csv, shutil
from pathlib import Path
os.environ["EXP_APP"] = "bakerydemo"
os.environ["EXP_ONLY"] = "B02"
BASE = Path.home() / "Documents" / "dissertation"
CSV_FILE = BASE / "results" / "experiment_bakerydemo.csv"

shutil.copy(CSV_FILE, CSV_FILE.with_name("experiment_bakerydemo_before_rerun.csv"))   # keep a backup
rows = list(csv.DictReader(open(CSV_FILE, newline="")))
fields = list(rows[0].keys())
keep = [r for r in rows if not (r["scenario"] == "B02" and r["rep"] == "5" and r["config"] == "C2")]
print("Removed %d interrupted run(s)" % (len(rows) - len(keep)))
with open(CSV_FILE, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(keep)

sys.path.insert(0, str(BASE / "tools"))
import importlib
for mod in ("profiles", "runner_common", "selector", "planner", "record", "mutants_bakerydemo", "experiment"):
    if mod in sys.modules: importlib.reload(sys.modules[mod])
import experiment
experiment.main()            # runs only what is missing: B02 repetition 5, C2
print("\nRE-RUN FINISHED  :)   Send me results\\experiment_bakerydemo.csv again")
