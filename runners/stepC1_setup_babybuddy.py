# BABY BUDDY STEP 1: Download and set up Baby Buddy
# How to run: open in IDLE, then press F5. It takes about 10-15 minutes.
import os, sys, subprocess, time, shutil, urllib.request
from pathlib import Path

BASE = Path.home() / "Documents" / "dissertation"
APP = BASE / "apps" / "babybuddy"
VENV = BASE / "venvs" / "babybuddy"
COMMIT = "1638cfb02e2681c5a0c2f24fdf8d20048fda995a"     # version used in the study (14 Nov 2026)
PORT = 5003
WIN = os.name == "nt"
PY = sys.executable.replace("pythonw.exe", "python.exe")
VPY = VENV / ("Scripts/python.exe" if WIN else "bin/python")
NOWIN = subprocess.CREATE_NO_WINDOW if WIN else 0
ENV = dict(os.environ, DJANGO_SETTINGS_MODULE="babybuddy.settings.development")

def run(cmd, cwd=None):
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, env=ENV, capture_output=True, text=True, creationflags=NOWIN)
    if r.returncode != 0:
        print(r.stdout[-2000:]); print(r.stderr[-2000:])
        raise SystemExit("FAILED: " + " ".join(map(str, cmd[:4])) + "  -> send me a screenshot")
    return r.stdout

print("1/6 Downloading Baby Buddy from GitHub ...")
from dulwich import porcelain
from dulwich.repo import Repo
if not (APP / "manage.py").exists():
    APP.parent.mkdir(parents=True, exist_ok=True)
    if APP.exists(): shutil.rmtree(APP)
    porcelain.clone("https://github.com/babybuddy/babybuddy", str(APP), errstream=porcelain.NoneStream())
repo = Repo(str(APP))
if repo.head().decode() != COMMIT:
    porcelain.reset(repo, "hard", COMMIT.encode())
print("    OK, version", Repo(str(APP)).head().decode()[:7])

print("2/6 Creating virtual environment ...")
if not VPY.exists():
    run([PY, "-m", "venv", VENV])
print("    OK")

print("3/6 Installing packages (the slow part, 5-10 minutes) ...")
PKGS = ["django>=5.2", "dj-database-url", "django-axes[ipware]", "django-cors-headers", "django-dbsettings",
        "django-filter", "django-imagekit", "django-import-export", "django-qr-code", "django-storages",
        "django-taggit", "django-widget-tweaks", "djangorestframework", "faker", "inflection", "pillow",
        "plotly", "pydantic", "python-dateutil", "python-dotenv", "pyyaml", "segno", "whitenoise",
        "uritemplate", "coverage"]
run([VPY, "-m", "pip", "install", "-q", "--disable-pip-version-check"] + PKGS)
(BASE / "results").mkdir(exist_ok=True)
(BASE / "results" / "babybuddy_packages.txt").write_text(run([VPY, "-m", "pip", "freeze"]))
print("    OK")

print("4/6 Creating the database, the admin user and test data ...")
db = APP / "data" / "db.sqlite3"
if db.exists(): db.unlink()
run([VPY, "manage.py", "migrate", "--noinput"], cwd=APP)          # also creates admin / admin
SEED = r'''
import django, datetime
django.setup()
from django.utils import timezone
from core.models import Child, Feeding, Sleep, DiaperChange, Note
child = Child.objects.create(first_name="Baby", last_name="Test", birth_date=datetime.date(2026, 6, 1))
now = timezone.now()
Feeding.objects.create(child=child, start=now - datetime.timedelta(hours=3), end=now - datetime.timedelta(hours=2, minutes=40),
                       type="breast milk", method="bottle", amount=90)
Sleep.objects.create(child=child, start=now - datetime.timedelta(hours=6), end=now - datetime.timedelta(hours=4))
DiaperChange.objects.create(child=child, time=now - datetime.timedelta(hours=1), wet=True, solid=False, color="")
Note.objects.create(child=child, note="First note for testing", time=now - datetime.timedelta(hours=5))
print("seed ok")
'''
run([VPY, "-c", SEED], cwd=APP)
snap = BASE / "snapshots"; snap.mkdir(exist_ok=True)
shutil.copy(db, snap / "babybuddy_db")
print("    OK: admin / admin, child 'Baby Test', snapshot saved")

print("5/6 Starting Baby Buddy to check it works ...")
srv = subprocess.Popen([str(VPY), "manage.py", "runserver", "127.0.0.1:%d" % PORT, "--noreload"], cwd=APP, env=ENV,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NOWIN)
ok = False
for _ in range(90):
    time.sleep(1)
    try:
        html = urllib.request.urlopen(f"http://127.0.0.1:{PORT}/login/", timeout=5).read().decode()
        ok = "Baby Buddy" in html; break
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
print("BABY BUDDY OK  :)" if ok else "PROBLEM: Baby Buddy did not start. Send me a screenshot.")
