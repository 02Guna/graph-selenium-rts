# Shared helpers for running the experiments from IDLE (all three applications)
import os, sys, json, time, shutil, subprocess, urllib.request
from pathlib import Path
from profiles import PROFILES

APPNAME = os.environ.get("EXP_APP", "microblog")
PROFILE = PROFILES[APPNAME]
BASE = Path.home() / "Documents" / "dissertation"
APP = BASE / "apps" / APPNAME
VENV = BASE / "venvs" / APPNAME
TESTS = BASE / "tests" / ("tests_" + APPNAME)
TOOLS = BASE / "tools"
RESULTS = BASE / "results"
SNAPSHOT = BASE / "snapshots" / (APPNAME + "_db")
PORT = PROFILE["port"]
WIN = os.name == "nt"
PY = sys.executable.replace("pythonw.exe", "python.exe")
VPY = VENV / ("Scripts/python.exe" if WIN else "bin/python")
NOWIN = subprocess.CREATE_NO_WINDOW if WIN else 0

def app_env(extra=None):
    env = dict(os.environ, **PROFILE["env"])
    env["EXP_APP"] = APPNAME
    env["BASE_URL"] = "http://127.0.0.1:%d" % PORT
    env["NAV_SELECTOR"] = PROFILE["nav_selector"]
    env["ROOT_SELECTOR"] = PROFILE["root_selector"]
    env["COV_SOURCE"] = ",".join(PROFILE["source"])
    if extra: env.update(extra)
    return env

def ensure_psutil():
    try:
        import psutil
    except ImportError:
        subprocess.run([PY, "-m", "pip", "install", "-q", "psutil"], capture_output=True, creationflags=NOWIN)
        import psutil
    return psutil

def kill_old_servers():
    ps = ensure_psutil(); n = 0
    for p in ps.process_iter(["pid", "name", "cmdline"]):
        try:
            cl = " ".join(p.info["cmdline"] or [])
            if p.info["pid"] != os.getpid() and "python" in (p.info["name"] or "").lower() and \
               (("flask" in cl and " run" in cl) or "runserver" in cl or "server_wrapper" in cl):
                p.kill(); n += 1
        except Exception:
            pass
    time.sleep(1)
    return n

def stop_tree(proc):
    ps = ensure_psutil()
    try:
        parent = ps.Process(proc.pid)
        for c in parent.children(recursive=True):
            c.kill()
        parent.kill()
    except Exception:
        pass

def server_answers():
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{PORT}{PROFILE['ready']}", timeout=5); return True
    except Exception:
        return False

def wait_ready(proc, seconds=90):
    for _ in range(seconds):
        time.sleep(1)
        if server_answers(): return True
        if proc.poll() is not None: return False
    return False

def restore_db(app_dir):
    target = Path(app_dir) / PROFILE["db"]
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(SNAPSHOT, target)

def server_cmd():
    if PROFILE["kind"] == "flask":
        return [str(VPY), "-m", "flask", "run", "--port", str(PORT)]
    return [str(VPY), "manage.py", "runserver", "127.0.0.1:%d" % PORT, "--noreload"]

def start_app(app_dir=APP):
    """Restore the database snapshot and start a fresh copy of the application."""
    kill_old_servers()
    if server_answers():
        raise SystemExit("FAILED: an old server is still running. Restart the laptop and try again.")
    restore_db(app_dir)
    srv = subprocess.Popen(server_cmd(), cwd=app_dir, env=app_env(),
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NOWIN)
    if wait_ready(srv):
        return srv
    stop_tree(srv)
    raise SystemExit("FAILED: %s did not start." % APPNAME)

def run_tests(order, planned=False, tag="run"):
    """Run the given tests in the given order. Returns a dict of measurements."""
    count_file = RESULTS / ("counts_%s_%s.json" % (APPNAME, tag))
    xml = RESULTS / ("junit_%s_%s.xml" % (APPNAME, tag))
    for f in (count_file, xml):
        if f.exists(): f.unlink()
    env = app_env({"TEST_ORDER": ",".join(order), "COUNT_FILE": str(count_file)})
    if planned:
        env["PLAN_MODE"] = "1"
    t0 = time.perf_counter()
    r = subprocess.run([PY, "-m", "pytest", str(TESTS), "-q", "-p", "no:cacheprovider", "--junitxml", str(xml)],
                       cwd=TESTS, env=env, capture_output=True, text=True, creationflags=NOWIN)
    secs = time.perf_counter() - t0
    import xml.etree.ElementTree as ET
    failed = []
    try:
        for tc in ET.parse(xml).getroot().iter("testcase"):
            if tc.find("failure") is not None or tc.find("error") is not None:
                failed.append(tc.get("name"))
    except Exception:
        pass
    counts = json.load(open(count_file)) if count_file.exists() else {}
    return {"tests_run": len(order), "failed": failed, "time_s": round(secs, 1),
            "nav_actions": counts.get("page_opens", 0) + counts.get("clicks", 0), **counts,
            "stdout": r.stdout[-3000:]}
