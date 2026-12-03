# Records the Selenium suite on the base version and builds the graph; also per-test coverage for C2
import os, json, time, shutil, subprocess
from runner_common import *

def _wrapper(mode, data):
    script = "server_wrapper.py" if PROFILE["kind"] == "flask" else "server_wrapper_django.py"
    return [str(VPY), str(TOOLS / script), str(data), str(PORT), mode]

def _run_recorded(data, mode, extra_env):
    """Start the app under coverage, run the whole suite, stop and save."""
    kill_old_servers()
    restore_db(APP)
    log = open(data / "server_log.txt", "w")
    env = app_env({"COVERAGE_CORE": "ctrace"})
    srv = subprocess.Popen(_wrapper(mode, data), cwd=APP, env=env, stdout=log, stderr=log, creationflags=NOWIN)
    if not wait_ready(srv, 120):
        stop_tree(srv); log.close()
        print((data / "server_log.txt").read_text(errors="replace")[-2500:])
        raise SystemExit("FAILED: the app did not start under coverage. Send me a screenshot.")
    r = subprocess.run([PY, "-m", "pytest", str(TESTS), "-q", "-p", "no:cacheprovider"], cwd=TESTS,
                       env=app_env(extra_env), capture_output=True, text=True, creationflags=NOWIN)
    (data / "stop.flag").write_text("stop")
    for _ in range(180):
        if (data / "saved.ok").exists() and srv.poll() is not None: break
        time.sleep(1)
    if srv.poll() is None: stop_tree(srv)
    log.close()
    last = [l for l in r.stdout.splitlines() if "passed" in l or "failed" in l]
    print("   ", last[-1] if last else "?")
    if not (data / "saved.ok").exists():
        print((data / "server_log.txt").read_text(errors="replace")[-2500:])
        raise SystemExit("FAILED: coverage data was not saved. Send me a screenshot.")
    return r

def record_graph(data):
    print("Recording the graph from the test suite (a few minutes) ...")
    if data.exists(): shutil.rmtree(data)
    (data / "traces").mkdir(parents=True)
    r = _run_recorded(data, "endpoint", {"RECORD_DIR": str(data / "traces")})
    if r.returncode != 0:
        print(r.stdout[-3000:]); raise SystemExit("FAILED: some tests failed while recording. Send me a screenshot.")
    script = "analyse_app.py" if PROFILE["kind"] == "flask" else "analyse_django.py"
    a = subprocess.run([str(VPY), str(TOOLS / script), str(data)], cwd=APP, env=app_env(),
                       capture_output=True, text=True, creationflags=NOWIN)
    if a.returncode != 0:
        print(a.stderr[-2500:]); raise SystemExit("FAILED: " + script)
    b = subprocess.run([PY, str(TOOLS / "build_graph.py"), str(data)], capture_output=True, text=True, creationflags=NOWIN)
    print(b.stdout)
    if b.returncode != 0:
        print(b.stderr[-2500:]); raise SystemExit("FAILED: building the graph. Send me a screenshot.")

def record_per_test(data):
    out = data / "per_test"
    if (out / "per_test_files.json").exists() and (out / "version2").exists():
        return json.load(open(out / "per_test_files.json"))
    print("Recording per-test coverage for baseline C2 (a few minutes) ...")
    if out.exists(): shutil.rmtree(out)
    out.mkdir(parents=True)
    _run_recorded(out, "test", {"CTX_URL": f"http://127.0.0.1:{PORT}/__ctx__"})
    script = "analyse_tests.py" if PROFILE["kind"] == "flask" else "analyse_tests_django.py"
    a = subprocess.run([str(VPY), str(TOOLS / script), str(out)], cwd=APP, env=app_env(),
                       capture_output=True, text=True, creationflags=NOWIN)
    if a.returncode != 0:
        print(a.stderr[-2500:]); raise SystemExit("FAILED: per-test coverage. Send me a screenshot.")
    (out / "version2").write_text("ok")
    return json.load(open(out / "per_test_files.json"))
