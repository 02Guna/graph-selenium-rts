# Wagtail Bakery Demo Selenium test suite (22 tests)
import time, pytest
from selenium.webdriver.common.by import By
from pages import Page, public_home, admin_logged_in, admin_open, admin_logout, logout_if_needed
from conftest import BASE_URL

# ---------- public site: home and menus ----------
@pytest.mark.readonly
def test_home_page(driver):
    p = public_home(driver)
    assert p.heading_is("Welcome to the Wagtail Bakery!")

@pytest.mark.readonly
def test_menu_breads(driver):
    p = public_home(driver); p.nav("Breads")
    assert p.heading_is("Breads") and p.has_text("/breads/anpan/")

@pytest.mark.readonly
def test_bread_detail(driver):
    p = public_home(driver); p.nav("Breads"); p.click_href("/breads/anpan/")
    assert p.heading_is("Anpan") and p.has_text(">Origin<")

@pytest.mark.readonly
def test_menu_locations(driver):
    p = public_home(driver); p.nav("Locations")
    assert p.heading_is("Locations") and p.has_text("/locations/reykjavik/")

@pytest.mark.readonly
def test_location_detail(driver):
    p = public_home(driver); p.nav("Locations"); p.click_href("/locations/reykjavik/")
    assert p.heading_is("Reykjavik") and p.has_text("Opening hours")

@pytest.mark.readonly
def test_menu_blog(driver):
    p = public_home(driver); p.nav("Blog")
    assert p.heading_is("Blog") and p.has_text("/blog/icelandic-baking/")

@pytest.mark.readonly
def test_blog_post(driver):
    p = public_home(driver); p.nav("Blog"); p.click_href("/blog/icelandic-baking/")
    assert p.heading_is("The Great Icelandic Baking Show")

@pytest.mark.readonly
def test_blog_tag_filter(driver):
    p = public_home(driver); p.nav("Blog"); p.click_href("/blog/tags/yeast/")
    assert p.heading_is("Blog") and p.has_text("blog-tags__tag")
    assert len(driver.find_elements(By.CSS_SELECTOR, "main a[href^='/blog/'][href$='/']:not([href^='/blog/tags/']):not([href='/blog/'])")) > 0

@pytest.mark.readonly
def test_menu_recipes(driver):
    p = public_home(driver); p.nav("Recipes")
    assert p.heading_is("Recipes") and p.has_text("/recipes/hot-cross-bun/")

@pytest.mark.readonly
def test_recipe_detail(driver):
    p = public_home(driver); p.nav("Recipes"); p.click_href("/recipes/hot-cross-bun/")
    assert "Hot Cross Bun" in p.heading()

@pytest.mark.readonly
def test_gallery_page(driver):
    p = public_home(driver); p.nav("Gallery")
    assert p.heading_is("Gallery")

@pytest.mark.readonly
def test_about_page(driver):
    p = public_home(driver); p.nav("About")
    assert p.heading_is("About")

# ---------- search ----------
@pytest.mark.readonly
def test_search_finds_bread(driver):
    p = public_home(driver); p.search("anpan")
    assert p.heading_is("Search results") and p.has_text("/breads/anpan/")

@pytest.mark.readonly
def test_search_no_results(driver):
    p = public_home(driver); p.search("zzqqxx")
    assert p.heading_is("Search results") and p.has_text("No results found")

# ---------- contact form ----------
@pytest.mark.readonly
def test_contact_form_page(driver):
    p = public_home(driver); p.nav("Contact Us")
    assert p.heading_is("Contact Us") and p.has_text("id_your_email")

@pytest.mark.statechanging
def test_contact_form_submit(driver):
    p = public_home(driver); p.nav("Contact Us")
    p.type("id_subject", "Order question"); p.type("id_your_name", "Guna")
    p.type("id_your_email", "guna@example.com"); p.type("id_body", "Do you bake anpan on Sundays?")
    p._click(p.wait.until(lambda d: d.find_element(By.CSS_SELECTOR, "main form input[type=submit]")))
    assert p.has_text("form-page-thanks")

# ---------- Wagtail admin ----------
@pytest.mark.readonly
def test_admin_wrong_password(driver):
    logout_if_needed(driver)
    driver.get(BASE_URL + "/admin/login/"); p = Page(driver)
    p.type("id_username", "admin"); p.type("id_password", "wrong")
    p._click(p.wait.until(lambda d: d.find_element(By.CSS_SELECTOR, "form button[type=submit]")))
    assert p.has_text("Your username and password didn")

@pytest.mark.readonly
def test_admin_dashboard(driver):
    admin_logged_in(driver); p = admin_open(driver, "/admin/")
    assert p.heading_is("The Wagtail Bakery")

@pytest.mark.readonly
def test_admin_page_explorer(driver):
    admin_logged_in(driver); p = admin_open(driver, "/admin/pages/")
    assert p.has_text("Exploring")

@pytest.mark.readonly
def test_admin_form_submissions(driver):
    admin_logged_in(driver); p = admin_open(driver, "/admin/forms/")
    assert p.heading_is("Forms") and p.has_text("Contact Us")

@pytest.mark.statechanging
def test_admin_edit_bread_type(driver):
    admin_logged_in(driver); p = admin_open(driver, "/admin/snippets/breads/breadtype/")
    p.click_link("Buckwheat bread")
    p.type("id_title", "Buckwheat bread")
    p.click_button_text("Save")
    assert p.has_text("Buckwheat bread") and p.has_text("updated")

@pytest.mark.sessionending
def test_admin_logout(driver):
    admin_logged_in(driver); p = admin_logout(driver)
    assert p.has_text("Sign in to Wagtail")
