import re

import pytest
from allauth.socialaccount.models import SocialAccount
from django_dynamic_fixture import get
from playwright.sync_api import expect

from readthedocs.oauth.models import RemoteRepository
from readthedocs.oauth.models import RemoteRepositoryRelation
from readthedocs.projects.models import Project


def add_repository(user, account, full_name, private=False, admin=True):
    repository = get(
        RemoteRepository,
        name=full_name.split("/")[1],
        full_name=full_name,
        clone_url=f"https://github.com/{full_name}.git",
        html_url=f"https://github.com/{full_name}",
        avatar_url="https://avatars.githubusercontent.com/u/647025",
        private=private,
        vcs="git",
        vcs_provider="github",
    )
    get(
        RemoteRepositoryRelation,
        remote_repository=repository,
        user=user,
        account=account,
        admin=admin,
    )
    return repository


@pytest.fixture
def repositories(user):
    account = get(SocialAccount, user=user, provider="github")
    return {
        "public": add_repository(user, account, "pypa/pip-tools"),
        "private": add_repository(
            user, account, "pypa/pip-secret", private=True, admin=False
        ),
        "imported": add_repository(user, account, "pypa/pip-imported"),
    }


def search(page, query):
    page.locator(".ui.search input.text").fill(query)


def result(page, full_name):
    return page.locator(".ui.search .results .result", has_text=full_name)


def test_import_search_and_select(dashboard, repositories):
    dashboard.open("projects_import")
    search(dashboard, "pip")
    expect(result(dashboard, "pypa/pip-tools")).to_be_visible()
    expect(result(dashboard, "pypa/pip-secret")).to_be_visible()
    expect(result(dashboard, "pypa/pip-tools")).to_contain_text(
        "https://github.com/pypa/pip-tools.git"
    )
    expect(dashboard.get_by_text("Select a repository")).to_be_visible()

    result(dashboard, "pypa/pip-tools").click()

    card = dashboard.locator(".ui.fluid.card", has_text="pypa/pip-tools")
    expect(card).to_be_visible()
    expect(dashboard.get_by_text("Select a repository")).to_be_hidden()
    expect(card.get_by_text("Repository is public")).to_be_visible()
    expect(card.get_by_text("Repository is private")).to_be_hidden()
    expect(
        card.get_by_text("Repository can be automatically configured")
    ).to_be_visible()
    expect(card.get_by_text("Repository is already configured")).to_be_hidden()
    expect(card.locator("img").first).to_have_attribute(
        "src", "https://avatars.githubusercontent.com/u/647025"
    )

    continue_button = card.get_by_role("button", name="Continue")
    expect(continue_button).not_to_have_class(re.compile("disabled"))
    with dashboard.expect_request(lambda r: r.method == "POST") as request:
        continue_button.click()
    data = request.value.post_data
    assert "name=pip-tools" in data
    assert "repo=https%3A%2F%2Fgithub.com%2Fpypa%2Fpip-tools.git" in data
    assert "repo_type=git" in data
    assert f"remote_repository={repositories['public'].pk}" in data


def test_import_private_repository(dashboard, repositories):
    dashboard.open("projects_import")
    search(dashboard, "secret")
    result(dashboard, "pypa/pip-secret").click()

    card = dashboard.locator(".ui.fluid.card", has_text="pypa/pip-secret")
    expect(card.get_by_text("Repository is private")).to_be_visible()
    expect(card.get_by_text("Repository is private")).to_have_class(re.compile("red"))
    expect(card.get_by_text("Private repositories are not supported")).to_be_visible()
    expect(card.get_by_text("Repository is public")).to_be_hidden()
    expect(card.get_by_text("Repository must be manually configured")).to_be_visible()
    expect(card.get_by_role("button", name="Continue")).to_have_class(
        re.compile("disabled")
    )


