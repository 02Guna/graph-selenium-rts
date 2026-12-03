# Shared Selenium setup: browser, recorder (step 4), counters, planned mode (C4) and test ordering
import os, re, json, time, pytest
from selenium import webdriver
from selenium.webdriver.support.events import EventFiringWebDriver, AbstractEventListener

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:5001")
NAV_SELECTOR = os.environ.get("NAV_SELECTOR", "nav a.nav-link")
ROOT_SELECTOR = os.environ.get("ROOT_SELECTOR", "body > .container")
RECORD_DIR = os.environ.get("RECORD_DIR")       # step 4: switch the recorder on
PLAN_MODE = bool(os.environ.get("PLAN_MODE"))    # C4: one browser session, planned navigation
COUNT_FILE = os.environ.get("COUNT_FILE")       # where to save navigation counts
TEST_ORDER = os.environ.get("TEST_ORDER")       # comma-separated test names to run, in this order
COUNTS = {"browser_starts": 0, "page_opens": 0, "clicks": 0, "logins": 0}

def pytest_configure(config):
    for m in ["readonly", "statechanging", "sessionending"]:
        config.addinivalue_line("markers", m + ": test type used by Algorithm 2")

def pytest_collection_modifyitems(session, config, items):
    if not TEST_ORDER:
        return
    wanted = [t for t in TEST_ORDER.split(",") if t]
    by_name = {it.name: it for it in items}
    keep = [by_name[t] for t in wanted if t in by_name]
    config.hook.pytest_deselected(items=[it for it in items if it not in keep])
    items[:] = keep

def pytest_sessionfinish(session, exitstatus):
    if COUNT_FILE:
        with open(COUNT_FILE, "w") as f:
            json.dump(COUNTS, f)

def note_navigation(d, label, target):
    """Record a navigation that is not a click (e.g. a form submitted with the Enter key)."""
    rec = getattr(d, "_rec", None)
    if rec is not None:
        rec.after_submit_wait(d, label, target)
    elif COUNT_FILE:
        COUNTS["clicks"] += 1

class Counter(AbstractEventListener):
    def after_navigate_to(self, url, driver):
        COUNTS["page_opens"] += 1
    def after_click(self, element, driver):
        COUNTS["clicks"] += 1

SNAPSHOT_JS = r"""
const sel = arguments[0], navSel = arguments[1];
let root = null;
for (const s of sel.split(',')) { root = root || document.querySelector(s.trim()); }
root = root || document.body;
const tags = new Set();
root.querySelectorAll('*').forEach(e => { if (!e.closest('.alert')) tags.add(e.tagName.toLowerCase()); });
const inputs = new Set();
root.querySelectorAll('input,textarea,select').forEach(e => {
  const n = e.name || e.id || ''; if (!n.startsWith('csrf')) inputs.add(n + ':' + (e.type || ''));
});
const nav = [...document.querySelectorAll(navSel)].map(a => [a.textContent.trim(), a.getAttribute('href')]);
const h1 = document.querySelector('h1');
return {url: location.href, tags: [...tags].sort(), inputs: [...inputs].sort(), nav: nav,
        title: h1 ? h1.textContent.trim() : document.title};
"""

class Recorder(AbstractEventListener):
    def __init__(self):
        self.steps = []; self.pending = None; self.target = ""; self.owner = None
    def snap(self, driver, action, label, target=""):
        try:
            s = getattr(driver, "wrapped_driver", driver).execute_script(SNAPSHOT_JS, ROOT_SELECTOR, NAV_SELECTOR)
        except Exception:
            return
        s["action"] = action; s["label"] = label; s["target"] = target
        s["user"] = getattr(self.owner, "_user", None) if self.owner is not None else None
        self.steps.append(s)
    def after_navigate_to(self, url, driver):
        self.snap(driver, "open", url, url)
    def before_click(self, element, driver):
        try:
            self.pending = (element.text or element.get_attribute("value") or element.tag_name).strip()
            self.pending = self.pending.split("\n")[0].strip()          # first line of a card link
            self.pending = re.sub(r"\s*\d+$", "", self.pending)        # e.g. "Messages 1" -> "Messages"
            self.target = getattr(driver, "wrapped_driver", driver).execute_script(
                "const e = arguments[0]; return e.form ? e.form.action : (e.href || '');",
                getattr(element, "wrapped_element", element))
            getattr(driver, "wrapped_driver", driver).execute_script("window.__recMarker = 1;")
        except Exception:
            self.pending = "click"
    def after_submit_wait(self, driver, label, target):
        self.snap(driver, "click", label, target)
    def after_click(self, element, driver):
        d = getattr(driver, "wrapped_driver", driver)
        end = time.time() + 3                    # wait until the new page has replaced the old one
        while time.time() < end:
            try:
                if d.execute_script("return window.__recMarker === undefined && document.readyState !== 'loading';"):
                    break
            except Exception:
                pass
            time.sleep(0.05)
        self.snap(driver, "click", self.pending, self.target)

def _scope(fixture_name, config):
    return "session" if PLAN_MODE else "function"

@pytest.fixture(scope=_scope)
def driver(request):
    opts = webdriver.ChromeOptions()
    opts.add_argument("--headless=new")
    opts.add_argument("--window-size=1366,900")
    opts.add_argument("--lang=en-US")
    opts.page_load_strategy = "eager"
    if os.name != "nt":                      # Linux only
        opts.add_argument("--no-sandbox"); opts.add_argument("--disable-dev-shm-usage")
    if os.environ.get("CHROMEDRIVER"):       # only for my test machine; not needed on Windows
        from selenium.webdriver.chrome.service import Service
        d = webdriver.Chrome(options=opts, service=Service(os.environ["CHROMEDRIVER"], service_args=["--disable-build-check"]))
    else:
        d = webdriver.Chrome(options=opts)     # Selenium Manager finds ChromeDriver automatically
    d.implicitly_wait(0)
    if os.environ.get("CTX_URL"):            # baseline C2: tell the server which test is running
        import urllib.request
        urllib.request.urlopen(os.environ["CTX_URL"] + "?name=" + request.node.name, timeout=10)
    COUNTS["browser_starts"] += 1
    rec = None
    if RECORD_DIR:
        rec = Recorder(); d = EventFiringWebDriver(d, rec); rec.owner = d
    elif COUNT_FILE:
        d = EventFiringWebDriver(d, Counter())
    d._user = None                           # who is logged in (used in planned mode)
    d._rec = rec
    yield d
    if rec is not None:
        marks = [m.name for m in request.node.iter_markers() if m.name in ("readonly", "statechanging", "sessionending")]
        out = {"test": request.node.name, "type": marks[0] if marks else "statechanging", "steps": rec.steps}
        with open(os.path.join(RECORD_DIR, request.node.name + ".json"), "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1)
    d.quit()
