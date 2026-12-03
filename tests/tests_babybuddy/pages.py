# Page objects for Baby Buddy (Page Object pattern)
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from conftest import BASE_URL, PLAN_MODE, COUNTS, note_navigation

MENUS = {"Children": "nav-children-menu-link", "Measurements": "nav-measurements-menu-link",
         "Activities": "nav-activity-menu-link", "Timers": "nav-timer-menu-link", "User": "nav-user-menu-link"}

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
        self._click(self.wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//div[starts-with(@id,'view-')]//a[normalize-space()='%s']" % text))))
    def click_href(self, href):
        sel = "div[id^='view-'] a[href='%s']" % href
        try:
            self._click(WebDriverWait(self.d, 3).until(EC.element_to_be_clickable((By.CSS_SELECTOR, sel))))
        except Exception:                # small icon buttons may be covered: click them with JavaScript
            el = self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, sel)))
            old = self.d.find_element(By.TAG_NAME, "html")
            self.d.execute_script("arguments[0].click();", el)
            WebDriverWait(self.d, 10).until(EC.staleness_of(old))
            note_navigation(self.d, href, BASE_URL + href)
    def click_title(self, title):        # icon button with a title, e.g. "Reports"
        self._click(self.wait.until(EC.element_to_be_clickable(
            (By.CSS_SELECTOR, "div[id^='view-'] a[title='%s']" % title))))
    def nav(self, text):                 # top-level menu link: Dashboard, Timeline
        self._click(self.wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//div[@id='navbar-app']//a[contains(@class,'nav-link') and normalize-space()='%s']" % text))))
    def menu(self, menu, item):          # dropdown menu, e.g. menu("Activities", "Feedings")
        self.wait.until(EC.element_to_be_clickable((By.ID, MENUS[menu]))).click()
        self._click(self.wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//a[@id='%s']/following-sibling::*//*[(self::a or self::button) and normalize-space()='%s']"
             % (MENUS[menu], item)))))
    def set_value(self, field_id, value):
        el = self.wait.until(EC.presence_of_element_located((By.ID, field_id)))
        self.d.execute_script("arguments[0].value = arguments[1];", el, value)
    def set_minutes_ago(self, field_id, minutes):   # datetime-local field, in the browser's time
        el = self.wait.until(EC.presence_of_element_located((By.ID, field_id)))
        self.d.execute_script("""
            const d = new Date(Date.now() - arguments[1] * 60000);
            const p = n => String(n).padStart(2, '0');
            arguments[0].value = d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate()) +
                                 'T' + p(d.getHours()) + ':' + p(d.getMinutes());""", el, minutes)
    def check(self, field_id):           # radio button or checkbox (some are styled as pills)
        el = self.wait.until(EC.presence_of_element_located((By.ID, field_id)))
        if not el.is_selected():
            self.d.execute_script("arguments[0].click();", el)
    def type(self, field_id, text):
        el = self.wait.until(EC.visibility_of_element_located((By.ID, field_id)))
        el.clear(); el.send_keys(text)
    def submit(self):
        child = self.d.find_elements(By.CSS_SELECTOR, "input[name='child'][value='1']")
        if child and not child[0].is_selected():          # choose the child "Baby Test"
            self.d.execute_script("arguments[0].click();", child[0])
        self._click(self.wait.until(EC.element_to_be_clickable(
            (By.CSS_SELECTOR, "div[id^='view-'] form button[type=submit], div[id^='view-'] form input[type=submit]"))))
    def title_is(self, text):
        try:
            self.wait.until(lambda d: d.title.startswith(text)); return True
        except Exception:
            return False
    def has_text(self, text):
        try:
            self.wait.until(lambda d: text in d.page_source); return True
        except Exception:
            return False

def login(d, user="admin", password="admin"):
    p = Page(d)
    d.find_element(By.NAME, "username").clear(); d.find_element(By.NAME, "username").send_keys(user)
    d.find_element(By.NAME, "password").clear(); d.find_element(By.NAME, "password").send_keys(password)
    p._click(d.find_element(By.NAME, "login"))
    return p

def logged_in(d, user="admin"):
    """Go to the child's dashboard as `user`. In planned mode, reuse the session and
    reach the dashboard through the menu instead of logging in again."""
    p = Page(d)
    if PLAN_MODE and d._user == user:
        if "/dashboard/" not in d.current_url:
            p.nav("Dashboard")
        return p
    open_login(d)
    login(d, user)
    p.wait.until(lambda drv: "/dashboard/" in drv.current_url)
    d._user = user; COUNTS["logins"] += 1
    return p

def open_login(d):
    if PLAN_MODE and d._user:
        logout(d)
    if not d.current_url.rstrip("/").endswith("/login"):
        d.get(BASE_URL + "/login/")
    return Page(d)

def logout(d):
    p = Page(d); p.menu("User", "Logout"); d._user = None
    p.wait.until(lambda drv: "/login" in drv.current_url or "/logout" in drv.current_url)
    return p
