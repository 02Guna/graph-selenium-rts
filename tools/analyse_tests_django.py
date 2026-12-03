# Per-test files for the change-based baseline C2 (Django; runs in the app's venv)
import os, sys, json, coverage
DATA = sys.argv[1]; APPDIR = os.getcwd()
def rel(p): return os.path.relpath(p, APPDIR).replace("\\", "/")
per = {}
cd = coverage.CoverageData(basename=os.path.join(DATA, ".coverage")); cd.read()
for f in cd.measured_files():
    ctx = set()
    for ln, cs in (cd.contexts_by_lineno(f) or {}).items(): ctx.update(cs)
    for c in ctx:
        if c: per.setdefault(c, set()).add(rel(f))
for t, files in json.load(open(os.path.join(DATA, "templates.json"))).items():
    if t: per.setdefault(t, set()).update(files)
json.dump({k: sorted(v) for k, v in per.items()}, open(os.path.join(DATA, "per_test_files.json"), "w"), indent=1)
print("per-test ok", len(per))
