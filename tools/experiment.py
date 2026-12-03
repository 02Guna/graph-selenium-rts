# The full experiment: 10 change scenarios x 4 configurations x 5 repetitions (step 7)
import os, sys, csv, json, time, random, shutil, difflib, subprocess, urllib.request, ast
from pathlib import Path
from runner_common import *
import selector, planner, record, importlib
MUTANTS = importlib.import_module("mutants_" + APPNAME).MUTANTS

REPS = int(os.environ.get("EXP_REPS", "5"))
ONLY = os.environ.get("EXP_ONLY")          # e.g. "M01,M05" (for testing)
DATA = RESULTS / (APPNAME + "_base")
MUT_APP = BASE / "apps" / (APPNAME + "_mut")
CSV_FILE = RESULTS / os.environ.get("EXP_CSV", "experiment_%s.csv" % APPNAME)
FIELDS = ["app", "scenario", "type", "operator", "changed_file", "rep", "config", "tests_selected",
          "tests_failed", "fault_detected", "time_s", "preprocess_s", "nav_actions", "page_opens",
          "clicks", "browser_starts", "logins", "failed_tests"]

def keep_awake():
    if WIN:
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)   # stop Windows sleeping

def default_order():
    src = (TESTS / ("test_%s.py" % APPNAME)).read_text(encoding="utf-8")
    return [n.name for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]

def select_c2(per_test, delta, all_tests, sel):
    files = set(delta)
    mapped = set().union(*map(set, per_test.values()))
    for f in files:                                   # same safe fallback rule as Algorithm 1
        if f not in mapped and not (f.startswith(tuple(PROFILE["source"])) and (f.endswith(".py") or f.endswith(".html"))
                                    and f not in sel.startup):
            return list(all_tests)
    return [t for t in all_tests if files & set(per_test.get(t, []))]

# ---------- change scenarios ----------
def make_mutant(m):
    mid, typ, op, rel, old, new = m
    if MUT_APP.exists(): shutil.rmtree(MUT_APP)
    shutil.copytree(APP, MUT_APP, ignore=shutil.ignore_patterns("__pycache__", ".git", "node_modules"))
    path = MUT_APP / rel
    src = path.read_text(encoding="utf-8")
    if src.count(old) != 1:
        raise SystemExit("Mutant %s: code to change not found exactly once" % mid)
    path.write_text(src.replace(old, new), encoding="utf-8")
    # delta: changed lines of the base file (like a git diff)
    a = (APP / rel).read_text(encoding="utf-8").splitlines()
    b = path.read_text(encoding="utf-8").splitlines()
    lines = set()
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b).get_opcodes():
        if tag in ("replace", "delete"): lines.update(range(i1 + 1, i2 + 1))
        elif tag == "insert": lines.update({i1, i1 + 1})
    return {rel: lines}

