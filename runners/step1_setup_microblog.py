# STEP 1: Download and set up Microblog
# How to run: open in IDLE, then press F5. It takes about 3-5 minutes.
import os, sys, subprocess, time, shutil, urllib.request
from pathlib import Path

BASE = Path.home() / "Documents" / "dissertation"
APP = BASE / "apps" / "microblog"
VENV = BASE / "venvs" / "microblog"
PORT = 5001
WIN = os.name == "nt"
PY = sys.executable.replace("pythonw.exe", "python.exe")
VPY = VENV / ("Scripts/python.exe" if WIN else "bin/python")
NOWIN = subprocess.CREATE_NO_WINDOW if WIN else 0

def run(cmd, cwd=None, env=None):
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, env=env, capture_output=True,
                       text=True, creationflags=NOWIN)
    if r.returncode != 0:
        print(r.stdout[-1500:]); print(r.stderr[-1500:])
        raise SystemExit("FAILED: " + " ".join(map(str, cmd[:4])))
    return r.stdout

print("1/5 Downloading Microblog from GitHub ...")
BASE.mkdir(parents=True, exist_ok=True)
if not (APP / "microblog.py").exists():
    from dulwich import porcelain
    APP.parent.mkdir(parents=True, exist_ok=True)
    porcelain.clone("https://github.com/miguelgrinberg/microblog", str(APP),
                    errstream=porcelain.NoneStream())
print("    OK:", APP)

print("2/5 Creating virtual environment ...")
if not VPY.exists():
    run([PY, "-m", "venv", VENV])
print("    OK:", VENV)

print("3/5 Installing packages (this is the slow part) ...")
PKGS = ["flask", "flask-sqlalchemy", "flask-migrate", "flask-login", "flask-mail",
        "flask-moment", "flask-babel", "flask-wtf", "flask-httpauth", "email-validator",
        "langdetect", "pyjwt", "python-dotenv", "requests", "redis", "rq",
        "elasticsearch", "coverage"]
run([VPY, "-m", "pip", "install", "-q", "--disable-pip-version-check"] + PKGS)
print("    OK")

print("4/5 Creating database and test users ...")
env = dict(os.environ, FLASK_APP="microblog.py")
db = APP / "app.db"
if db.exists(): db.unlink()
run([VPY, "-m", "flask", "db", "upgrade"], cwd=APP, env=env)
SEED = r'''
from app import create_app, db
from app.models import User, Post
app = create_app()
with app.app_context():
    for name in ["susan", "john"]:
        u = User(username=name, email=name + "@example.com")
        u.set_password("cat123")
        db.session.add(u)
    db.session.commit()
    s = db.session.scalar(db.select(User).where(User.username == "susan"))
    j = db.session.scalar(db.select(User).where(User.username == "john"))
    db.session.add(Post(body="Hello from John", author=j))
    s.follow(j)
    db.session.commit()
print("users ok")
'''
run([VPY, "-c", SEED], cwd=APP, env=env)
snap = BASE / "snapshots"; snap.mkdir(exist_ok=True)
shutil.copy(db, snap / "microblog_app.db")
print("    OK: users susan / john (password cat123), snapshot saved")

print("5/5 Starting Microblog to check it works ...")
srv = subprocess.Popen([str(VPY), "-m", "flask", "run", "--port", str(PORT)], cwd=APP, env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NOWIN)
ok = False
for _ in range(30):
    time.sleep(1)
    try:
        html = urllib.request.urlopen(f"http://127.0.0.1:{PORT}/auth/login", timeout=3).read().decode()
        ok = "Sign In" in html; break
    except Exception:
        pass
srv.terminate()
print()
print("MICROBLOG OK  :)" if ok else "PROBLEM: Microblog did not start. Send me a screenshot.")
