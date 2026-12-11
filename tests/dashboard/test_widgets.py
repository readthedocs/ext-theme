import re

from django.contrib import messages
from django.contrib.messages.storage.cookie import CookieStorage
from django.http import HttpResponse
from django.test import RequestFactory
from playwright.sync_api import expect

from readthedocs.projects.models import WebHook
from readthedocs.projects.models import WebHookEvent


def add_message(page, level, text):
    storage = CookieStorage(RequestFactory().get("/"))
    storage.add(level, text)
    response = HttpResponse()
    storage.update(response)
    page.context.add_cookies(
        [
            {
                "name": "messages",
                "value": response.cookies["messages"].value,
                "url": page.url_for("/"),
            }
        ]
    )


def test_message_toast(dashboard, project):
    add_message(dashboard, messages.SUCCESS, "Project <b>saved</b>")
    dashboard.open("projects_detail", project.slug)
    toast = dashboard.locator(".ui.toast")
    expect(toast).to_be_visible()
    expect(toast).to_have_class(re.compile("success"))
    # The message is shown as text, not HTML
    expect(toast).to_contain_text("Project <b>saved</b>")
    expect(toast.locator("b")).to_have_count(0)


def test_error_message_toast(dashboard, project):
    add_message(dashboard, messages.ERROR, "Something went wrong")
    dashboard.open("projects_detail", project.slug)
    toast = dashboard.locator(".ui.toast")
    expect(toast).to_contain_text("Something went wrong")
    expect(toast).to_have_class(re.compile("error"))


def test_multiple_select_dropdown(dashboard, project):
    for name, _ in WebHookEvent.EVENTS:
        WebHookEvent.objects.get_or_create(name=name)
    dashboard.open("projects_webhooks_create", project.slug)
    dashboard.locator("[name=url]").fill("https://example.com/hook")
    dropdown = dashboard.locator(".ui.dropdown:has(select[name=events])")
    dropdown.click()
    dropdown.locator(".menu .item:visible").first.click()
    dropdown.locator(".menu .item:visible").first.click()
    expect(dropdown.locator("a.ui.label")).to_have_count(2)
    dashboard.locator("form.ui.form [type=submit]").last.click()
    dashboard.wait_for_load_state("networkidle")
    assert WebHook.objects.get(project=project).events.count() == 2


def test_checkbox_help_popup(dashboard, project):
    dashboard.open("projects_advanced", project.slug)
    icon = dashboard.locator(".ui.checkbox label i[data-html]").first
    icon.scroll_into_view_if_needed()
    icon.dispatch_event("mouseover")
    popup = dashboard.locator(".ui.popup.visible")
    expect(popup).to_be_visible()
    assert popup.inner_html().strip() == icon.get_attribute("data-html").strip()


def test_disabled_checkbox_help_popup(dashboard, project):
    # Without a webhook integration, pull request builds can't be enabled and
    # the help popup explains how to fix it
    dashboard.open("projects_pull_requests", project.slug)
    field = dashboard.locator(
        ".field", has=dashboard.locator("[name=external_builds_enabled]")
    )
    expect(field.locator("input")).to_be_disabled()
    field.locator("i[data-html]").hover()
    popup = dashboard.locator(".ui.popup.visible")
    expect(popup).to_contain_text("you need a GitHub or GitLab integration")
    popup.get_by_role("link", name="integration").click()
    dashboard.wait_for_url("**/integrations/")