# ---------- main loop ----------
def main():
    keep_awake()
    T = default_order()
    g = DATA / "graph.json"
    if not g.exists() or "edge_paths" not in json.load(open(g)):
        record.record_graph(DATA)
    sel = selector.Selector(str(DATA), str(APP), PROFILE["source"])
    pl = planner.Planner(str(DATA))
    per_test = record.record_per_test(DATA)
    done = set()
    if CSV_FILE.exists():
        for r in csv.DictReader(open(CSV_FILE)):
            done.add((r["scenario"], r["rep"], r["config"]))
    new_file = not CSV_FILE.exists()
    f = open(CSV_FILE, "a", newline=""); w = csv.DictWriter(f, fieldnames=FIELDS)
    if new_file: w.writeheader()
    t_start = time.time()
    for si, m in enumerate(MUTANTS, 1):
        mid = m[0]
        if ONLY and mid not in ONLY.split(","): continue
        if all((mid, str(rep), c) in done for rep in range(1, REPS + 1) for c in ("C1", "C2", "C3", "C4")):
            print("Scenario %s already done, skipping" % mid); continue
        t0 = time.perf_counter(); delta = make_mutant(m); t_delta = time.perf_counter() - t0
        t0 = time.perf_counter(); S2 = select_c2(per_test, delta, T, sel); t_c2 = time.perf_counter() - t0
        t0 = time.perf_counter(); S3, X, why = sel.select(delta, "line"); t_c3 = time.perf_counter() - t0
        t0 = time.perf_counter(); P4 = pl.plan(S3, T); t_c4 = time.perf_counter() - t0
        orders = {"C1": (T, False, 0.0),
                  "C2": ([t for t in T if t in S2], False, t_delta + t_c2),
                  "C3": ([t for t in T if t in S3], False, t_delta + t_c3),
                  "C4": (P4, True, t_delta + t_c3 + t_c4)}
        print("\n=== %s scenario %d/%d: %s (%s) in %s ===" % (APPNAME, si, len(MUTANTS), mid, m[2], m[3]))
        print("    selected: C1=%d  C2=%d  C3=%d  C4=%d" % (len(T), len(orders["C2"][0]), len(orders["C3"][0]), len(P4)))
        # warm-up run (not measured) = check that retest-all detects the fault
        srv = start_app(MUT_APP)
        try: warm = run_tests(T, False, "warmup")
        finally: stop_tree(srv)
        if not warm["failed"]:
            print("    retest-all did not detect this fault: scenario discarded"); continue
        print("    warm-up: retest-all detects the fault (%d failing tests)" % len(warm["failed"]))
        for rep in range(1, REPS + 1):
            configs = ["C1", "C2", "C3", "C4"]; random.shuffle(configs)
            for c in configs:
                if (mid, str(rep), c) in done: continue
                order, planned, pre = orders[c]
                if order:
                    srv = start_app(MUT_APP)
                    try: r = run_tests(order, planned, "exp")
                    finally: stop_tree(srv)
                else:
                    r = {"failed": [], "time_s": 0.0, "nav_actions": 0, "page_opens": 0, "clicks": 0,
                         "browser_starts": 0, "logins": 0}
                w.writerow({"app": APPNAME, "scenario": mid, "type": m[1], "operator": m[2], "changed_file": m[3],
                            "rep": rep, "config": c, "tests_selected": len(order), "tests_failed": len(r["failed"]),
                            "fault_detected": int(bool(r["failed"])), "time_s": r["time_s"], "preprocess_s": round(pre, 4),
                            "nav_actions": r["nav_actions"], "page_opens": r["page_opens"], "clicks": r["clicks"],
                            "browser_starts": r["browser_starts"], "logins": r["logins"],
                            "failed_tests": " ".join(r["failed"])})
                f.flush()
                print("    rep %d  %s  %2d tests  %5.1f s  detected=%s" % (rep, c, len(order), r["time_s"], bool(r["failed"])))
        print("    elapsed so far: %.0f minutes" % ((time.time() - t_start) / 60))
    f.close()
    summary()

def summary():
    rows = list(csv.DictReader(open(CSV_FILE)))
    print("\n================ SUMMARY (%s) ================" % APPNAME)
    print("%-4s %10s %8s %10s %10s %10s" % ("Cfg", "Tests", "TSR %", "Detected", "Time (s)", "Nav"))
    base_t = None; stats = {}
    for c in ("C1", "C2", "C3", "C4"):
        rs = [r for r in rows if r["config"] == c]
        if not rs: continue
        n = len(rs)
        tests = sum(int(r["tests_selected"]) for r in rs) / n
        det = sum(int(r["fault_detected"]) for r in rs) / n
        tm = sum(float(r["time_s"]) for r in rs) / n
        nav = sum(int(r["nav_actions"]) for r in rs) / n
        stats[c] = (tests, det, tm, nav)
    total = stats["C1"][0] if "C1" in stats else 1
    for c, (tests, det, tm, nav) in stats.items():
        print("%-4s %10.1f %8.1f %9.0f%% %10.1f %10.1f" % (c, tests, 100 * (1 - tests / total), 100 * det, tm, nav))
    if "C1" in stats:
        for c in ("C2", "C3", "C4"):
            if c in stats:
                print("ETR %s vs C1: %.1f%%" % (c, 100 * (1 - stats[c][2] / stats["C1"][2])))
    if "C3" in stats and "C4" in stats and stats["C3"][3]:
        print("NSR C4 vs C3: %.1f%%" % (100 * (1 - stats["C4"][3] / stats["C3"][3])))
    print("\nResults file:", CSV_FILE)

if __name__ == "__main__":
    main()
