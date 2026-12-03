# Runs a Django application under coverage.py and logs the templates rendered for each request
import os, sys, json, time, threading, coverage
sys.path.insert(0, os.getcwd())
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
DATA = sys.argv[1]; PORT = int(sys.argv[2])
MODE = sys.argv[3] if len(sys.argv) > 3 else "endpoint"      # "endpoint" (graph) or "test" (baseline C2)
SOURCE = [s.rstrip("/") for s in os.environ.get("COV_SOURCE", "").split(",") if s]
APPDIR = os.getcwd()
cov = coverage.Coverage(data_file=os.path.join(DATA, ".coverage"), source=SOURCE, config_file=False)   # ignore the app's own coverage settings
cov.start()

import django
from django.conf import settings
from django.http import HttpResponse
from django_keys import key_for
CURRENT = {"test": ""}
LOCAL = threading.local()
log = {}
done = threading.Event()

class CoverageContextMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
    def __call__(self, request):
        if request.path == "/__ctx__":
            CURRENT["test"] = request.GET.get("name", ""); return HttpResponse("ok")
        install_template_hook()
        if MODE == "test":
            LOCAL.key = CURRENT["test"]; cov.switch_context(LOCAL.key)
        return self.get_response(request)
    def process_view(self, request, view_func, args, kwargs):
        install_template_hook()
        if MODE == "endpoint":
            LOCAL.key = key_for(request); cov.switch_context(LOCAL.key)
        return None

settings.MIDDLEWARE = ["__main__.CoverageContextMiddleware"] + list(settings.MIDDLEWARE)
django.setup()

from django.template import base as template_base
_orig = {"render": template_base.Template._render}

def install_template_hook():
    """Django (or Wagtail) may replace Template._render after start-up, e.g. with its test
    instrumentation; wrap whatever is installed at the time of the first request."""
    if template_base.Template._render is not _render:
        _orig["render"] = template_base.Template._render
        template_base.Template._render = _render

def _render(self, context):
    try:
        name = self.origin.name if self.origin else None
        if name and os.path.abspath(name).startswith(APPDIR):
            rel = os.path.relpath(name, APPDIR).replace("\\", "/")
            log.setdefault(getattr(LOCAL, "key", ""), set()).add(rel)
    except Exception:
        pass
    return _orig["render"](self, context)
install_template_hook()

def save_and_exit():
    if done.is_set(): return
    done.set()
    with open(os.path.join(DATA, "templates.json"), "w") as f:
        json.dump({k: sorted(v) for k, v in log.items()}, f, indent=1)
    try: cov.stop()
    except Exception as e: print("cov.stop:", e, file=sys.stderr)
    cov.save()
    open(os.path.join(DATA, "saved.ok"), "w").write("ok")
    os._exit(0)

def watch_flag():
    flag = os.path.join(DATA, "stop.flag")
    while True:
        if os.path.exists(flag): save_and_exit()
        time.sleep(0.5)
threading.Thread(target=watch_flag, daemon=True).start()

from django.core.management import call_command
call_command("runserver", "127.0.0.1:%d" % PORT, use_reloader=False)
