# Page objects for Microblog (Page Object pattern)
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from conftest import BASE_URL, PLAN_MODE, COUNTS

class Page:
    def __init__(self, d):
        self.d = d
        self.wait = WebDriverWait(d, 10)
    def click_link(self, text):
        self.wait.until(EC.element_to_be_clickable((By.LINK_TEXT, text))).click()
    def type(self, field_id, text):
        el = self.wait.until(EC.visibility_of_element_located((By.ID, field_id)))
        el.clear(); el.send_keys(text)
    def submit(self):
        self.wait.until(EC.element_to_be_clickable((By.ID, "submit"))).click()
    def heading(self):
        return self.wait.until(EC.visibility_of_element_located((By.TAG_NAME, "h1"))).text
    def flash(self):
        return self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".alert"))).text
    def nav(self, text):          # navbar link: Home, Explore, Messages, Profile, Logout
        self.wait.until(EC.element_to_be_clickable((By.PARTIAL_LINK_TEXT, text))).click()
        if text == "Logout":
            self.d._user = None
            self.wait.until(EC.url_contains("/auth/login"))

def logout_if_needed(d):
    """Planned mode only: the shared session may still be logged in."""
    if PLAN_MODE and d._user:
        Page(d).nav("Logout")

def logged_in(d, user="susan"):
    """Go to the Home page as `user`. In planned mode, reuse the session and
    reach Home through the menu (shortest path) instead of logging in again."""
    p = Page(d)
    if PLAN_MODE and d._user == user:
        if "/index" not in d.current_url:
            p.nav("Home")
            p.wait.until(EC.url_contains("/index"))
        return p
    LoginPage(d).open().login(user)
    return p

class LoginPage(Page):
    def open(self):
        if PLAN_MODE and self.d._user:
            self.nav("Logout")                                 # lands on the login page
        elif PLAN_MODE and self.d.current_url.rstrip("/").endswith("/auth/login"):
            pass                                               # already there
        else:
            self.d.get(BASE_URL + "/auth/login")
        return self
    def login(self, user="susan", password="cat123"):
        self.type("username", user); self.type("password", password); self.submit()
        self.wait.until(EC.url_contains("/index"))
        self.d._user = user; COUNTS["logins"] += 1
