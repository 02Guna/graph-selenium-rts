# Runs Microblog under coverage.py and logs the templates rendered for each request (used by step 4)
import os, sys, json, time, threading, coverage
sys.path.insert(0, os.getcwd())
DATA = sys.argv[1]; PORT = int(sys.argv[2])
MODE = sys.argv[3] if len(sys.argv) > 3 else "endpoint"   # "endpoint" (step 4) or "test" (baseline C2)
CURRENT = {"test": ""}
cov = coverage.Coverage(data_file=os.path.join(DATA, ".coverage"), source=["app"])
cov.start()
from flask import request, template_rendered
from app import create_app
app = create_app()
log = {}
done = threading.Event()

def _key():
    return CURRENT["test"] if MODE == "test" else (request.endpoint or "")

@app.before_request
def _switch_context():
    if request.path != "/__ctx__":
        cov.switch_context(_key())

def _template(sender, template, context, **extra):
    try:
        log.setdefault(_key(), set()).add(template.name)
    except Exception:
        pass
template_rendered.connect(_template, app)

def save_and_exit():
    if done.is_set():
        return
    done.set()
    with open(os.path.join(DATA, "templates.json"), "w") as f:
        json.dump({k: sorted(v) for k, v in log.items()}, f, indent=1)
    try:
        cov.stop()
    except Exception as e:
        print("cov.stop:", e, file=sys.stderr)
    cov.save()
    open(os.path.join(DATA, "saved.ok"), "w").write("ok")
    os._exit(0)

@app.route("/__ctx__")
def _ctx():
    CURRENT["test"] = request.args.get("name", "")
    return "ok"

@app.route("/__stop__")
def _stop():
    threading.Timer(0.2, save_and_exit).start()
    return "stopping"

def watch_flag():                      # backup: step 4 can also ask to stop by creating stop.flag
    flag = os.path.join(DATA, "stop.flag")
    while True:
        if os.path.exists(flag):
            save_and_exit()
        time.sleep(0.5)
threading.Thread(target=watch_flag, daemon=True).start()

app.run(port=PORT, threaded=True, use_reloader=False)
