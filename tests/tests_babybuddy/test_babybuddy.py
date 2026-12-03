# Baby Buddy Selenium test suite (24 tests)
import pytest
from pages import Page, logged_in, open_login, login, logout
from conftest import BASE_URL

# ---------- login ----------
@pytest.mark.readonly
def test_login_page(driver):
    p = open_login(driver)
    assert p.title_is("Login") and p.has_text('name="username"')

@pytest.mark.readonly
def test_login_wrong_password(driver):
    open_login(driver); p = login(driver, "admin", "wrong")
    assert p.has_text("Please enter a correct username and password")

@pytest.mark.readonly
def test_login_required_redirect(driver):
    open_login(driver); driver.get(BASE_URL + "/feedings/"); p = Page(driver)
    assert p.title_is("Login")

# ---------- dashboard, timeline, child ----------
@pytest.mark.readonly
def test_dashboard(driver):
    p = logged_in(driver)
    assert p.title_is("Dashboard - Baby Test")
    from selenium.webdriver.common.by import By
    card = p.wait.until(lambda d: d.find_element(By.XPATH,
        "//div[contains(@class,'card-dashboard')][.//div[contains(@class,'card-header')]//a[normalize-space()='Last Feeding']]"))
    assert "ago" in card.text                    # the last feeding is shown, e.g. "2 hours, 40 minutes ago"

@pytest.mark.readonly
def test_timeline(driver):
    p = logged_in(driver); p.nav("Timeline")
    assert p.title_is("Baby Test") and p.has_text("timeline")

@pytest.mark.readonly
def test_children_list(driver):
    p = logged_in(driver); p.menu("Children", "Children")
    assert p.title_is("Children") and p.has_text("/children/baby-test/")

@pytest.mark.readonly
def test_child_detail(driver):
    p = logged_in(driver); p.menu("Children", "Children"); p.click_href("/children/baby-test/")
    assert p.title_is("Baby Test")

@pytest.mark.statechanging
def test_edit_child(driver):
    p = logged_in(driver); p.menu("Children", "Children"); p.click_href("/children/baby-test/edit/")
    p.set_value("id_due_date", "2026-06-05")
    p.submit()
    assert p.has_text("updated")

# ---------- activities ----------
@pytest.mark.readonly
def test_feedings_list(driver):
    p = logged_in(driver); p.menu("Activities", "Feedings")
    assert p.title_is("Feedings") and p.has_text("Breast milk")

@pytest.mark.statechanging
def test_add_feeding(driver):
    p = logged_in(driver); p.menu("Activities", "Feeding")
    p.set_minutes_ago("id_start", 1500); p.set_minutes_ago("id_end", 1480)
    p.check("id_type_1"); p.check("id_method_1"); p.type("id_amount", "60")
    p.submit()
    assert p.has_text("Feeding entry for Baby Test added!")

@pytest.mark.readonly
def test_add_feeding_invalid_times(driver):
    p = logged_in(driver); p.menu("Activities", "Feeding")
    p.set_minutes_ago("id_start", 1480); p.set_minutes_ago("id_end", 1500)
    p.check("id_type_1"); p.check("id_method_1")
    p.submit()
    assert p.title_is("Add a Feeding") and "added!" not in driver.page_source

@pytest.mark.readonly
def test_sleep_list(driver):
    p = logged_in(driver); p.menu("Activities", "Sleep")
    assert p.title_is("Sleep")

@pytest.mark.statechanging
def test_add_sleep(driver):
    p = logged_in(driver); p.menu("Activities", "Sleep entry")
    p.set_minutes_ago("id_start", 1800); p.set_minutes_ago("id_end", 1740)
    p.submit()
    assert p.has_text("Sleep entry for Baby Test added!")

@pytest.mark.readonly
def test_changes_list(driver):
    p = logged_in(driver); p.menu("Activities", "Changes")
    assert p.title_is("Diaper Changes")

@pytest.mark.statechanging
def test_add_diaper_change(driver):
    p = logged_in(driver); p.menu("Activities", "Change")
    p.set_minutes_ago("id_time", 1450); p.check("id_wet")
    p.submit()
    assert p.has_text("Diaper Change entry for Baby Test added!")

@pytest.mark.statechanging
def test_add_tummy_time(driver):
    p = logged_in(driver); p.menu("Activities", "Tummy Time entry")
    p.set_minutes_ago("id_start", 1560); p.set_minutes_ago("id_end", 1555)
    p.submit()
    assert p.has_text("Tummy Time entry for Baby Test added!")

# ---------- notes and measurements ----------
@pytest.mark.readonly
def test_notes_list(driver):
    p = logged_in(driver); p.menu("Children", "Notes")
    assert p.title_is("Notes") and p.has_text("First note for testing")

@pytest.mark.statechanging
def test_add_note(driver):
    p = logged_in(driver); p.menu("Children", "Note")
    p.type("id_note", "Slept well after feeding")
    p.submit()
    assert p.has_text("Note entry for Baby Test added!")

@pytest.mark.statechanging
def test_add_weight(driver):
    p = logged_in(driver); p.menu("Measurements", "Weight entry")
    p.type("id_weight", "6.2"); p.set_value("id_date", "2026-11-20")
    p.submit()
    assert p.has_text("Weight entry for Baby Test added!")

@pytest.mark.readonly
def test_weight_list(driver):
    p = logged_in(driver); p.menu("Measurements", "Weight")
    assert p.title_is("Weight")

# ---------- timers ----------
@pytest.mark.statechanging
def test_start_timer(driver):
    p = logged_in(driver); p.menu("Timers", "Start Timer")
    p.type("id_name", "Nap timer")
    p.submit()
    assert p.has_text("Nap timer")

@pytest.mark.readonly
def test_timers_list(driver):
    p = logged_in(driver); p.menu("Timers", "View Timers")
    assert p.title_is("Timers")

# ---------- user ----------
@pytest.mark.readonly
def test_user_settings(driver):
    p = logged_in(driver); p.menu("User", "Settings")
    assert p.title_is("User Settings")

@pytest.mark.readonly
def test_reports_page(driver):
    p = logged_in(driver); p.menu("Children", "Children"); p.click_href("/children/baby-test/")
    p.click_href("/children/baby-test/reports")
    assert p.title_is("Reports")

@pytest.mark.sessionending
def test_logout(driver):
    logged_in(driver); p = logout(driver)
    assert p.has_text("Logged out") or p.title_is("Login") or p.has_text("Login")
