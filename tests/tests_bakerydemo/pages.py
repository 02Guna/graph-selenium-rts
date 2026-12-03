# Page objects for the Wagtail Bakery Demo (Page Object pattern)
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from conftest import BASE_URL, PLAN_MODE, COUNTS, note_navigation

class Page:
    def __init__(self, d):
        self.d = d
        self.wait = WebDriverWait(d, 10)
    def _click(self, el):
        """Click and wait until the browser has loaded the next page."""
        old = self.d.find_element(By.TAG_NAME, "html")
        el.click()
        try:
            WebDriverWait(self.d, 10).until(EC.staleness_of(old))
        except Exception:
            pass
    def click_link(self, text):
        self._click(self.wait.until(EC.element_to_be_clickable((By.LINK_TEXT, text))))
    def click_href(self, href):        # e.g. a bread card: href="/breads/anpan/"
        self._click(self.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "main a[href='%s']" % href))))
    def click_button_text(self, text):
        self._click(self.wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//main//button[normalize-space()='%s'] | //main//input[@type='submit' and @value='%s']" % (text, text)))))
    def type(self, field_id, text):
        el = self.wait.until(EC.visibility_of_element_located((By.ID, field_id)))
        el.clear(); el.send_keys(text)
    def heading(self):
        return self.wait.until(EC.visibility_of_element_located((By.TAG_NAME, "h1"))).text
    def heading_is(self, text):
        try:
            self.wait.until(lambda d: d.find_element(By.TAG_NAME, "h1").text.strip() == text); return True
        except Exception:
            return False
    def has_text(self, text):
        try:
            self.wait.until(lambda d: text in d.page_source); return True
        except Exception:
            return False
    def nav(self, text):               # main menu: Breads, Locations, Blog, Recipes, Gallery, Contact Us, About
        self._click(self.wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//nav[contains(@class,'navigation__desktop')]//a[normalize-space()='%s']" % text))))
    def search(self, words):           # search box in the page header
        box = self.wait.until(EC.visibility_of_element_located((By.ID, "search-input")))
        box.clear(); box.send_keys(words)
        old = self.d.find_element(By.TAG_NAME, "html")
        box.submit()
        try: WebDriverWait(self.d, 10).until(EC.staleness_of(old))
        except Exception: pass
        note_navigation(self.d, "Search", BASE_URL + "/search/")

def public_home(d):
    """Open the public home page. In planned mode, reach it from the current public page
    through the logo link (one step) instead of reopening the site."""
    p = Page(d)
    on_public = d.current_url.startswith(BASE_URL) and "/admin" not in d.current_url
    if PLAN_MODE and on_public:
        if d.current_url.rstrip("/") != BASE_URL:
            p._click(p.wait.until(EC.element_to_be_clickable((By.XPATH, "//div[@data-navigation]/a[contains(@class,'navigation__logo')]"))))
    else:
        d.get(BASE_URL + "/")
    return p

def admin_logged_in(d, user="admin", password="changeme"):
    """Log in to the Wagtail admin. In planned mode, reuse the session if already logged in."""
    p = Page(d)
    if PLAN_MODE and d._user == user:
        return p
    d.get(BASE_URL + "/admin/login/")
    p.type("id_username", user); p.type("id_password", password)
    p._click(p.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "form button[type=submit]"))))
    p.wait.until(lambda drv: drv.current_url.rstrip("/").endswith("/admin"))
    d._user = user; COUNTS["logins"] += 1
    return p

def admin_open(d, path):
    """Go to an admin page (the admin menu is a collapsible sidebar, so tests use its URLs)."""
    if not d.current_url.endswith(path):
        d.get(BASE_URL + path)
    return Page(d)

def logout_if_needed(d):
    if PLAN_MODE and d._user:
        admin_logout(d)

def admin_logout(d):
    p = Page(d)
    if "/admin" not in d.current_url:
        d.get(BASE_URL + "/admin/")
    p.wait.until(EC.element_to_be_clickable((By.XPATH, "//aside//button[normalize-space()='Admin']"))).click()
    import time
    for attempt in range(10):                     # the account menu slides open; retry until clickable
        try:
            time.sleep(0.3)
            p._click(d.find_element(By.XPATH, "//form[contains(@action,'/admin/logout/')]//button"))
            break
        except Exception:
            if attempt == 9: raise
    d._user = None
    return p
