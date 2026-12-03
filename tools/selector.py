# Algorithm 1: graph-based test selection (file level and line level)
import os, json, coverage

class Selector:
    def __init__(self, data_dir, app_dir, source=("app/",)):
        self.source = tuple(source)
        self.g = json.load(open(os.path.join(data_dir, "graph.json")))
        self.app_dir = app_dir
        self.paths = self.g["paths"]
        self.state_ep = {n["id"]: n["endpoint"] for n in self.g["nodes"]}
        self.state_files = {n["id"]: set(n["files"]) for n in self.g["nodes"]}
        self.startup = set(self.g["startup_only"])
        self.edge_paths = self.g.get("edge_paths", {})
        self.edge_ep, self.edge_files = {}, {}
        for e in self.g["edges"]:
            if e["kind"] == "test":
                eid = "%s|%s|%s" % (e["source"], e["target"], e["label"])
                self.edge_ep[eid] = e.get("endpoint", "unknown"); self.edge_files[eid] = set(e.get("files", []))
        self.mapped = set().union(*self.state_files.values(), *self.edge_files.values())
        # line-level artefact map: endpoint -> file -> set of executed lines
        self.lines = {}
        cd = coverage.CoverageData(basename=os.path.join(data_dir, ".coverage")); cd.read()
        for f in cd.measured_files():
            rel = os.path.relpath(f, app_dir).replace("\\", "/")
            for ln, ctxs in (cd.contexts_by_lineno(f) or {}).items():
                for c in ctxs:
                    if c:
                        self.lines.setdefault(c, {}).setdefault(rel, set()).add(ln)

    def select(self, delta, level="line"):
        """delta: {file: set of changed line numbers, or None when unknown}.
        Returns (selected tests, affected states, reason)."""
        T = sorted(self.paths)
        test_files = [f for f in delta if f.startswith("tests/")]
        app_changes = {f: l for f, l in delta.items() if not f.startswith("tests/")}
        # safe fallback: a changed application file that cannot be traced through the graph
        for f in app_changes:
            if f in self.mapped:
                continue
            never_run_by_tests = f.startswith(self.source) and (f.endswith(".py") or f.endswith(".html")) \
                                 and f not in self.startup
            if not never_run_by_tests:      # start-up code, config, static files, ...
                return T, [], "fallback: %s is not linked to any state" % f
        X = set()
        elements = [(v, self.state_ep[v], fs) for v, fs in self.state_files.items()] + \
                   [(e, self.edge_ep[e], fs) for e, fs in self.edge_files.items()]
        for x, ep, files in elements:          # states (V) and transitions (E)
            for f, changed in app_changes.items():
                if f not in files:
                    continue
                if level == "line" and f.endswith(".py") and changed:
                    executed = self.lines.get(ep, {}).get(f, set())
                    if executed & set(changed):
                        X.add(x)
                else:
                    X.add(x)
        S = {t for t, p in self.paths.items() if X & (set(p) | set(self.edge_paths.get(t, [])))}
        if test_files:
            S |= set(T)            # all tests live in one test file in this suite
        X = sorted(X, key=lambda x: (len(x), x))
        return sorted(S), X, "graph"
