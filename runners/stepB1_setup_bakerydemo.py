# BAKERY STEP 1: Download and set up the Wagtail Bakery Demo
# How to run: open in IDLE, then press F5. It takes about 10-15 minutes.
import os, sys, subprocess, time, shutil, urllib.request
from pathlib import Path

BASE = Path.home() / "Documents" / "dissertation"
APP = BASE / "apps" / "bakerydemo"
VENV = BASE / "venvs" / "bakerydemo"
COMMIT = "890285b95dcf980215ab9e9942d64ed2b47c48c3"     # version used in the study (2 Nov 2026)
PORT = 5002
WIN = os.name == "nt"
PY = sys.executable.replace("pythonw.exe", "python.exe")
VPY = VENV / ("Scripts/python.exe" if WIN else "bin/python")
NOWIN = subprocess.CREATE_NO_WINDOW if WIN else 0
ENV = dict(os.environ, DJANGO_SETTINGS_MODULE="bakerydemo.settings.dev")

def run(cmd, cwd=None):
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, env=ENV, capture_output=True, text=True, creationflags=NOWIN)
    if r.returncode != 0:
        print(r.stdout[-2000:]); print(r.stderr[-2000:])
        raise SystemExit("FAILED: " + " ".join(map(str, cmd[:4])) + "  -> send me a screenshot")
    return r.stdout

print("1/6 Downloading the Bakery Demo from GitHub (about 50 MB) ...")
if not (APP / "manage.py").exists():
    from dulwich import porcelain
    APP.parent.mkdir(parents=True, exist_ok=True)
    if APP.exists(): shutil.rmtree(APP)
    porcelain.clone("https://github.com/wagtail/bakerydemo", str(APP), errstream=porcelain.NoneStream())
from dulwich.repo import Repo
from dulwich import porcelain
repo = Repo(str(APP))
if repo.head().decode() != COMMIT:
    porcelain.reset(repo, "hard", COMMIT.encode())
print("    OK, version", Repo(str(APP)).head().decode()[:7])

print("2/6 Creating virtual environment ...")
if not VPY.exists():
    run([PY, "-m", "venv", VENV])
print("    OK")

print("3/6 Installing packages (the slow part, 5-10 minutes) ...")
PKGS = ["Django>=6.0,<6.1", "wagtail>=8.1,<8.2", "wagtail-font-awesome-svg>=1,<2",
        "django-debug-toolbar>=4.2,<5", "django-extensions>=4.1,<5", "django-csp>=3.8,<4", "dj-database-url",
        "whitenoise", "python-dotenv", "coverage"]
run([VPY, "-m", "pip", "install", "-q", "--disable-pip-version-check"] + PKGS)
print("    OK")

print("4/6 Creating the database and loading the demo content ...")
db = APP / "bakerydemodb"
if db.exists(): db.unlink()
run([VPY, "manage.py", "migrate", "--noinput"], cwd=APP)
run([VPY, "manage.py", "load_initial_data"], cwd=APP)
snap = BASE / "snapshots"; snap.mkdir(exist_ok=True)
shutil.copy(db, snap / "bakerydemo_db")
print("    OK: admin / changeme, snapshot saved")

print("5/6 Starting the Bakery Demo to check it works ...")
srv = subprocess.Popen([str(VPY), "manage.py", "runserver", "127.0.0.1:%d" % PORT, "--noreload"], cwd=APP, env=ENV,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NOWIN)
ok = False
for _ in range(90):
    time.sleep(1)
    try:
        html = urllib.request.urlopen(f"http://127.0.0.1:{PORT}/", timeout=5).read().decode()
        ok = "Welcome to the Wagtail Bakery" in html; break
    except Exception:
        pass
print("6/6 Stopping it again ...")
try:
    import psutil
except ImportError:
    subprocess.run([PY, "-m", "pip", "install", "-q", "psutil"], capture_output=True, creationflags=NOWIN)
    import psutil
try:
    parent = psutil.Process(srv.pid)
    for c in parent.children(recursive=True): c.kill()
    parent.kill()
except Exception:
    pass
print()
print("BAKERY DEMO OK  :)" if ok else "PROBLEM: the Bakery Demo did not start. Send me a screenshot.")
