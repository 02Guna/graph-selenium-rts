# Microblog Selenium test suite (20 tests). t1-t5 are the examples in Table 3.3.
import time, pytest
from selenium.webdriver.common.by import By
from pages import Page, LoginPage, logged_in, logout_if_needed
from conftest import BASE_URL

# ---------- t1-t5: the five example tests ----------
@pytest.mark.sessionending
def test_logout(driver):                      # t1
    p = logged_in(driver); p.nav("Logout")
    assert p.heading() == "Sign In"

@pytest.mark.statechanging
def test_edit_profile(driver):                # t2
    p = logged_in(driver); p.nav("Profile"); p.click_link("Edit your profile")
    p.type("about_me", "I test web apps with Selenium."); p.submit()
    assert "Your changes have been saved." in p.flash()

@pytest.mark.statechanging
def test_send_message(driver):                # t3
    p = logged_in(driver); p.nav("Explore"); p.click_link("john")
    p.click_link("Send private message")
    p.type("message", "Hi John, this is a test message."); p.submit()
    assert "Your message has been sent." in p.flash()

@pytest.mark.statechanging
def test_register(driver):                    # t4
    p = LoginPage(driver).open(); p.click_link("Click to Register!")
    name = "user%d" % int(time.time() * 1000)
    p.type("username", name); p.type("email", name + "@example.com")
    p.type("password", "pass123"); p.type("password2", "pass123"); p.submit()
    assert "Congratulations, you are now a registered user!" in p.flash()

@pytest.mark.readonly
def test_view_messages(driver):               # t5
    p = logged_in(driver); p.nav("Messages")
    assert p.heading() == "Messages"

# ---------- authentication ----------
@pytest.mark.readonly
def test_login_success_shows_greeting(driver):
    p = logged_in(driver)
    assert p.heading() == "Hi, susan!"

@pytest.mark.readonly
def test_login_wrong_password(driver):
    p = LoginPage(driver).open()
    p.type("username", "susan"); p.type("password", "wrong"); p.submit()
    assert "Invalid username or password" in p.flash()

@pytest.mark.readonly
def test_login_required_redirects(driver):
    logout_if_needed(driver)
    driver.get(BASE_URL + "/index"); p = Page(driver)
    assert p.heading() == "Sign In" and "Please log in to access this page." in p.flash()

@pytest.mark.readonly
def test_register_password_mismatch(driver):
    p = LoginPage(driver).open(); p.click_link("Click to Register!")
    p.type("username", "newuser"); p.type("email", "newuser@example.com")
    p.type("password", "pass123"); p.type("password2", "other"); p.submit()
    assert p.heading() == "Register" and "Field must be equal to password." in driver.page_source

@pytest.mark.readonly
def test_register_duplicate_username(driver):
    p = LoginPage(driver).open(); p.click_link("Click to Register!")
    p.type("username", "john"); p.type("email", "another@example.com")
    p.type("password", "pass123"); p.type("password2", "pass123"); p.submit()
    assert "Please use a different username." in driver.page_source

@pytest.mark.readonly
def test_reset_password_page(driver):
    p = LoginPage(driver).open(); p.click_link("Click to Reset It")
    assert p.heading() == "Reset Password"

# ---------- posts ----------
@pytest.mark.readonly
def test_home_shows_followed_posts(driver):
    p = logged_in(driver)
    assert "Hello from John" in driver.page_source

@pytest.mark.readonly
def test_explore_shows_all_posts(driver):
    p = logged_in(driver, "john"); p.nav("Explore")
    assert "Hello from Susan" in driver.page_source and "Hello from John" in driver.page_source

@pytest.mark.statechanging
def test_create_post(driver):
    p = logged_in(driver)
    p.type("post", "My first Selenium post"); p.submit()
    assert "Your post is now live!" in p.flash()

# ---------- profiles and following ----------
@pytest.mark.readonly
def test_view_own_profile(driver):
    p = logged_in(driver); p.nav("Profile")
    assert p.heading() == "User: susan" and "Edit your profile" in driver.page_source

@pytest.mark.readonly
def test_view_other_profile(driver):
    p = logged_in(driver); p.nav("Explore"); p.click_link("john")
    assert p.heading() == "User: john" and "followers" in driver.page_source

@pytest.mark.readonly
def test_edit_profile_form_prefilled(driver):
    p = logged_in(driver); p.nav("Profile"); p.click_link("Edit your profile")
    assert p.heading() == "Edit Profile"
    assert driver.find_element(By.ID, "username").get_attribute("value") == "susan"

@pytest.mark.statechanging
def test_unfollow_user(driver):
    p = logged_in(driver); p.nav("Explore"); p.click_link("john")
    p.wait.until(lambda d: d.find_element(By.CSS_SELECTOR, "input[value='Unfollow']")).click()
    assert "You are not following john." in p.flash()
    # follow again so that other tests see the same data
    p.wait.until(lambda d: d.find_element(By.CSS_SELECTOR, "input[value='Follow']")).click()

@pytest.mark.statechanging
def test_follow_user(driver):
    p = logged_in(driver, "john"); p.nav("Explore"); p.click_link("susan")
    p.wait.until(lambda d: d.find_element(By.CSS_SELECTOR, "input[value='Follow']")).click()
    assert "You are following susan!" in p.flash()

# ---------- messages ----------
@pytest.mark.readonly
def test_received_message_listed(driver):
    p = logged_in(driver); p.nav("Messages")
    assert "Welcome to Microblog, Susan!" in driver.page_source
