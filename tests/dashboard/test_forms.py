import re

from django_dynamic_fixture import get
from playwright.sync_api import expect

from readthedocs.builds.constants import BRANCH
from readthedocs.builds.constants import TAG
from readthedocs.analytics.models import PageView
from readthedocs.builds.models import Version
from readthedocs.projects.models import Feature


def choose(page, field_name, label):
    """Pick a choice from a select field, rendered as a dropdown."""
    field = page.locator(".field", has=page.locator(f"[name={field_name}]"))
    field.locator(".ui.dropdown").first.click()
    field.locator(".menu .item", has_text=label).first.click()


def test_redirect_form_example(dashboard, project):
    dashboard.open("projects_redirects_create", project.slug)
    example = dashboard.locator(".ui.segment", has_text="Redirect from")
    expect(example).to_have_class(re.compile("disabled"))
    expect(example.get_by_text("Redirect from")).to_be_hidden()

    choose(dashboard, "redirect_type", "Page Redirect")
    expect(example).not_to_have_class(re.compile("disabled"))
    expect(example.get_by_text("Redirect from")).to_be_visible()
    from_url = dashboard.locator("[name=from_url]")
    to_url = dashboard.locator("[name=to_url]")
    expect(from_url).to_be_enabled()
    expect(to_url).to_be_enabled()

    from_url.fill("/install.html")
    to_url.fill("/<b>setup</b>.html")
    codes = example.locator("code")
    expect(codes.nth(0)).to_have_text("/$lang/$version/install.html")
    expect(codes.nth(1)).to_have_text("/$lang/$version/<b>setup</b>.html")
    expect(codes.nth(0).locator(".violet.text")).to_have_count(2)

    choose(dashboard, "redirect_type", "Exact Redirect")
    expect(codes.nth(0)).to_have_text("/install.html")
    expect(codes.nth(1)).to_have_text("/<b>setup</b>.html")

    choose(dashboard, "redirect_type", "Clean URL to HTML")
    expect(codes.nth(0)).to_have_text("/**/$file/")
    expect(codes.nth(1)).to_have_text("/**/$file.html")
    expect(from_url).to_be_disabled()
    expect(to_url).to_be_disabled()


def test_redirect_form_edit_initial_values(dashboard, project):
    from readthedocs.redirects.models import Redirect

    redirect = get(
        Redirect,
        project=project,
        redirect_type="exact",
        from_url="/old.html",
        to_url="/new.html",
    )
    dashboard.open("projects_redirects_edit", project.slug, redirect.pk)
    example = dashboard.locator(".ui.segment", has_text="Redirect from")
    codes = example.locator("code")
    expect(codes.nth(0)).to_have_text("/old.html")
    expect(codes.nth(1)).to_have_text("/new.html")
    expect(dashboard.locator("[name=from_url]")).to_be_enabled()


def test_automation_rule_form(dashboard, project):
    dashboard.open("projects_automation_rule_create", project.slug)
    pattern = dashboard.locator("[name=version_match_pattern]")
    message = dashboard.locator(".ui.info.message")
    expect(message).to_be_hidden()

    choose(dashboard, "version_predefined_match_pattern", "Any version")
    expect(message).to_be_visible()
    expect(
        message.get_by_text("All versions will be matched by this rule.")
    ).to_be_visible()
    expect(message.get_by_text("semantic versioning")).to_be_hidden()
    expect(pattern).to_be_disabled()

    choose(dashboard, "version_predefined_match_pattern", "SemVer versions")
    expect(message.get_by_text("semantic versioning")).to_be_visible()
    expect(message.get_by_text("All versions will be matched")).to_be_hidden()

    choose(dashboard, "version_predefined_match_pattern", "Custom match")
    expect(message).to_be_hidden()
    expect(pattern).to_be_enabled()


def test_token_form_custom_expiration(dashboard, project):
    get(Feature, feature_id=Feature.ALLOW_DIRECT_ARTIFACTS_UPLOAD, projects=[project])
    dashboard.open("projects_tokens_create", project.slug)
    date = dashboard.locator("[name=expiration_date]")
    expect(date).to_be_disabled()
    choose(dashboard, "expires_in", "Custom")
    expect(date).to_be_enabled()
    choose(dashboard, "expires_in", "90 days")
    expect(date).to_be_disabled()


def test_version_create_search(dashboard, project):
    get(
        Version,
        project=project,
        slug="v2.0",
        verbose_name="v2.0",
        identifier="abc123",
        type=TAG,
        active=False,
    )
    get(
        Version,
        project=project,
        slug="feature",
        verbose_name="feature",
        identifier="def456",
        type=BRANCH,
        active=False,
    )
    dashboard.open("project_version_create", project.slug)
    dashboard.get_by_placeholder("Search versions").fill("v2")
    result = dashboard.locator(".ui.search .results .result", has_text="v2.0")
    expect(result).to_be_visible()
    expect(result.locator("code")).to_have_text("abc123")
    expect(result.locator(".fa-tag")).to_have_count(1)
    expect(
        dashboard.locator(".ui.search .results .result", has_text="feature")
    ).to_be_hidden()
    result.click()
    dashboard.wait_for_url(re.compile("/version/v2.0/edit/"))


def test_version_create_search_no_results(dashboard, project):
    dashboard.open("project_version_create", project.slug)
    dashboard.get_by_placeholder("Search versions").fill("nothing")
    expect(
        dashboard.locator(".ui.search .results").get_by_text(
            "No matching versions found"
        )
    ).to_be_visible()


def test_search_analytics_chart(dashboard, project):
    dashboard.open("projects_search_analytics", project.slug)
    segment = dashboard.locator(".ui.segment:has(canvas)")
    expect(segment).not_to_have_class(re.compile("loading"))
    dashboard.wait_for_function(
        "() => document.querySelector('canvas').toDataURL().length > 5000"
    )


def add_page_views(project):
    version = project.versions.first()
    for path, count in [("/index.html", 30), ("/install.html", 12)]:
        get(
            PageView,
            project=project,
            version=version,
            path=path,
            full_path=f"/en/latest{path}",
            view_count=count,
            status=200,
        )


def test_traffic_analytics_chart(dashboard, project):
    add_page_views(project)
    dashboard.open("projects_traffic_analytics", project.slug)
    segment = dashboard.locator(".ui.segment:has(canvas)")
    expect(segment).not_to_have_class(re.compile("loading"))
    dashboard.wait_for_function(
        "() => document.querySelector('canvas').toDataURL().length > 5000"
    )


def test_traffic_analytics_filter(dashboard, project):
    add_page_views(project)
    dashboard.open("projects_traffic_analytics", project.slug)
    expect(dashboard.locator("table").get_by_text("/index.html")).to_be_visible()
    dashboard.locator(".ui.filter.dropdown", has_text="URL").click()
    dashboard.locator(
        ".ui.filter.dropdown .menu .item", has_text="/install.html"
    ).click()
    dashboard.wait_for_url(re.compile("install.html"))
    expect(dashboard.locator("table").get_by_text("/index.html")).to_have_count(0)


def test_addons_form_tabs(dashboard, project):
    dashboard.open("projects_addons", project.slug)
    menu = dashboard.locator(".ui.menu:has(.item[data-tab])").first
    tabs = menu.locator(".item[data-tab]")
    second = tabs.nth(1)
    tab_name = second.get_attribute("data-tab")
    second.click()
    expect(second).to_have_class(re.compile("active"))
    expect(dashboard.locator(f".ui.tab[data-tab='{tab_name}']")).to_be_visible()
