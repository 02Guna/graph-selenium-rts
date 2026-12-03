# STEP 4: Record the 20 tests and build the UI state-transition graph
# How to run: open in IDLE, then press F5. It takes about 2-3 minutes.
import os, sys, subprocess, time, shutil, urllib.request
from pathlib import Path

BASE = Path.home() / "Documents" / "dissertation"
APP = BASE / "apps" / "microblog"
VENV = BASE / "venvs" / "microblog"
TESTS = BASE / "tests" / "tests_microblog"
TOOLS = BASE / "tools"
DATA = BASE / "results" / "microblog_base"
PORT = 5001
WIN = os.name == "nt"
PY = sys.executable.replace("pythonw.exe", "python.exe")
VPY = VENV / ("Scripts/python.exe" if WIN else "bin/python")
NOWIN = subprocess.CREATE_NO_WINDOW if WIN else 0

FILES = {'conftest.py': '# Shared setup for the Microblog Selenium tests (with optional recorder)\nimport os, re, json, time, pytest\nfrom selenium import webdriver\nfrom selenium.webdriver.support.events import EventFiringWebDriver, AbstractEventListener\n\nBASE_URL = "http://127.0.0.1:5001"\nRECORD_DIR = os.environ.get("RECORD_DIR")       # set by step 4 to switch the recorder on\n\ndef pytest_configure(config):\n    for m in ["readonly", "statechanging", "sessionending"]:\n        config.addinivalue_line("markers", m + ": test type used by Algorithm 2")\n\nSNAPSHOT_JS = r"""\nconst root = document.querySelector(\'body > .container\') || document.body;\nconst tags = new Set();\nroot.querySelectorAll(\'*\').forEach(e => { if (!e.closest(\'.alert\')) tags.add(e.tagName.toLowerCase()); });\nconst inputs = new Set();\nroot.querySelectorAll(\'input,textarea,select\').forEach(e => {\n  const n = e.name || e.id || \'\'; if (!n.startsWith(\'csrf\')) inputs.add(n + \':\' + (e.type || \'\'));\n});\nconst nav = [...document.querySelectorAll(\'nav a.nav-link\')].map(a => [a.textContent.trim(), a.getAttribute(\'href\')]);\nconst h1 = document.querySelector(\'h1\');\nreturn {url: location.href, tags: [...tags].sort(), inputs: [...inputs].sort(), nav: nav,\n        title: h1 ? h1.textContent.trim() : document.title};\n"""\n\nclass Recorder(AbstractEventListener):\n    def __init__(self):\n        self.steps = []; self.pending = None\n    def snap(self, driver, action, label):\n        try:\n            s = getattr(driver, "wrapped_driver", driver).execute_script(SNAPSHOT_JS)\n        except Exception:\n            return\n        s["action"] = action; s["label"] = label\n        self.steps.append(s)\n    def after_navigate_to(self, url, driver):\n        self.snap(driver, "open", url)\n    def before_click(self, element, driver):\n        try:\n            self.pending = (element.text or element.get_attribute("value") or element.tag_name).strip()\n            self.pending = re.sub(r"\\s*\\d+$", "", self.pending)        # e.g. "Messages 1" -> "Messages"\n            getattr(driver, "wrapped_driver", driver).execute_script("window.__recMarker = 1;")\n        except Exception:\n            self.pending = "click"\n    def after_click(self, element, driver):\n        d = getattr(driver, "wrapped_driver", driver)\n        end = time.time() + 3                    # wait until the new page has replaced the old one\n        while time.time() < end:\n            try:\n                if d.execute_script("return window.__recMarker === undefined && document.readyState !== \'loading\';"):\n                    break\n            except Exception:\n                pass\n            time.sleep(0.05)\n        self.snap(driver, "click", self.pending)\n\n@pytest.fixture\ndef driver(request):\n    opts = webdriver.ChromeOptions()\n    opts.add_argument("--headless=new")\n    opts.add_argument("--window-size=1366,900")\n    opts.add_argument("--lang=en-US")\n    opts.page_load_strategy = "eager"\n    if os.name != "nt":                      # Linux only\n        opts.add_argument("--no-sandbox"); opts.add_argument("--disable-dev-shm-usage")\n    if os.environ.get("CHROMEDRIVER"):       # only for my test machine; not needed on Windows\n        from selenium.webdriver.chrome.service import Service\n        d = webdriver.Chrome(options=opts, service=Service(os.environ["CHROMEDRIVER"], service_args=["--disable-build-check"]))\n    else:\n        d = webdriver.Chrome(options=opts)     # Selenium Manager finds ChromeDriver automatically\n    d.implicitly_wait(0)\n    rec = None\n    if RECORD_DIR:\n        rec = Recorder(); d = EventFiringWebDriver(d, rec)\n    yield d\n    if rec is not None:\n        marks = [m.name for m in request.node.iter_markers() if m.name in ("readonly", "statechanging", "sessionending")]\n        out = {"test": request.node.name, "type": marks[0] if marks else "statechanging", "steps": rec.steps}\n        with open(os.path.join(RECORD_DIR, request.node.name + ".json"), "w", encoding="utf-8") as f:\n            json.dump(out, f, indent=1)\n    d.quit()\n', 'pages.py': '# Page objects for Microblog (Page Object pattern)\nfrom selenium.webdriver.common.by import By\nfrom selenium.webdriver.support.ui import WebDriverWait\nfrom selenium.webdriver.support import expected_conditions as EC\nfrom conftest import BASE_URL\n\nclass Page:\n    def __init__(self, d):\n        self.d = d\n        self.wait = WebDriverWait(d, 10)\n    def click_link(self, text):\n        self.wait.until(EC.element_to_be_clickable((By.LINK_TEXT, text))).click()\n    def type(self, field_id, text):\n        el = self.wait.until(EC.visibility_of_element_located((By.ID, field_id)))\n        el.clear(); el.send_keys(text)\n    def submit(self):\n        self.wait.until(EC.element_to_be_clickable((By.ID, "submit"))).click()\n    def heading(self):\n        return self.wait.until(EC.visibility_of_element_located((By.TAG_NAME, "h1"))).text\n    def flash(self):\n        return self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".alert"))).text\n    def nav(self, text):          # navbar link: Home, Explore, Messages, Profile, Logout\n        self.wait.until(EC.element_to_be_clickable((By.PARTIAL_LINK_TEXT, text))).click()\n\nclass LoginPage(Page):\n    def open(self):\n        self.d.get(BASE_URL + "/auth/login"); return self\n    def login(self, user="susan", password="cat123"):\n        self.type("username", user); self.type("password", password); self.submit()\n        self.wait.until(EC.url_contains("/index"))\n', 'test_microblog.py': '# Microblog Selenium test suite (20 tests). t1-t5 are the examples in Table 3.3.\nimport time, pytest\nfrom selenium.webdriver.common.by import By\nfrom pages import Page, LoginPage\nfrom conftest import BASE_URL\n\ndef logged_in(driver, user="susan"):\n    LoginPage(driver).open().login(user)\n    return Page(driver)\n\n# ---------- t1-t5: the five example tests ----------\n@pytest.mark.sessionending\ndef test_logout(driver):                      # t1\n    p = logged_in(driver); p.nav("Logout")\n    assert p.heading() == "Sign In"\n\n@pytest.mark.statechanging\ndef test_edit_profile(driver):                # t2\n    p = logged_in(driver); p.nav("Profile"); p.click_link("Edit your profile")\n    p.type("about_me", "I test web apps with Selenium."); p.submit()\n    assert "Your changes have been saved." in p.flash()\n\n@pytest.mark.statechanging\ndef test_send_message(driver):                # t3\n    p = logged_in(driver); p.nav("Explore"); p.click_link("john")\n    p.click_link("Send private message")\n    p.type("message", "Hi John, this is a test message."); p.submit()\n    assert "Your message has been sent." in p.flash()\n\n@pytest.mark.statechanging\ndef test_register(driver):                    # t4\n    p = LoginPage(driver).open(); p.click_link("Click to Register!")\n    name = "user%d" % int(time.time() * 1000)\n    p.type("username", name); p.type("email", name + "@example.com")\n    p.type("password", "pass123"); p.type("password2", "pass123"); p.submit()\n    assert "Congratulations, you are now a registered user!" in p.flash()\n\n@pytest.mark.readonly\ndef test_view_messages(driver):               # t5\n    p = logged_in(driver); p.nav("Messages")\n    assert p.heading() == "Messages"\n\n# ---------- authentication ----------\n@pytest.mark.readonly\ndef test_login_success_shows_greeting(driver):\n    p = logged_in(driver)\n    assert p.heading() == "Hi, susan!"\n\n@pytest.mark.readonly\ndef test_login_wrong_password(driver):\n    p = LoginPage(driver).open()\n    p.type("username", "susan"); p.type("password", "wrong"); p.submit()\n    assert "Invalid username or password" in p.flash()\n\n@pytest.mark.readonly\ndef test_login_required_redirects(driver):\n    driver.get(BASE_URL + "/index"); p = Page(driver)\n    assert p.heading() == "Sign In" and "Please log in to access this page." in p.flash()\n\n@pytest.mark.readonly\ndef test_register_password_mismatch(driver):\n    p = LoginPage(driver).open(); p.click_link("Click to Register!")\n    p.type("username", "newuser"); p.type("email", "newuser@example.com")\n    p.type("password", "pass123"); p.type("password2", "other"); p.submit()\n    assert p.heading() == "Register" and "Field must be equal to password." in driver.page_source\n\n@pytest.mark.readonly\ndef test_register_duplicate_username(driver):\n    p = LoginPage(driver).open(); p.click_link("Click to Register!")\n    p.type("username", "john"); p.type("email", "another@example.com")\n    p.type("password", "pass123"); p.type("password2", "pass123"); p.submit()\n    assert "Please use a different username." in driver.page_source\n\n@pytest.mark.readonly\ndef test_reset_password_page(driver):\n    p = LoginPage(driver).open(); p.click_link("Click to Reset It")\n    assert p.heading() == "Reset Password"\n\n# ---------- posts ----------\n@pytest.mark.readonly\ndef test_home_shows_followed_posts(driver):\n    p = logged_in(driver)\n    assert "Hello from John" in driver.page_source\n\n@pytest.mark.readonly\ndef test_explore_shows_all_posts(driver):\n    p = logged_in(driver, "john"); p.nav("Explore")\n    assert "Hello from Susan" in driver.page_source and "Hello from John" in driver.page_source\n\n@pytest.mark.statechanging\ndef test_create_post(driver):\n    p = logged_in(driver)\n    p.type("post", "My first Selenium post"); p.submit()\n    assert "Your post is now live!" in p.flash()\n\n# ---------- profiles and following ----------\n@pytest.mark.readonly\ndef test_view_own_profile(driver):\n    p = logged_in(driver); p.nav("Profile")\n    assert p.heading() == "User: susan" and "Edit your profile" in driver.page_source\n\n@pytest.mark.readonly\ndef test_view_other_profile(driver):\n    p = logged_in(driver); p.nav("Explore"); p.click_link("john")\n    assert p.heading() == "User: john" and "followers" in driver.page_source\n\n@pytest.mark.readonly\ndef test_edit_profile_form_prefilled(driver):\n    p = logged_in(driver); p.nav("Profile"); p.click_link("Edit your profile")\n    assert p.heading() == "Edit Profile"\n    assert driver.find_element(By.ID, "username").get_attribute("value") == "susan"\n\n@pytest.mark.statechanging\ndef test_unfollow_user(driver):\n    p = logged_in(driver); p.nav("Explore"); p.click_link("john")\n    p.wait.until(lambda d: d.find_element(By.CSS_SELECTOR, "input[value=\'Unfollow\']")).click()\n    assert "You are not following john." in p.flash()\n    # follow again so that other tests see the same data\n    p.wait.until(lambda d: d.find_element(By.CSS_SELECTOR, "input[value=\'Follow\']")).click()\n\n@pytest.mark.statechanging\ndef test_follow_user(driver):\n    p = logged_in(driver, "john"); p.nav("Explore"); p.click_link("susan")\n    p.wait.until(lambda d: d.find_element(By.CSS_SELECTOR, "input[value=\'Follow\']")).click()\n    assert "You are following susan!" in p.flash()\n\n# ---------- messages ----------\n@pytest.mark.readonly\ndef test_received_message_listed(driver):\n    p = logged_in(driver); p.nav("Messages")\n    assert "Welcome to Microblog, Susan!" in driver.page_source\n', 'server_wrapper.py': '# Runs Microblog under coverage.py and logs the templates rendered for each request (used by step 4)\nimport os, sys, json, time, threading, coverage\nsys.path.insert(0, os.getcwd())\nDATA = sys.argv[1]; PORT = int(sys.argv[2])\ncov = coverage.Coverage(data_file=os.path.join(DATA, ".coverage"), source=["app"])\ncov.start()\nfrom flask import request, template_rendered\nfrom app import create_app\napp = create_app()\nlog = {}\ndone = threading.Event()\n\n@app.before_request\ndef _switch_context():\n    cov.switch_context(request.endpoint or "")\n\ndef _template(sender, template, context, **extra):\n    try:\n        log.setdefault(request.endpoint or "", set()).add(template.name)\n    except Exception:\n        pass\ntemplate_rendered.connect(_template, app)\n\ndef save_and_exit():\n    if done.is_set():\n        return\n    done.set()\n    with open(os.path.join(DATA, "templates.json"), "w") as f:\n        json.dump({k: sorted(v) for k, v in log.items()}, f, indent=1)\n    try:\n        cov.stop()\n    except Exception as e:\n        print("cov.stop:", e, file=sys.stderr)\n    cov.save()\n    open(os.path.join(DATA, "saved.ok"), "w").write("ok")\n    os._exit(0)\n\n@app.route("/__stop__")\ndef _stop():\n    threading.Timer(0.2, save_and_exit).start()\n    return "stopping"\n\ndef watch_flag():                      # backup: step 4 can also ask to stop by creating stop.flag\n    flag = os.path.join(DATA, "stop.flag")\n    while True:\n        if os.path.exists(flag):\n            save_and_exit()\n        time.sleep(0.5)\nthreading.Thread(target=watch_flag, daemon=True).start()\n\napp.run(port=PORT, threaded=True, use_reloader=False)\n', 'analyse_app.py': '# Links recorded pages to the app\'s routes, templates and source files (runs inside the app\'s venv)\nimport os, sys, json, glob, coverage\nsys.path.insert(0, os.getcwd())\nfrom urllib.parse import urlparse\nfrom jinja2 import meta\nDATA = sys.argv[1]; APPDIR = os.getcwd()\nfrom app import create_app\napp = create_app()\nadapter = app.url_map.bind("127.0.0.1")\n\ndef endpoint(url):\n    try:\n        return adapter.match(urlparse(url).path, method="GET")[0]\n    except Exception:\n        try:\n            return adapter.match(urlparse(url).path, method="POST")[0]\n        except Exception:\n            return "unknown"\n\ndef rel(p):\n    return os.path.relpath(p, APPDIR).replace("\\\\", "/")\n\ndef template_closure(name, out):\n    if name in out: return\n    src, filename, _ = app.jinja_env.loader.get_source(app.jinja_env, name)\n    out[name] = rel(filename)\n    for ref in meta.find_referenced_templates(app.jinja_env.parse(src)):\n        if ref: template_closure(ref, out)\n\n# 1. endpoint of every recorded page and navigation-menu link\nurls = set()\nfor f in glob.glob(os.path.join(DATA, "traces", "*.json")):\n    for s in json.load(open(f, encoding="utf-8"))["steps"]:\n        urls.add(s["url"])\n        for _, href in s["nav"]:\n            urls.add("http://127.0.0.1" + href if href.startswith("/") else href)\nendpoints = {u: endpoint(u) for u in urls}\n\n# 2. files executed for each endpoint (coverage contexts) + files run only at start-up\nart = {}\nstartup = set()\ncd = coverage.CoverageData(basename=os.path.join(DATA, ".coverage")); cd.read()\nfor f in cd.measured_files():\n    ctxs = set()\n    for ln, cs in (cd.contexts_by_lineno(f) or {}).items():\n        ctxs.update(cs)\n    named = [c for c in ctxs if c]\n    for c in named:\n        art.setdefault(c, set()).add(rel(f))\n    if not named:\n        startup.add(rel(f))\n\n# 3. templates rendered for each endpoint, including base templates they extend\ntl = json.load(open(os.path.join(DATA, "templates.json")))\nfor ep, names in tl.items():\n    closure = {}\n    for n in names: template_closure(n, closure)\n    art.setdefault(ep, set()).update(closure.values())\n\njson.dump({"endpoints": endpoints,\n           "artefacts": {k: sorted(v) for k, v in art.items()},\n           "startup_only": sorted(startup)},\n          open(os.path.join(DATA, "analysis.json"), "w"), indent=1)\nprint("analysis ok")\n', 'build_graph.py': '# Builds the UI state-transition graph G(V, E), test paths and artefact map A (step 4)\nimport os, sys, json, glob, hashlib\nimport networkx as nx\nDATA = sys.argv[1]\nan = json.load(open(os.path.join(DATA, "analysis.json")))\nEP, ART = an["endpoints"], an["artefacts"]\n\ndef ep_of(url):\n    return EP.get(url, "unknown")\n\ndef state_key(step):\n    sig = hashlib.sha1(json.dumps([step["tags"], step["inputs"]]).encode()).hexdigest()[:6]\n    return ep_of(step["url"]) + "#" + sig\n\ntraces = [json.load(open(f, encoding="utf-8")) for f in sorted(glob.glob(os.path.join(DATA, "traces", "*.json")))]\n\n# ----- states (V) -----\nstates, names = {}, {}\nfor t in traces:\n    for s in t["steps"]:\n        k = state_key(s)\n        if k not in states:\n            states[k] = {"endpoint": ep_of(s["url"]), "example_title": s["title"], "example_url": s["url"], "nav": s["nav"]}\norder = sorted(states, key=lambda k: (states[k]["endpoint"] != "auth.login", states[k]["endpoint"], k))\nfor i, k in enumerate(order):\n    names[k] = "v%d" % i\n\nG = nx.MultiDiGraph()\nfor k in order:\n    st = states[k]\n    G.add_node(names[k], key=k, endpoint=st["endpoint"], title=st["example_title"],\n               files=ART.get(st["endpoint"], []))\n\n# ----- transitions (E) and test paths -----\npaths, types = {}, {}\nfor t in traces:\n    seq, prev = [], None\n    for s in t["steps"]:\n        cur = names[state_key(s)]\n        if prev is None or s["action"] == "open":\n            seq.append(cur)\n            if prev is not None:\n                lab = "open " + s["label"].replace("http://127.0.0.1:5001", "")\n                G.add_edge(prev, cur, key=lab, label=lab, kind="test")\n        else:\n            G.add_edge(prev, cur, key=s["label"], label=s["label"], kind="test")\n            seq.append(cur)\n        prev = cur\n    paths[t["test"]] = seq; types[t["test"]] = t["type"]\n\n# ----- candidate transitions from the navigation menu (used only for planning) -----\nfirst_state = {}\nfor k in order:\n    first_state.setdefault(states[k]["endpoint"], names[k])\nexisting = {(u, v, k) for u, v, k in G.edges(keys=True)}\nfor k in order:\n    for text, href in states[k]["nav"]:\n        tgt_ep = EP.get("http://127.0.0.1" + href if href.startswith("/") else href)\n        if tgt_ep in first_state and (names[k], first_state[tgt_ep], text) not in existing:\n            G.add_edge(names[k], first_state[tgt_ep], key=text, label=text, kind="menu")\n\n# ----- save -----\nout = {"nodes": [dict(id=n, **G.nodes[n]) for n in G.nodes],\n       "edges": [dict(source=u, target=v, **d) for u, v, d in G.edges(data=True)],\n       "paths": paths, "types": types, "startup_only": an["startup_only"]}\njson.dump(out, open(os.path.join(DATA, "graph.json"), "w"), indent=1)\n\n# ----- summary -----\ntest_edges = sum(1 for *_, d in G.edges(data=True) if d["kind"] == "test")\nprint("UI STATE-TRANSITION GRAPH")\nprint("  States |V|            :", G.number_of_nodes())\nprint("  Test transitions      :", test_edges)\nprint("  Menu transitions      :", G.number_of_edges() - test_edges)\nprint("  Tests recorded        :", len(paths))\nprint("  Start-up-only files   :", len(an["startup_only"]))\nprint()\nfor n in G.nodes:\n    d = G.nodes[n]\n    print("  %-4s %-26s %d files" % (n, d["endpoint"], len(d["files"])))\n\n# ----- picture -----\ntry:\n    import matplotlib; matplotlib.use("Agg")\n    import matplotlib.pyplot as plt\n    S = nx.DiGraph()\n    for u, v, d in G.edges(data=True):\n        if d["kind"] == "test": S.add_edge(u, v)\n    S.add_nodes_from(G.nodes)\n    root = names[order[0]]\n    dist = nx.single_source_shortest_path_length(S, root)\n    for n in S.nodes:\n        S.nodes[n]["layer"] = dist.get(n, max(dist.values()) + 1)\n    pos = nx.multipartite_layout(S, subset_key="layer", align="vertical")\n    pos = {n: (x, -y) for n, (x, y) in pos.items()}\n    plt.figure(figsize=(12, 7))\n    nx.draw_networkx_nodes(S, pos, node_color="#dbe8f5", edgecolors="#1f4e79", node_size=2300)\n    nx.draw_networkx_labels(S, pos, {n: n + "\\n" + (lambda e: e.replace("_", "\\n") if len(e) > 12 else e)(G.nodes[n]["endpoint"].split(".")[-1]) for n in S}, font_size=8)\n    nx.draw_networkx_edges(S, pos, arrows=True, arrowsize=14, node_size=2300, connectionstyle="arc3,rad=0.08")\n    plt.axis("off"); plt.tight_layout()\n    plt.savefig(os.path.join(DATA, "graph.png"), dpi=150)\n    print("\\n  Picture saved:", os.path.join(DATA, "graph.png"))\nexcept Exception as e:\n    print("  (picture not drawn:", e, ")")\n'}

