# Settings for each subject application
PROFILES = {
    "microblog": dict(kind="flask", port=5001, ready="/auth/login", db="app.db",
                      env={"FLASK_APP": "microblog.py"}, source=["app/"],
                      nav_selector="nav a.nav-link", root_selector="body > .container"),
    "bakerydemo": dict(kind="django", port=5002, ready="/", db="bakerydemodb",
                       env={"DJANGO_SETTINGS_MODULE": "bakerydemo.settings.dev"}, source=["bakerydemo/"],
                       wagtail=True, nav_selector=".navigation__desktop a", root_selector="main"),
    "babybuddy": dict(kind="django", port=5003, ready="/login/", db="data/db.sqlite3",
                      env={"DJANGO_SETTINGS_MODULE": "babybuddy.settings.development"},
                      source=["api/", "babybuddy/", "core/", "dashboard/", "reports/"],
                      nav_selector="#navbar-app a.nav-link, #navbar-app a.dropdown-item", root_selector="div[id^='view-'], body"),
}