def test_import_already_imported_repository(dashboard, repositories, user):
    get(
        Project,
        slug="pip-imported",
        name="Pip imported",
        users=[user],
        remote_repository=repositories["imported"],
        main_language_project=None,
    )
    dashboard.open("projects_import")
    search(dashboard, "imported")
    result(dashboard, "pypa/pip-imported").click()
    card = dashboard.locator(".ui.fluid.card", has_text="pypa/pip-imported")
    expect(card.get_by_text("Repository is already configured")).to_be_visible()
    project_link = card.locator("a.label", has_text="Pip imported")
    expect(project_link).to_be_visible()
    expect(project_link).to_have_attribute("href", re.compile("pip-imported"))


def test_import_select_another_repository(dashboard, repositories):
    dashboard.open("projects_import")
    search(dashboard, "secret")
    result(dashboard, "pypa/pip-secret").click()
    search(dashboard, "tools")
    result(dashboard, "pypa/pip-tools").click()
    card = dashboard.locator(".ui.fluid.card", has_text="pypa/pip-tools")
    expect(card.get_by_text("Repository is public")).to_be_visible()
    expect(card.get_by_role("button", name="Continue")).not_to_have_class(
        re.compile("disabled")
    )


def test_import_no_results_repair(dashboard, repositories):
    dashboard.open("projects_import")
    search(dashboard, "nothing-matches")
    popup = dashboard.locator(".ui.popup", has_text="Not finding a repository?")
    expect(popup).to_be_visible()
    popup.get_by_text("Repair").click()
    modal = dashboard.locator(".ui.modal", has_text="Repairing repository listing")
    expect(modal).to_be_visible()


def test_import_repair_from_url(dashboard, repositories):
    dashboard.goto(dashboard.url_for("/dashboard/import/#repair"))
    modal = dashboard.locator(".ui.modal", has_text="Repairing repository listing")
    expect(modal).to_be_visible()


def test_import_sync_repositories(dashboard, repositories):
    def sync(route):
        route.fulfill(json={"task_id": "1", "url": "/api/v2/jobs/status/1/"})

    def status(route):
        route.fulfill(json={"finished": True, "success": True})

    dashboard.route("**/api/v2/jobs/sync-remote-repositories/", sync)
    dashboard.route("**/api/v2/jobs/status/1/", status)
    dashboard.goto(dashboard.url_for("/dashboard/import/#repair"))
    modal = dashboard.locator(".ui.modal", has_text="Repairing repository listing")
    button = modal.locator(".button", has_text="Refresh your repositories")
    with dashboard.expect_request("**/api/v2/jobs/sync-remote-repositories/"):
        button.click()
    expect(button).to_have_class(re.compile("loading"))
    expect(button).to_have_class(re.compile("positive"), timeout=10000)
    expect(button).not_to_have_class(re.compile("loading"))
    expect(button.locator(".fa-check")).to_be_visible()


def test_import_sync_repositories_error(dashboard, repositories):
    dashboard.ignore_console_error("Sync failed")
    dashboard.route(
        "**/api/v2/jobs/sync-remote-repositories/",
        lambda route: route.fulfill(status=500, json={"detail": "Sync failed"}),
    )
    dashboard.goto(dashboard.url_for("/dashboard/import/#repair"))
    modal = dashboard.locator(".ui.modal", has_text="Repairing repository listing")
    modal.locator(".button", has_text="Refresh your repositories").click()
    modal.locator(".button", has_text="Go back").click()
    expect(
        dashboard.get_by_text(
            "There was an error while syncing your remote repositories"
        )
    ).to_be_visible()


def test_import_search_escapes_names(dashboard, repositories):
    repository = repositories["public"]
    repository.full_name = 'pypa/<img src="x" onerror="window.pwned = true">'
    repository.save()
    dashboard.open("projects_import")
    search(dashboard, "pypa")
    expect(result(dashboard, "pypa/<img")).to_be_visible()
    assert dashboard.evaluate("() => window.pwned") is None
