import pytest
from allauth.account.models import EmailAddress
from django_dynamic_fixture import get
from playwright.sync_api import expect

from readthedocs.organizations.models import TeamMember
from readthedocs.projects.models import AutomationRule
from readthedocs.projects.models import Domain
from readthedocs.projects.models import EmailHook
from readthedocs.projects.models import EnvironmentVariable
from readthedocs.projects.models import WebHook
from readthedocs.redirects.models import Redirect


def remove_first(page):
    page.locator(".ui.icon.button:not(.disabled):has(.fa-trash)").first.click()
    modal = page.locator(".ui.modal.visible")
    expect(modal).to_be_visible()
    modal.locator("input[type=submit]").click()
    page.wait_for_load_state("networkidle")


PROJECT_LISTS = [
    ("/dashboard/pip/redirects/", lambda project: project.redirects),
    ("/dashboard/pip/domains/", lambda project: project.domains),
    (
        "/dashboard/pip/environmentvariables/",
        lambda project: project.environmentvariable_set,
    ),
    (
        "/dashboard/pip/webhooks/",
        lambda project: WebHook.objects.filter(project=project),
    ),
    (
        "/dashboard/pip/notifications/",
        lambda project: EmailHook.objects.filter(project=project),
    ),
    ("/dashboard/pip/rules/", lambda project: project.automation_rules),
    ("/dashboard/pip/subprojects/", lambda project: project.subprojects),
    ("/dashboard/pip/translations/", lambda project: project.translations),
    ("/dashboard/pip/users/", lambda project: project.users),
    ("/dashboard/pip/integrations/", lambda project: project.integrations),
]


@pytest.mark.parametrize("path,objects", PROJECT_LISTS)
def test_project_list_remove(dashboard, full_project, path, objects):
    count = objects(full_project).count()
    dashboard.goto(dashboard.url_for(path))
    remove_first(dashboard)
    assert objects(full_project).count() == count - 1


def test_account_email_remove(dashboard, user):
    get(EmailAddress, user=user, email=user.email, verified=True, primary=True)
    get(EmailAddress, user=user, email="other@example.com", primary=False)
    dashboard.open("account_email")
    dashboard.locator("tr", has_text="other@example.com").locator(
        ".ui.icon.button:has(.fa-trash)"
    ).click()
    dashboard.locator(".ui.modal.visible input[type=submit]").click()
    dashboard.wait_for_load_state("networkidle")
    assert not EmailAddress.objects.filter(email="other@example.com").exists()


def test_team_member_remove(dashboard, full_organization):
    team = full_organization.teams.get()
    dashboard.goto(dashboard.url_for(f"/organizations/pypa/teams/{team.slug}/"))
    remove_first(dashboard)
    assert not TeamMember.objects.filter(team=team).exists()


def test_remove_cancel(dashboard, full_project):
    dashboard.goto(dashboard.url_for("/dashboard/pip/domains/"))
    dashboard.locator(".ui.icon.button:has(.fa-trash)").first.click()
    modal = dashboard.locator(".ui.modal.visible")
    modal.get_by_text("Cancel").click()
    expect(modal).to_be_hidden()
    assert Domain.objects.filter(project=full_project).exists()


@pytest.mark.parametrize(
    "path,model,ordering",
    [
        ("/dashboard/pip/redirects/", Redirect, "position"),
        ("/dashboard/pip/rules/", AutomationRule, "priority"),
    ],
)
def test_list_move_down(dashboard, full_project, path, model, ordering):
    def order():
        objects = model.objects.filter(project=full_project).order_by(ordering)
        return list(objects.values_list("pk", flat=True))

    before = order()
    dashboard.goto(dashboard.url_for(path))
    dashboard.get_by_role("button", name="Move down").first.click()
    dashboard.wait_for_load_state("networkidle")
    assert order() == list(reversed(before))


FILTERED_LISTS = [
    "/dashboard/",
    "/projects/pip/",
    "/projects/pip/builds/",
    "/dashboard/pip/redirects/",
    "/dashboard/pip/search-analytics/",
    "/organizations/",
    "/organizations/pypa/",
    "/organizations/pypa/teams/",
]


@pytest.mark.parametrize("path", FILTERED_LISTS)
def test_list_filter_submits(dashboard, full_organization, path):
    dashboard.goto(dashboard.url_for(path))
    dropdown = dashboard.locator(".ui.filter.dropdown").first
    dropdown.click()
    item = dropdown.locator(".menu .item:not(.active):not(.selected)").first
    value = item.get_attribute("data-value")
    item.click()
    dashboard.wait_for_url(f"**={value}**")