def ensure_psutil():
    try:
        import psutil
    except ImportError:
        print("    (installing psutil, one time only ...)")
        subprocess.run([PY, "-m", "pip", "install", "-q", "--disable-pip-version-check", "psutil"],
                       capture_output=True, creationflags=NOWIN)
        import psutil
    return psutil

def kill_old_servers():
    """Close Microblog copies left running by earlier steps (on Windows the venv python starts a child process)."""
    ps = ensure_psutil(); n = 0
    for p in ps.process_iter(["pid", "name", "cmdline"]):
        try:
            cl = " ".join(p.info["cmdline"] or [])
            if p.info["pid"] != os.getpid() and "python" in (p.info["name"] or "").lower() and \
               (("flask" in cl and " run" in cl) or "server_wrapper.py" in cl):
                p.kill(); n += 1
        except Exception:
            pass
    time.sleep(1)
    return n

def server_answers():
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{PORT}/auth/login", timeout=3); return True
    except Exception:
        return False

def stop_tree(proc):
    ps = ensure_psutil()
    try:
        parent = ps.Process(proc.pid)
        for c in parent.children(recursive=True):
            c.kill()
        parent.kill()
    except Exception:
        pass

def write_files():
    TESTS.mkdir(parents=True, exist_ok=True); TOOLS.mkdir(parents=True, exist_ok=True)
    for name, text in FILES.items():
        folder = TESTS if name in ("conftest.py", "pages.py", "test_microblog.py") else TOOLS
        (folder / name).write_text(text, encoding="utf-8")

