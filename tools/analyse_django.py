# Links recorded pages and transitions to views, templates and source files (Django; runs in the app's venv)
import os, sys, json, glob, coverage
sys.path.insert(0, os.getcwd())
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
DATA = sys.argv[1]; APPDIR = os.getcwd()
import django
django.setup()
from urllib.parse import urlparse
from django.test import RequestFactory
from django_keys import key_for
rf = RequestFactory()

def endpoint(url):
    try:
        path = urlparse(url).path or "/"
        return key_for(rf.get(path, HTTP_HOST="127.0.0.1"))
    except Exception:
        return "unknown"

def rel(p): return os.path.relpath(p, APPDIR).replace("\\", "/")

urls = set()
for f in glob.glob(os.path.join(DATA, "traces", "*.json")):
    for s in json.load(open(f, encoding="utf-8"))["steps"]:
        urls.add(s["url"])
        if s.get("target"): urls.add(s["target"])
        for _, href in s["nav"]:
            if href: urls.add("http://127.0.0.1" + href if href.startswith("/") else href)
endpoints = {u: endpoint(u) for u in urls}

art, startup = {}, set()
cd = coverage.CoverageData(basename=os.path.join(DATA, ".coverage")); cd.read()
for f in cd.measured_files():
    ctxs = set()
    for ln, cs in (cd.contexts_by_lineno(f) or {}).items(): ctxs.update(cs)
    named = [c for c in ctxs if c]
    for c in named: art.setdefault(c, set()).add(rel(f))
    if not named: startup.add(rel(f))
for k, files in json.load(open(os.path.join(DATA, "templates.json"))).items():
    if k: art.setdefault(k, set()).update(files)
json.dump({"endpoints": endpoints, "artefacts": {k: sorted(v) for k, v in art.items()},
           "startup_only": sorted(startup)}, open(os.path.join(DATA, "analysis.json"), "w"), indent=1)
print("analysis ok")
