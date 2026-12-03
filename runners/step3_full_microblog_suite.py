# STEP 3: Full Microblog Selenium suite (20 tests)
# This script first writes the test files into Documents\dissertation\tests\tests_microblog
# How to run: open in IDLE, then press F5. It takes about 2 minutes.
import os, sys, subprocess, time, shutil, urllib.request
from pathlib import Path

BASE = Path.home() / "Documents" / "dissertation"
APP = BASE / "apps" / "microblog"
VENV = BASE / "venvs" / "microblog"
TESTS = BASE / "tests" / "tests_microblog"
PORT = 5001
WIN = os.name == "nt"
PY = sys.executable.replace("pythonw.exe", "python.exe")
VPY = VENV / ("Scripts/python.exe" if WIN else "bin/python")
NOWIN = subprocess.CREATE_NO_WINDOW if WIN else 0

FILES = {'conftest.py': '# Shared setup for the Microblog Selenium tests\nimport os, pytest\nfrom selenium import webdriver\n\nBASE_URL = "http://127.0.0.1:5001"\n\ndef pytest_configure(config):\n    for m in ["readonly", "statechanging", "sessionending"]:\n        config.addinivalue_line("markers", m + ": test type used by Algorithm 2")\n\n@pytest.fixture\ndef driver():\n    opts = webdriver.ChromeOptions()\n    opts.add_argument("--headless=new")\n    opts.add_argument("--window-size=1366,900")\n    opts.add_argument("--lang=en-US")\n    opts.page_load_strategy = "eager"\n    if os.name != "nt":                      # Linux only\n        opts.add_argument("--no-sandbox"); opts.add_argument("--disable-dev-shm-usage")\n    if os.environ.get("CHROMEDRIVER"):       # only for my test machine; not needed on Windows\n        from selenium.webdriver.chrome.service import Service\n        d = webdriver.Chrome(options=opts, service=Service(os.environ["CHROMEDRIVER"], service_args=["--disable-build-check"]))\n    else:\n        d = webdriver.Chrome(options=opts)     # Selenium Manager finds ChromeDriver automatically\n    d.implicitly_wait(0)\n    yield d\n    d.quit()\n', 'pages.py': '# Page objects for Microblog (Page Object pattern)\nfrom selenium.webdriver.common.by import By\nfrom selenium.webdriver.support.ui import WebDriverWait\nfrom selenium.webdriver.support import expected_conditions as EC\nfrom conftest import BASE_URL\n\nclass Page:\n    def __init__(self, d):\n        self.d = d\n        self.wait = WebDriverWait(d, 10)\n    def click_link(self, text):\n        self.wait.until(EC.element_to_be_clickable((By.LINK_TEXT, text))).click()\n    def type(self, field_id, text):\n        el = self.wait.until(EC.visibility_of_element_located((By.ID, field_id)))\n        el.clear(); el.send_keys(text)\n    def submit(self):\n        self.wait.until(EC.element_to_be_clickable((By.ID, "submit"))).click()\n    def heading(self):\n        return self.wait.until(EC.visibility_of_element_located((By.TAG_NAME, "h1"))).text\n    def flash(self):\n        return self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".alert"))).text\n    def nav(self, text):          # navbar link: Home, Explore, Messages, Profile, Logout\n        self.wait.until(EC.element_to_be_clickable((By.PARTIAL_LINK_TEXT, text))).click()\n\nclass LoginPage(Page):\n    def open(self):\n        self.d.get(BASE_URL + "/auth/login"); return self\n    def login(self, user="susan", password="cat123"):\n        self.type("username", user); self.type("password", password); self.submit()\n        self.wait.until(EC.url_contains("/index"))\n', 'test_microblog.py': '# Microblog Selenium test suite (20 tests). t1-t5 are the examples in Table 3.3.\nimport time, pytest\nfrom selenium.webdriver.common.by import By\nfrom pages import Page, LoginPage\nfrom conftest import BASE_URL\n\ndef logged_in(driver, user="susan"):\n    LoginPage(driver).open().login(user)\n    return Page(driver)\n\n# ---------- t1-t5: the five example tests ----------\n@pytest.mark.sessionending\ndef test_logout(driver):                      # t1\n    p = logged_in(driver); p.nav("Logout")\n    assert p.heading() == "Sign In"\n\n@pytest.mark.statechanging\ndef test_edit_profile(driver):                # t2\n    p = logged_in(driver); p.nav("Profile"); p.click_link("Edit your profile")\n    p.type("about_me", "I test web apps with Selenium."); p.submit()\n    assert "Your changes have been saved." in p.flash()\n\n@pytest.mark.statechanging\ndef test_send_message(driver):                # t3\n    p = logged_in(driver); p.nav("Explore"); p.click_link("john")\n    p.click_link("Send private message")\n    p.type("message", "Hi John, this is a test message."); p.submit()\n    assert "Your message has been sent." in p.flash()\n\n@pytest.mark.statechanging\ndef test_register(driver):                    # t4\n    p = LoginPage(driver).open(); p.click_link("Click to Register!")\n    name = "user%d" % int(time.time() * 1000)\n    p.type("username", name); p.type("email", name + "@example.com")\n    p.type("password", "pass123"); p.type("password2", "pass123"); p.submit()\n    assert "Congratulations, you are now a registered user!" in p.flash()\n\n@pytest.mark.readonly\ndef test_view_messages(driver):               # t5\n    p = logged_in(driver); p.nav("Messages")\n    assert p.heading() == "Messages"\n\n# ---------- authentication ----------\n@pytest.mark.readonly\ndef test_login_success_shows_greeting(driver):\n    p = logged_in(driver)\n    assert p.heading() == "Hi, susan!"\n\n@pytest.mark.readonly\ndef test_login_wrong_password(driver):\n    p = LoginPage(driver).open()\n    p.type("username", "susan"); p.type("password", "wrong"); p.submit()\n    assert "Invalid username or password" in p.flash()\n\n@pytest.mark.readonly\ndef test_login_required_redirects(driver):\n    driver.get(BASE_URL + "/index"); p = Page(driver)\n    assert p.heading() == "Sign In" and "Please log in to access this page." in p.flash()\n\n@pytest.mark.readonly\ndef test_register_password_mismatch(driver):\n    p = LoginPage(driver).open(); p.click_link("Click to Register!")\n    p.type("username", "newuser"); p.type("email", "newuser@example.com")\n    p.type("password", "pass123"); p.type("password2", "other"); p.submit()\n    assert p.heading() == "Register" and "Field must be equal to password." in driver.page_source\n\n@pytest.mark.readonly\ndef test_register_duplicate_username(driver):\n    p = LoginPage(driver).open(); p.click_link("Click to Register!")\n    p.type("username", "john"); p.type("email", "another@example.com")\n    p.type("password", "pass123"); p.type("password2", "pass123"); p.submit()\n    assert "Please use a different username." in driver.page_source\n\n@pytest.mark.readonly\ndef test_reset_password_page(driver):\n    p = LoginPage(driver).open(); p.click_link("Click to Reset It")\n    assert p.heading() == "Reset Password"\n\n# ---------- posts ----------\n@pytest.mark.readonly\ndef test_home_shows_followed_posts(driver):\n    p = logged_in(driver)\n    assert "Hello from John" in driver.page_source\n\n@pytest.mark.readonly\ndef test_explore_shows_all_posts(driver):\n    p = logged_in(driver, "john"); p.nav("Explore")\n    assert "Hello from Susan" in driver.page_source and "Hello from John" in driver.page_source\n\n@pytest.mark.statechanging\ndef test_create_post(driver):\n    p = logged_in(driver)\n    p.type("post", "My first Selenium post"); p.submit()\n    assert "Your post is now live!" in p.flash()\n\n# ---------- profiles and following ----------\n@pytest.mark.readonly\ndef test_view_own_profile(driver):\n    p = logged_in(driver); p.nav("Profile")\n    assert p.heading() == "User: susan" and "Edit your profile" in driver.page_source\n\n@pytest.mark.readonly\ndef test_view_other_profile(driver):\n    p = logged_in(driver); p.nav("Explore"); p.click_link("john")\n    assert p.heading() == "User: john" and "followers" in driver.page_source\n\n@pytest.mark.readonly\ndef test_edit_profile_form_prefilled(driver):\n    p = logged_in(driver); p.nav("Profile"); p.click_link("Edit your profile")\n    assert p.heading() == "Edit Profile"\n    assert driver.find_element(By.ID, "username").get_attribute("value") == "susan"\n\n@pytest.mark.statechanging\ndef test_unfollow_user(driver):\n    p = logged_in(driver); p.nav("Explore"); p.click_link("john")\n    p.wait.until(lambda d: d.find_element(By.CSS_SELECTOR, "input[value=\'Unfollow\']")).click()\n    assert "You are not following john." in p.flash()\n    # follow again so that other tests see the same data\n    p.wait.until(lambda d: d.find_element(By.CSS_SELECTOR, "input[value=\'Follow\']")).click()\n\n@pytest.mark.statechanging\ndef test_follow_user(driver):\n    p = logged_in(driver, "john"); p.nav("Explore"); p.click_link("susan")\n    p.wait.until(lambda d: d.find_element(By.CSS_SELECTOR, "input[value=\'Follow\']")).click()\n    assert "You are following susan!" in p.flash()\n\n# ---------- messages ----------\n@pytest.mark.readonly\ndef test_received_message_listed(driver):\n    p = logged_in(driver); p.nav("Messages")\n    assert "Welcome to Microblog, Susan!" in driver.page_source\n'}