def check(r, what):
    if r.returncode != 0:
        print(r.stdout[-2000:]); print(r.stderr[-2000:])
        raise SystemExit("FAILED: " + what + ". Send me a screenshot.")

write_files()
print("0/5 Recorder files written")
if DATA.exists(): shutil.rmtree(DATA)
(DATA / "traces").mkdir(parents=True)

n = kill_old_servers()
print("    Closed %d old Microblog copies" % n)
if server_answers():
    raise SystemExit("FAILED: an old Microblog is still running. Restart the laptop, then run step 4 again.")
print("1/5 Restoring the database snapshot ...")
shutil.copy(BASE / "snapshots" / "microblog_app.db", APP / "app.db")

print("2/5 Starting Microblog with coverage ...")
env = dict(os.environ, FLASK_APP="microblog.py", COVERAGE_CORE="ctrace")
LOG = open(DATA / "server_log.txt", "w")
srv = subprocess.Popen([str(VPY), str(TOOLS / "server_wrapper.py"), str(DATA), str(PORT)], cwd=APP, env=env,
                       stdout=LOG, stderr=LOG, creationflags=NOWIN)
up = False
for _ in range(40):
    time.sleep(1)
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{PORT}/auth/login", timeout=3); up = True; break
    except Exception:
        pass
