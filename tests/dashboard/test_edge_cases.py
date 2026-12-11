"""
Failure paths and hostile input for the dashboard front end.
"""

import re

import pytest
from django_dynamic_fixture import get
from playwright.sync_api import expect

from readthedocs.builds.constants import BUILD_STATE_BUILDING
from readthedocs.builds.constants import LATEST
from readthedocs.builds.models import Build
from readthedocs.builds.models import BuildCommandResult
from readthedocs.builds.models import Version
from readthedocs.projects.models import Project

HOSTILE = '<img src="x" onerror="window.pwned = true">'


def not_pwned(page):
    assert page.evaluate("() => window.pwned") is None


def test_build_output_is_text(dashboard, project):
    build = get(
        Build,
        project=project,
        version=project.versions.get(slug=LATEST),
        state="finished",
        success=True,
    )
    get(BuildCommandResult, build=build, command=f"echo {HOSTILE}", output=HOSTILE)
    dashboard.open("builds_detail", project.slug, build.pk)
    command = dashboard.locator(".command code", has_text="echo")
    expect(command).to_contain_text("<img")
    command.click()
    expect(dashboard.get_by_text(HOSTILE, exact=True)).to_be_visible()
    not_pwned(dashboard)


def test_build_detail_api_error(dashboard, project):
    build = get(
        Build,
        project=project,
        version=project.versions.get(slug=LATEST),
        state=BUILD_STATE_BUILDING,
    )
    dashboard.route(
        re.compile(r".*/api/v3/projects/.*/builds/.*"),
        lambda route: route.fulfill(status=500, body="error"),
    )
    dashboard.open("builds_detail", project.slug, build.pk)
    dashboard.wait_for_timeout(3000)
    # The page stays usable and shows the build header from the server
    expect(dashboard.get_by_text(f"#{build.pk}").first).to_be_visible()


def test_version_search_escapes_names(dashboard, project):
    get(
        Version,
        project=project,
        slug="evil",
        verbose_name=f"evil {HOSTILE}",
        active=False,
        type="branch",
    )
    dashboard.open("project_version_create", project.slug)
    search = dashboard.locator(".ui.search:not(.category)")
    search.locator("input").fill("evil")
    result = search.locator(".results .result").first
    expect(result).to_contain_text("<img")
    not_pwned(dashboard)


@pytest.mark.parametrize(
    "name,slug",
    [
        ("Café Société", "cafe-societe"),
        ("  Leading and trailing  ", "leading-and-trailing"),
        ("Under_score and--dashes", "under-score-and-dashes"),
        ("123 Numbers", "123-numbers"),
        ("It's a test", "its-a-test"),
        ("a.b.c", "abc"),
        ("Ñandú ü", "nandu-u"),
        ("C++ & C#", "c-c"),
    ],
)
def test_organization_slug_matches_server(dashboard, settings, name, slug):
    settings.RTD_ALLOW_ORGANIZATIONS = True
    dashboard.goto(dashboard.url_for("/organizations/create/#/new"))
    dashboard.locator("[name=name]").press_sequentially(name)
    expect(dashboard.locator("[name=slug]")).to_have_value(slug)


def test_filter_keeps_other_parameters(dashboard, project):
    dashboard.goto(dashboard.url_for(f"/projects/{project.slug}/?sort=-modified"))
    dashboard.locator(".ui.filter.dropdown", has_text="Privacy").click()
    dashboard.locator(".ui.filter.dropdown .menu .item", has_text="Public").click()
    dashboard.wait_for_url("**privacy=public**")
    assert "sort=-modified" in dashboard.url
