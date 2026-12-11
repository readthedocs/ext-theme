import re

from allauth.account.models import EmailAddress
from django_dynamic_fixture import get
from playwright.sync_api import expect

LAST_USED = ".ui.popup.visible:has-text('Last used')"


def set_last_login_method(page, method):
    page.context.add_cookies(
        [{"name": "last-login-method", "value": method, "url": page.url_for("/")}]
    )


def last_login_method(page):
    cookies = {c["name"]: c["value"] for c in page.context.cookies()}
    return cookies.get("last-login-method")


def test_login_tabs(anonymous):
    anonymous.open("account_login")
    vcs_tab = anonymous.locator(".menu .item[data-tab=vcs]")
    email_tab = anonymous.locator(".menu .item[data-tab=email]")
    expect(vcs_tab).to_have_class(re.compile("active"))
    expect(anonymous.locator("form", has_text="Forgot your password?")).to_be_hidden()
    expect(anonymous.get_by_role("button", name="Log in using GitLab")).to_be_visible()
    expect(anonymous.locator(LAST_USED)).to_have_count(0)

    email_tab.click()
    expect(email_tab).to_have_class(re.compile("active"))
    expect(anonymous.locator("form", has_text="Forgot your password?")).to_be_visible()
    expect(anonymous.get_by_role("button", name="Log in using GitLab")).to_be_hidden()


def test_login_last_used_email(anonymous):
    set_last_login_method(anonymous, "email")
    anonymous.open("account_login")
    email_tab = anonymous.locator(".menu .item[data-tab=email]")
    expect(email_tab).to_have_class(re.compile("active"))
    expect(anonymous.locator("form", has_text="Forgot your password?")).to_be_visible()
    expect(anonymous.locator(LAST_USED)).to_have_count(1)
    popup_box = anonymous.locator(LAST_USED).bounding_box()
    tab_box = email_tab.bounding_box()
    assert popup_box["y"] + popup_box["height"] <= tab_box["y"] + 5


def test_login_last_used_provider(anonymous):
    set_last_login_method(anonymous, "gitlab")
    anonymous.open("account_login")
    button = anonymous.get_by_role("button", name="Log in using GitLab")
    expect(button).to_be_visible()
    expect(anonymous.locator(LAST_USED)).to_have_count(1)
    popup_box = anonymous.locator(LAST_USED).bounding_box()
    button_box = button.bounding_box()
    assert popup_box["x"] >= button_box["x"] + button_box["width"] - 5


def test_login_last_used_github_modal(anonymous):
    set_last_login_method(anonymous, "github")
    anonymous.open("account_login")
    expect(anonymous.locator(LAST_USED)).to_have_count(1)
    anonymous.get_by_role("button", name="More options").click()
    modal = anonymous.locator(".ui.modal", has_text="Our GitHub OAuth app")
    expect(modal).to_be_visible()
    expect(anonymous.locator(LAST_USED).first).to_be_visible()


def test_login_github_modal(anonymous):
    anonymous.open("account_login")
    modal = anonymous.locator(".ui.modal", has_text="Our GitHub OAuth app")
    expect(modal).to_be_hidden()
    anonymous.get_by_role("button", name="More options").click()
    expect(modal).to_be_visible()
    expect(
        modal.get_by_role("button", name="Log in using GitHub OAuth")
    ).to_be_visible()
    expect(anonymous.locator(LAST_USED)).to_have_count(0)


def test_login_saves_email_method(anonymous):
    anonymous.open("account_login")
    anonymous.locator(".menu .item[data-tab=email]").click()
    anonymous.locator("[name=login]").fill("eric")
    anonymous.locator("[name=password]").fill("wrong")
    anonymous.get_by_role("button", name="Log in", exact=True).click()
    anonymous.wait_for_load_state()
    assert last_login_method(anonymous) == "email"


def test_login_saves_provider_method(anonymous):
    anonymous.route("**/accounts/gitlab/login/**", lambda route: route.abort())
    anonymous.ignore_console_error("ERR_FAILED")
    anonymous.open("account_login")
    anonymous.get_by_role("button", name="Log in using GitLab").click()
    anonymous.wait_for_timeout(500)
    assert last_login_method(anonymous) == "gitlab"


def test_signup_tabs(anonymous):
    anonymous.open("account_signup")
    email_tab = anonymous.locator(".menu .item[data-tab=email]")
    email_tab.click()
    expect(anonymous.get_by_text("Have an account?")).to_be_visible()


def test_connections_github_modal(dashboard):
    dashboard.open("socialaccount_connections")
    modal = dashboard.locator(".ui.modal:has(> .header:has-text('Connect to GitHub'))")
    expect(modal).to_be_hidden()
    dashboard.get_by_text("Add new connection").click()
    connections = dashboard.locator(".ui.modal", has_text="Add a connection")
    expect(connections).to_be_visible()
    connections.get_by_role("button", name="More options").click()
    expect(modal).to_be_visible()
    expect(dashboard.locator(LAST_USED)).to_have_count(0)


def test_email_list_post_action(dashboard, user):
    get(
        EmailAddress, user=user, email="other@example.com", verified=True, primary=False
    )
    dashboard.open("account_email")
    with dashboard.expect_request(lambda request: request.method == "POST") as request:
        dashboard.locator("tr", has_text="other@example.com").locator(
            ".button:has(.fa-star)"
        ).click()
    assert "other%40example.com" in request.value.post_data


def test_error_page_go_back(dashboard, project):
    dashboard.open("projects_detail", project.slug)
    dashboard.goto(dashboard.url_for("/projects/does-not-exist/"))
    dashboard.ignore_console_error("404")
    dashboard.get_by_text("Go back").click()
    dashboard.wait_for_url(re.compile(f"/projects/{project.slug}/$"))


def test_login_unknown_last_used_method(anonymous):
    set_last_login_method(anonymous, "no-such-provider")
    anonymous.open("account_login")
    expect(anonymous.get_by_role("button", name="Log in using GitHub")).to_be_visible()
    expect(anonymous.locator(LAST_USED)).to_have_count(0)