if not up:
    stop_tree(srv); raise SystemExit("FAILED: Microblog did not start. Send me a screenshot.")

print("3/5 Running the 20 tests with the recorder (about 1-2 minutes) ...")
r = subprocess.run([PY, "-m", "pytest", str(TESTS), "-q", "-p", "no:cacheprovider"], cwd=TESTS,
                   env=dict(os.environ, RECORD_DIR=str(DATA / "traces")),
                   capture_output=True, text=True, creationflags=NOWIN)
print("    Saving coverage data (can take up to 1 minute) ...")
(DATA / "stop.flag").write_text("stop")
try:
    urllib.request.urlopen(f"http://127.0.0.1:{PORT}/__stop__", timeout=5)
except Exception:
    pass
for _ in range(180):                      # wait until the server has finished saving
    if (DATA / "saved.ok").exists() and srv.poll() is not None:
        break
    time.sleep(1)
if srv.poll() is None:
    stop_tree(srv)
LOG.close()
if not (DATA / "saved.ok").exists():
    print((DATA / "server_log.txt").read_text(errors="replace")[-2500:])
    raise SystemExit("FAILED: coverage data was not saved. Send me a screenshot.")
last = [l for l in r.stdout.splitlines() if "passed" in l or "failed" in l]
print("    " + (last[-1] if last else "?"))
check(r, "running the tests")

print("4/5 Linking pages to routes, templates and files ...")
check(subprocess.run([str(VPY), str(TOOLS / "analyse_app.py"), str(DATA)], cwd=APP, env=env,
                     capture_output=True, text=True, creationflags=NOWIN), "analysis")

print("5/5 Building the graph ...\n")
r = subprocess.run([PY, str(TOOLS / "build_graph.py"), str(DATA)], capture_output=True, text=True, creationflags=NOWIN)
print(r.stdout); check(r, "building the graph")
if " 0 files" in r.stdout:
    print((DATA / "server_log.txt").read_text(errors="replace")[-2500:])
    raise SystemExit("FAILED: pages were not linked to files. Send me a screenshot.")
print("GRAPH OK  :)   Results folder:", DATA)