TESTS.mkdir(parents=True, exist_ok=True)
for name, text in FILES.items():
    (TESTS / name).write_text(text, encoding="utf-8")
print("0/3 Test files written to", TESTS)

print("1/3 Restoring the database snapshot ...")
SEED = r"""
import sqlalchemy as sa
from app import create_app, db
from app.models import User, Post, Message
app = create_app()
with app.app_context():
    s = db.session.scalar(sa.select(User).where(User.username == "susan"))
    j = db.session.scalar(sa.select(User).where(User.username == "john"))
    if not db.session.scalar(sa.select(Post).where(Post.body == "Hello from Susan")):
        db.session.add(Post(body="Hello from Susan", author=s))
        db.session.add(Message(author=j, recipient=s, body="Welcome to Microblog, Susan!"))
        db.session.commit()
print("seed ok")
"""
snap = BASE / "snapshots" / "microblog_app.db"
shutil.copy(snap, APP / "app.db")
r = subprocess.run([str(VPY), "-c", SEED], cwd=APP, env=dict(os.environ, FLASK_APP="microblog.py"),
                   capture_output=True, text=True, creationflags=NOWIN)
if r.returncode != 0:
    print(r.stderr[-1500:]); raise SystemExit("FAILED: adding test data")
shutil.copy(APP / "app.db", snap)
print("    Extra test data added to the snapshot")
shutil.copy(BASE / "snapshots" / "microblog_app.db", APP / "app.db")

print("2/3 Starting Microblog ...")
env = dict(os.environ, FLASK_APP="microblog.py")
srv = subprocess.Popen([str(VPY), "-m", "flask", "run", "--port", str(PORT)], cwd=APP, env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NOWIN)
try:
    for _ in range(30):
        time.sleep(1)
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{PORT}/auth/login", timeout=3); break
        except Exception:
            pass
    print("3/3 Running the Selenium tests (Chrome runs hidden) ...\n")
    t0 = time.perf_counter()
    r = subprocess.run([PY, "-m", "pytest", str(TESTS), "-v", "-p", "no:cacheprovider"],
                       cwd=TESTS, capture_output=True, text=True, creationflags=NOWIN)
    secs = time.perf_counter() - t0
    lines = [l for l in r.stdout.splitlines() if "PASSED" in l or "FAILED" in l or "ERROR" in l or "passed" in l or "failed" in l]
    print("\n".join(lines) if lines else r.stdout[-3000:] + r.stderr[-2000:])
    print("\nTime: %.1f seconds" % secs)
    print("\nALL TESTS PASSED  :)" if r.returncode == 0 else "\nSOME TESTS FAILED. Send me a screenshot.")
finally:
    srv.terminate()
