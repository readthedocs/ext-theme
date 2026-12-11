"""
Load every dashboard page that has interactive pieces and check they start.

The ``dashboard`` fixture fails a test on any JavaScript error, so a broken
component on any of these pages fails here even without a focused test.
"""

import pytest
from allauth.account.models import EmailAddress
from django_dynamic_fixture import get
from playwright.sync_api import expect

# Every Fomantic UI module the dashboard starts on page load
UNINITIALIZED_MODULES = """
() => {
  const selectors = [".ui.dropdown:not(.disabled)", ".ui.search:not(.input)", ".ui.progress"];
  return [...document.querySelectorAll(selectors.join(","))]
    .filter((elem) => !Object.keys(jQuery(elem).data()).some((key) => /module/i.test(key)))
    .map((elem) => elem.outerHTML.slice(0, 200));
}
"""


PROJECT_PAGES = [
    "/dashboard/",
    "/projects/pip/",
    "/projects/pip/builds/",
    "/dashboard/pip/version/create/",
    "/dashboard/pip/edit/",
    "/dashboard/pip/advanced/",
    "/dashboard/pip/addons/edit/",
    "/dashboard/pip/users/",
    "/dashboard/pip/notifications/",
    "/dashboard/pip/translations/",
    "/dashboard/pip/subprojects/",
    "/dashboard/pip/redirects/",
    "/dashboard/pip/redirects/create/",
    "/dashboard/pip/domains/",
    "/dashboard/pip/domains/create/",
    "/dashboard/pip/environmentvariables/",
    "/dashboard/pip/integrations/",
    "/dashboard/pip/webhooks/",
    "/dashboard/pip/webhooks/create/",
    "/dashboard/pip/rules/",
    "/dashboard/pip/rules/create/",
    "/dashboard/pip/pull-requests/",
    "/dashboard/pip/search-settings/",
    "/dashboard/pip/search-analytics/",
    "/dashboard/pip/traffic-analytics/",
    "/dashboard/pip/advertising/",
    "/dashboard/import/",
    "/dashboard/import/manual/",
]

ACCOUNT_PAGES = [
    "/accounts/edit/",
    "/accounts/email/",
    "/accounts/social/connections/",
    "/accounts/security-log/",
    "/accounts/tokens/",
    "/accounts/delete/",
    "/accounts/advertising/",
    "/accounts/preferences/",
    "/accounts/2fa/",
]

ORGANIZATION_PAGES = [
    "/organizations/",
    "/organizations/create/",
    "/organizations/pypa/",
    "/organizations/pypa/edit/",
    "/organizations/pypa/owners/",
    "/organizations/pypa/teams/",
    "/organizations/pypa/teams/maintainers/",
    "/organizations/pypa/teams/maintainers/edit/",
    "/organizations/pypa/security-log/",
]


def check_page(page, path):
    response = page.goto(page.url_for(path))
    assert response.status == 200, path
    page.wait_for_load_state("networkidle")
    assert page.evaluate(UNINITIALIZED_MODULES) == []


@pytest.mark.parametrize("path", PROJECT_PAGES)
def test_project_page(dashboard, full_project, path):
    check_page(dashboard, path)


@pytest.mark.parametrize("path", ACCOUNT_PAGES)
def test_account_page(dashboard, user, path):
    get(EmailAddress, user=user, email=user.email, verified=True, primary=True)
    get(EmailAddress, user=user, email="other@example.com", primary=False)
    check_page(dashboard, path)


@pytest.mark.parametrize("path", ORGANIZATION_PAGES)
def test_organization_page(dashboard, full_organization, path):
    check_page(dashboard, path)


@pytest.mark.parametrize("path", ["/accounts/login/", "/accounts/signup/"])
def test_anonymous_page(anonymous, path):
    check_page(anonymous, path)
    expect(anonymous.locator("body")).to_be_visible()
