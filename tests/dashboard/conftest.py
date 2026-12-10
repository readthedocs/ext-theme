"""
Browser tests for the dashboard front end.

These render real dashboard pages with the Read the Docs application, using
the compiled theme assets, and drive them with Playwright. They test what a
user sees and does, so they don't depend on how the front end is implemented.
"""

import os
import re

import pytest
from django.contrib.auth.models import User
from django.test import Client
from django.urls import reverse
from django_dynamic_fixture import get

from readthedocs.builds.constants import LATEST
from readthedocs.builds.models import Version
from readthedocs.projects.models import Project

# Playwright runs an event loop in this thread, the ORM is used outside of it.
os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")

# Browser console noise that has nothing to do with the dashboard code
IGNORED_CONSOLE_ERRORS = [
    re.compile(r"Content Security Policy directive .* invalid source"),
    re.compile(r"Permissions policy violation"),
    re.compile(r"Failed to load resource"),
    re.compile(r"Popup does not fit within the boundaries of the viewport"),
]


@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args):
    if path := os.environ.get("CHROMIUM_PATH"):
        return {**browser_type_launch_args, "executable_path": path}
    return browser_type_launch_args


@pytest.fixture(autouse=True)
def dashboard_settings(settings):
    settings.RTD_EXT_THEME_ENABLED = True
    settings.RTD_ALLOW_ORGANIZATIONS = False


@pytest.fixture
def user(transactional_db):
    return get(User, username="eric", email="eric@example.com")


@pytest.fixture
def project(user):
    project = get(
        Project,
        slug="pip",
        name="Pip",
        users=[user],
        main_language_project=None,
        repo="https://github.com/pypa/pip",
    )
    Version.objects.filter(project=project, slug=LATEST).update(active=True, built=True)
    return project


@pytest.fixture
def anonymous(live_server, page):
    """A browser page that fails the test on any JavaScript error."""
    errors = []
    ignored = list(IGNORED_CONSOLE_ERRORS)
    page.on("pageerror", lambda error: errors.append(str(error)))

    def on_console(message):
        if message.type == "error" and not any(
            pattern.search(message.text) for pattern in ignored
        ):
            errors.append(message.text)

    page.on("console", on_console)
    page.set_default_timeout(5000)
    page.open = lambda name, *args, **kwargs: page.goto(
        live_server.url + reverse(name, args=args, kwargs=kwargs)
    )
    page.url_for = lambda path: live_server.url + path
    page.ignore_console_error = lambda pattern: ignored.append(re.compile(pattern))
    yield page
    assert errors == []


@pytest.fixture
def dashboard(anonymous, live_server, user):
    """A browser page with a logged in user."""
    client = Client()
    client.force_login(user)
    anonymous.context.add_cookies(
        [
            {
                "name": "sessionid",
                "value": client.cookies["sessionid"].value,
                "url": live_server.url,
            }
        ]
    )
    return anonymous
