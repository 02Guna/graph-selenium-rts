# STEP 5: Algorithm 1 (graph-based test selection) on example changes
# How to run: open in IDLE, then press F5. It takes a few seconds.
import os, sys, ast, subprocess
from pathlib import Path

BASE = Path.home() / "Documents" / "dissertation"
APP = BASE / "apps" / "microblog"
TOOLS = BASE / "tools"
DATA = BASE / "results" / "microblog_base"
PY = sys.executable.replace("pythonw.exe", "python.exe")
NOWIN = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0

SELECTOR = '# Algorithm 1: graph-based test selection (file level and line level)\nimport os, json, coverage\n\nclass Selector:\n    def __init__(self, data_dir, app_dir):\n        self.g = json.load(open(os.path.join(data_dir, "graph.json")))\n        self.app_dir = app_dir\n        self.paths = self.g["paths"]\n        self.state_ep = {n["id"]: n["endpoint"] for n in self.g["nodes"]}\n        self.state_files = {n["id"]: set(n["files"]) for n in self.g["nodes"]}\n        self.startup = set(self.g["startup_only"])\n        self.mapped = set().union(*self.state_files.values())\n        # line-level artefact map: endpoint -> file -> set of executed lines\n        self.lines = {}\n        cd = coverage.CoverageData(basename=os.path.join(data_dir, ".coverage")); cd.read()\n        for f in cd.measured_files():\n            rel = os.path.relpath(f, app_dir).replace("\\\\", "/")\n            for ln, ctxs in (cd.contexts_by_lineno(f) or {}).items():\n                for c in ctxs:\n                    if c:\n                        self.lines.setdefault(c, {}).setdefault(rel, set()).add(ln)\n\n    def select(self, delta, level="line"):\n        """delta: {file: set of changed line numbers, or None when unknown}.\n        Returns (selected tests, affected states, reason)."""\n        T = sorted(self.paths)\n        test_files = [f for f in delta if f.startswith("tests/")]\n        app_changes = {f: l for f, l in delta.items() if not f.startswith("tests/")}\n        # safe fallback: a changed application file that cannot be traced through the graph\n        for f in app_changes:\n            if f in self.mapped:\n                continue\n            never_run_by_tests = f.startswith("app/") and (f.endswith(".py") or f.startswith("app/templates/")) \\\n                                 and f not in self.startup\n            if not never_run_by_tests:      # start-up code, config, static files, ...\n                return T, [], "fallback: %s is not linked to any state" % f\n        X = set()\n        for v, files in self.state_files.items():\n            for f, changed in app_changes.items():\n                if f not in files:\n                    continue\n                if level == "line" and f.endswith(".py") and changed:\n                    executed = self.lines.get(self.state_ep[v], {}).get(f, set())\n                    if executed & set(changed):\n                        X.add(v)\n                else:\n                    X.add(v)\n        S = {t for t, p in self.paths.items() if X & set(p)}\n        if test_files:\n            S |= set(T)            # all tests live in one test file in this suite\n        return sorted(S), sorted(X), "graph"\n'
(TOOLS / "selector.py").write_text(SELECTOR, encoding="utf-8")
sys.path.insert(0, str(TOOLS))
try:
    import coverage
except ImportError:
    subprocess.run([PY, "-m", "pip", "install", "-q", "coverage"], capture_output=True, creationflags=NOWIN)
import importlib, selector; importlib.reload(selector)

def function_lines(rel_file, func):
    src = (APP / rel_file).read_text(encoding="utf-8")
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.FunctionDef) and node.name == func:
            return set(range(node.lineno, node.end_lineno + 1))
    raise SystemExit("function not found: " + func)

sel = selector.Selector(str(DATA), str(APP))
N = len(sel.paths)
changes = [
    ("Template of Edit profile page",           {"app/templates/edit_profile.html": None}),
    ("Template of Register page",               {"app/templates/auth/register.html": None}),
    ("Python: edit_profile() in main/routes.py", {"app/main/routes.py": function_lines("app/main/routes.py", "edit_profile")}),
    ("Python: send_message() in main/routes.py", {"app/main/routes.py": function_lines("app/main/routes.py", "send_message")}),
    ("Python: before_request() (runs on every page)", {"app/main/routes.py": function_lines("app/main/routes.py", "before_request")}),
    ("Shared template base.html",               {"app/templates/base.html": None}),
    ("config.py (read at start-up)",            {"config.py": None}),
]
print("ALGORITHM 1: GRAPH-BASED TEST SELECTION   (suite = %d tests)\n" % N)
print("%-46s %-16s %-16s" % ("Change", "File level", "Line level"))
print("-" * 80)
rows = []
for name, delta in changes:
    out = []
    for level in ("file", "line"):
        S, X, why = sel.select(delta, level)
        out.append((S, X, why))
    fmt = lambda r: "%2d tests (%2.0f%%)" % (len(r[0]), 100 * (1 - len(r[0]) / N))
    print("%-46s %-16s %-16s" % (name, fmt(out[0]), fmt(out[1])))
    rows.append((name, out))
print("\n(percent = test-suite reduction, TSR)\n")
print("DETAIL (line level):")
for name, out in rows:
    S, X, why = out[1]
    print(" -", name)
    print("     affected states:", ", ".join(X) if X else ("-" if why == "graph" else why))
    print("     selected tests :", ", ".join(t.replace("test_", "") for t in S) if len(S) < N else "ALL %d tests" % N)
print("\nSELECTION OK  :)")
