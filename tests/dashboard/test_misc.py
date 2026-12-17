import json
import re
from unittest import mock

from allauth.socialaccount.models import SocialAccount
from django_dynamic_fixture import get
from djstripe.enums import APIKeyType
from djstripe.models import APIKey
from playwright.sync_api import expect

STRIPE_STUB = """
window.Stripe = function () {
  return {
    redirectToCheckout: function (options) {
      window.stripeCheckoutSession = options.sessionId;
    },
  };
};
"""


def test_gold_checkout(dashboard):
    APIKey.objects.create(
        type=APIKeyType.publishable, secret="pk_test_123", livemode=False
    )
    dashboard.route(
        "https://js.stripe.com/**",
        lambda route: route.fulfill(body=STRIPE_STUB, content_type="text/javascript"),
    )
    dashboard.route(
        "**/checkout/create/",
        lambda route: route.fulfill(json={"session_id": "cs_test_123"}),
    )
    dashboard.open("gold_detail")
    form = dashboard.locator(".ui.form", has=dashboard.locator("[name=level]"))
    expect(form).not_to_have_class(re.compile("loading"))
    field = form.locator(".field", has=dashboard.locator("[name=level]"))
    field.locator(".ui.dropdown").click()
    field.locator(".menu .item", has_text="$10/mo").click()
    with dashboard.expect_request("**/checkout/create/**") as request:
        form.get_by_role("button", name="Sign up").click()
    assert json.loads(request.value.post_data) == {"priceId": "v1-org-10"}
    assert request.value.headers["x-csrftoken"]
    dashboard.wait_for_function("() => window.stripeCheckoutSession === 'cs_test_123'")


@mock.patch(
    "readthedocs.core.templatetags.readthedocs.socialaccounts.utils_is_access_revoked",
    return_value=False,
)
def test_migrate_github_app_reloads_after_link_closes(
    is_access_revoked, dashboard, user
):
    get(SocialAccount, user=user, provider="github", uid="1234")
    get(SocialAccount, user=user, provider="githubapp", uid="1234")
    dashboard.route("https://github.com/**", lambda route: route.fulfill(body="GitHub"))
    dashboard.goto(dashboard.url_for("/accounts/migrate-to-github-app/?step=revoke"))
    revoke = dashboard.locator("a.button", has_text="Revoke")
    expect(revoke).to_be_visible()
    with dashboard.context.expect_page() as popup:
        revoke.click()
    assert dashboard.url.endswith("?step=revoke")
    with dashboard.expect_navigation():
        popup.value.close()


def test_import_config_tabs(dashboard):
    dashboard.goto(dashboard.url_for("/dashboard/import/manual/"))
    dashboard.locator("[name=basics-name]").fill("New project")
    dashboard.locator("[name=basics-repo]").fill("https://github.com/pypa/new")
    dashboard.get_by_role("button", name="Next").click()

    upload_tab = dashboard.locator(".tabular.menu .item", has_text="Build externally")
    expect(upload_tab).to_be_visible()
    yaml = dashboard.get_by_text("Example configuration for:")
    expect(yaml).to_be_visible()
    upload_tab.click()
    expect(upload_tab).to_have_class(re.compile("active"))
    expect(yaml).to_be_hidden()
    dashboard.locator(".tabular.menu .item", has_text="Build on Read the Docs").click()
    expect(yaml).to_be_visible()

    samples = dashboard.locator("#project-create-config-samples")
    expect(samples.locator(".tab[data-tab=sphinx]")).to_be_visible()
    dashboard.locator(".ui.inline.dropdown", has_text="Sphinx").click()
    dashboard.locator(".ui.inline.dropdown .menu .item", has_text="MkDocs").click()
    expect(samples.locator(".tab[data-tab=mkdocs]")).to_be_visible()
    expect(samples.locator(".tab[data-tab=sphinx]")).to_be_hidden()
    expect(dashboard.locator(".ui.inline.dropdown > .text")).to_have_text("MkDocs")

    dashboard.get_by_role("button", name="I need help").click()
    expect(dashboard.locator(".ui.modal.visible")).to_have_count(1)


def test_mobile_menu(dashboard, project):
    dashboard.set_viewport_size({"width": 390, "height": 800})
    dashboard.open("projects_dashboard")
    menu = dashboard.locator(".ui.dropdown:has(.fa-bars)")
    menu.click()
    expect(menu.locator(".menu .item", has_text="Log out")).to_be_visible()
