import re

import pytest
from django_dynamic_fixture import get
from playwright.sync_api import expect

from readthedocs.organizations.models import Organization
from readthedocs.organizations.models import Team


@pytest.fixture(autouse=True)
def organizations(settings):
    settings.RTD_ALLOW_ORGANIZATIONS = True


@pytest.fixture
def organization(user, project):
    organization = get(
        Organization, slug="pypa", name="PyPA", owners=[user], projects=[project]
    )
    get(Team, organization=organization, name="Maintainers", slug="maintainers")
    return organization


def test_organization_create_example_url(dashboard):
    dashboard.goto(dashboard.url_for("/organizations/create/#/new"))
    name = dashboard.locator("[name=name]")
    expect(name).to_be_visible()
    example = dashboard.locator("code", has_text="readthedocs-hosted.com")
    expect(example).to_have_text("https://organization-project.readthedocs-hosted.com")
    name.press_sequentially("Python Packaging_ Authority!")
    expect(example).to_have_text(
        "https://python-packaging-authority-project.readthedocs-hosted.com"
    )
    expect(dashboard.locator("[name=slug]")).to_have_value("python-packaging-authority")


def test_organization_create_tabs(dashboard):
    dashboard.open("organization_create")
    expect(dashboard.locator("[name=name]")).to_be_hidden()
    dashboard.locator(".item[data-tab=new]").click()
    expect(dashboard.locator("[name=name]")).to_be_visible()
    expect(dashboard).to_have_url(re.compile("#/new$"))


def test_organization_header_expands(dashboard, organization):
    dashboard.open("organization_detail", organization.slug)
    toggle = dashboard.locator(".ui.primary.label:has(.fa-caret-down)")
    expect(toggle).to_be_visible()
    owners = dashboard.locator(".ui.sub.header", has_text="Owners")
    expect(owners).to_be_hidden()
    toggle.click()
    expect(owners).to_be_visible()
    dashboard.locator(".ui.primary.label:has(.fa-caret-up)").click()
    expect(owners).to_be_hidden()


def test_organization_project_filter(dashboard, organization, project):
    dashboard.open("organization_detail", organization.slug)
    dashboard.locator(".ui.filter.dropdown", has_text="Team").click()
    dashboard.locator(".ui.filter.dropdown .menu .item", has_text="Maintainers").click()
    dashboard.wait_for_url(re.compile("teams__slug=maintainers"))


def test_organization_delete_modal(dashboard, organization):
    dashboard.open("organization_edit", organization.slug)
    modal = dashboard.locator(".ui.modal", has_text="Delete organization")
    expect(modal).to_be_hidden()
    dashboard.locator(".button", has_text="Delete organization").first.click()
    expect(modal).to_be_visible()


def test_organization_owner_invite_modal(dashboard, organization):
    dashboard.open("organization_owners", organization.slug)
    modal = dashboard.locator(".ui.modal", has_text="Invite organization owner")
    expect(modal).to_be_hidden()
    dashboard.locator(".button", has_text="Invite owner").first.click()
    expect(modal).to_be_visible()


def test_organization_security_log_dropdown(dashboard, organization):
    dashboard.open("organization_security_log", organization.slug)
    dropdown = (
        dashboard.locator(".ui.dropdown", has=dashboard.locator(".menu"))
        .filter(has_text=re.compile("Download|Export|days", re.I))
        .first
    )
    dropdown.click()
    expect(dropdown.locator(".menu")).to_be_visible()


def test_organization_owner_invite_error_shows_modal(dashboard, organization):
    dashboard.open("organization_owners", organization.slug)
    dashboard.locator(".button", has_text="Invite owner").first.click()
    modal = dashboard.locator(".ui.modal", has_text="Invite organization owner")
    modal.locator("input[type=text]").first.fill("nobody-with-this-name")
    modal.locator("input[type=submit]").click()
    dashboard.wait_for_load_state()
    expect(modal).to_be_visible()
    expect(modal.locator(".error, .ui.negative")).not_to_have_count(0)
