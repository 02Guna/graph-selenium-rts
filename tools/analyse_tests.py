# Per-test files for the change-based baseline C2 (runs inside the app's venv)
import os, sys, json, coverage
sys.path.insert(0, os.getcwd())
from jinja2 import meta
DATA = sys.argv[1]; APPDIR = os.getcwd()
from app import create_app
app = create_app()
def rel(p): return os.path.relpath(p, APPDIR).replace("\\", "/")
def closure(name, out):
    if name in out: return
    src, filename, _ = app.jinja_env.loader.get_source(app.jinja_env, name)
    out[name] = rel(filename)
    for r in meta.find_referenced_templates(app.jinja_env.parse(src)):
        if r: closure(r, out)
per = {}
cd = coverage.CoverageData(basename=os.path.join(DATA, ".coverage")); cd.read()
for f in cd.measured_files():
    ctx = set()
    for ln, cs in (cd.contexts_by_lineno(f) or {}).items(): ctx.update(cs)
    for c in ctx:
        if c: per.setdefault(c, set()).add(rel(f))
for t, names in json.load(open(os.path.join(DATA, "templates.json"))).items():
    out = {}
    for n in names: closure(n, out)
    if t: per.setdefault(t, set()).update(out.values())
json.dump({k: sorted(v) for k, v in per.items()}, open(os.path.join(DATA, "per_test_files.json"), "w"), indent=1)
print("per-test ok", len(per))
