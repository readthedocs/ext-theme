import re

from django_dynamic_fixture import get
from playwright.sync_api import expect

from readthedocs.projects.models import Project
from readthedocs.redirects.models import Redirect


def test_header_project_search(dashboard, project):
    get(Project, slug="other", name="Other", users=[project.users.first()])
    dashboard.open("projects_dashboard")
    dashboard.get_by_placeholder("Search projects").fill("Pi")
    results = dashboard.locator(".ui.category.search .results")
    expect(results.get_by_text("Pip", exact=True)).to_be_visible()
    expect(results.get_by_text("Other")).to_have_count(0)


def test_header_user_menu_log_out(dashboard, project):
    dashboard.open("projects_dashboard")
    dashboard.get_by_alt_text("User avatar").click()
    log_out = dashboard.locator(".ui.dropdown .menu .item:visible", has_text="Log out")
    expect(log_out).to_be_visible()
    log_out.click()
    dashboard.wait_for_url("**/")
    dashboard.open("projects_dashboard")
    expect(dashboard).to_have_url(re.compile("/accounts/login/"))


def test_project_header_expands(dashboard, project):
    dashboard.open("projects_detail", project.slug)
    maintainers = dashboard.get_by_text("Maintainers")
    expect(maintainers).to_be_hidden()
    toggle = dashboard.locator(".ui.primary.label .fa-caret-down")
    toggle.click()
    expect(maintainers).to_be_visible()
    expect(dashboard.locator(".ui.primary.label .fa-caret-up")).to_be_visible()
    dashboard.locator(".ui.primary.label .fa-caret-up").click()
    expect(maintainers).to_be_hidden()


def test_filter_submits_on_select(dashboard, project):
    dashboard.open("projects_detail", project.slug)
    dashboard.locator(".ui.filter.dropdown", has_text="Privacy").click()
    dashboard.locator(".ui.filter.dropdown .menu .item", has_text="Public").click()
    dashboard.wait_for_url("**privacy=public**")
    expect(
        dashboard.locator(".ui.filter.dropdown", has_text="Privacy").locator(".text")
    ).to_have_text("Public versions")


def test_modal_opens_from_button(dashboard, project):
    dashboard.open("projects_edit", project.slug)
    modal = dashboard.locator(".ui.modal", has_text="Are you sure")
    expect(modal).to_be_hidden()
    dashboard.get_by_text("Delete project", exact=True).locator(
        "visible=true"
    ).last.click()
    expect(modal).to_be_visible()
    modal.get_by_text("Cancel").click()
    expect(modal).to_be_hidden()


def test_list_remove_button_opens_modal(dashboard, project):
    get(Redirect, project=project, from_url="/old/", to_url="/new/")
    dashboard.open("projects_redirects", project.slug)
    modal = dashboard.locator(".ui.modal", has_text="Remove redirect")
    expect(modal).to_be_hidden()
    dashboard.locator(".ui.icon.button:has(.fa-trash)").click()
    expect(modal).to_be_visible()


def test_form_field_help_popup(dashboard, project):
    dashboard.open("projects_edit", project.slug)
    label = dashboard.locator("label[data-html]").first
    label.dispatch_event("mouseover")
    popup = dashboard.locator(".ui.popup.visible")
    expect(popup).to_be_visible()
    assert popup.inner_html().strip() == label.get_attribute("data-html").strip()


def test_dashboard_announcement_closes(dashboard, user):
    dashboard.open("projects_dashboard")
    card = dashboard.locator(".ui.card", has_text="example projects")
    expect(card).to_be_visible()
    card.locator(".close.icon").click()
    expect(card).to_be_hidden()
    dashboard.reload()
    dashboard.wait_for_load_state("networkidle")
    expect(card).to_be_hidden()


def test_subproject_chip_popup(dashboard, project, user):
    child = get(
        Project,
        slug="pip-child",
        name="Pip child",
        users=[user],
        main_language_project=None,
    )
    project.add_subproject(child)
    dashboard.open("projects_detail", project.slug)
    dashboard.locator(".ui.primary.label .fa-caret-down").click()
    chip = dashboard.locator(".ui.chip.label", has_text="Pip child")
    chip.hover()
    card = dashboard.locator(".ui.popup.visible .card")
    expect(card).to_contain_text("pip-child")
    docs = card.locator(".item", has_text="Documentation").locator("a")
    expect(docs).to_have_text(
        re.compile("http.*pip-child|http.*pip/projects/pip-child")
    )
    expect(card.locator("a", has_text="View docs")).to_have_attribute(
        "href", re.compile("pip-child")
    )


def test_tagged_projects_dropdown(dashboard, project):
    project.tags.add("python")
    dashboard.goto(dashboard.url_for("/projects/tags/python/"))
    dropdown = dashboard.locator(".ui.select.dropdown", has_text="python")
    dropdown.click()
    expect(dropdown.locator(".menu")).to_be_visible()


def test_header_project_search_opens_project(dashboard, project):
    dashboard.open("projects_dashboard")
    dashboard.get_by_placeholder("Search projects").fill("Pi")
    dashboard.locator(".ui.category.search .results .result", has_text="Pip").click()
    dashboard.wait_for_url(dashboard.url_for(f"/projects/{project.slug}/"))


def test_dashboard_announcements_close_separately(dashboard, user):
    dashboard.open("projects_dashboard")
    dashboard.evaluate("() => localStorage.setItem('announcements.other', 'true')")
    dashboard.reload()
    expect(dashboard.locator(".ui.card", has_text="example projects")).to_be_visible()
