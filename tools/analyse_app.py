# Links recorded pages to the app's routes, templates and source files (runs inside the app's venv)
import os, sys, json, glob, coverage
sys.path.insert(0, os.getcwd())
from urllib.parse import urlparse
from jinja2 import meta
DATA = sys.argv[1]; APPDIR = os.getcwd()
from app import create_app
app = create_app()
adapter = app.url_map.bind("127.0.0.1")

def endpoint(url):
    for method in ("GET", "POST"):
        try:
            return adapter.match(urlparse(url).path, method=method)[0]
        except Exception:
            pass
    return "unknown"

def rel(p):
    return os.path.relpath(p, APPDIR).replace("\\", "/")

def template_closure(name, out):
    if name in out: return
    src, filename, _ = app.jinja_env.loader.get_source(app.jinja_env, name)
    out[name] = rel(filename)
    for ref in meta.find_referenced_templates(app.jinja_env.parse(src)):
        if ref: template_closure(ref, out)

# 1. endpoint of every recorded page and navigation-menu link
urls = set()
for f in glob.glob(os.path.join(DATA, "traces", "*.json")):
    for s in json.load(open(f, encoding="utf-8"))["steps"]:
        urls.add(s["url"])
        if s.get("target"): urls.add(s["target"])
        for _, href in s["nav"]:
            urls.add("http://127.0.0.1" + href if href.startswith("/") else href)
endpoints = {u: endpoint(u) for u in urls}

# 2. files executed for each endpoint (coverage contexts) + files run only at start-up
art = {}
startup = set()
cd = coverage.CoverageData(basename=os.path.join(DATA, ".coverage")); cd.read()
for f in cd.measured_files():
    ctxs = set()
    for ln, cs in (cd.contexts_by_lineno(f) or {}).items():
        ctxs.update(cs)
    named = [c for c in ctxs if c]
    for c in named:
        art.setdefault(c, set()).add(rel(f))
    if not named:
        startup.add(rel(f))

# 3. templates rendered for each endpoint, including base templates they extend
tl = json.load(open(os.path.join(DATA, "templates.json")))
for ep, names in tl.items():
    closure = {}
    for n in names: template_closure(n, closure)
    art.setdefault(ep, set()).update(closure.values())

json.dump({"endpoints": endpoints,
           "artefacts": {k: sorted(v) for k, v in art.items()},
           "startup_only": sorted(startup)},
          open(os.path.join(DATA, "analysis.json"), "w"), indent=1)
print("analysis ok")
