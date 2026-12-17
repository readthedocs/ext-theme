"""
Browser tests for the dashboard front end.

These render real dashboard pages with the Read the Docs application, using
the compiled theme assets, and drive them with Playwright. They test what a
user sees and does, so they don't depend on how the front end is implemented.
"""

import os
import re
import time

import pytest
from django.contrib.auth.models import User
from django.test import Client
from django.urls import reverse
from django_dynamic_fixture import get

from readthedocs.builds.constants import BUILD_STATE_FINISHED
from readthedocs.builds.constants import LATEST
from readthedocs.builds.models import Build
from readthedocs.builds.models import Version
from readthedocs.integrations.models import Integration
from readthedocs.invitations.models import Invitation
from readthedocs.organizations.models import Organization
from readthedocs.organizations.models import Team
from readthedocs.organizations.models import TeamMember
from readthedocs.projects.models import AutomationRule
from readthedocs.projects.models import Domain
from readthedocs.projects.models import EmailHook
from readthedocs.projects.models import EnvironmentVariable
from readthedocs.projects.models import Project
from readthedocs.projects.models import WebHook
from readthedocs.redirects.constants import EXACT_REDIRECT
from readthedocs.redirects.models import Redirect
from readthedocs.search.models import SearchQuery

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
    # Record a recent password confirmation, so pages that ask the user to
    # confirm access let them through
    session = client.session
    session["account_authentication_methods"] = [
        {"method": "password", "at": time.time(), "reauthenticated": True}
    ]
    session["account_authentication_methods_user"] = str(user.pk)
    session.save()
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


@pytest.fixture
def organizations(settings):
    settings.RTD_ALLOW_ORGANIZATIONS = True


@pytest.fixture
def full_project(project, user):
    version = project.versions.get(slug=LATEST)
    get(Version, project=project, slug="v1.0", verbose_name="v1.0", active=True)
    get(
        Build,
        project=project,
        version=version,
        state=BUILD_STATE_FINISHED,
        success=True,
    )
    get(Redirect, project=project, redirect_type=EXACT_REDIRECT, from_url="/a/")
    get(Redirect, project=project, redirect_type=EXACT_REDIRECT, from_url="/b/")
    for priority, description in enumerate(["First rule", "Second rule"]):
        get(
            AutomationRule,
            project=project,
            priority=priority,
            description=description,
            action=AutomationRule.ACTIVATE_VERSION_ACTION,
            version_types=["branch"],
            version_predefined_match_pattern="all-versions",
        )
    get(Domain, project=project, domain="docs.example.com")
    get(EnvironmentVariable, project=project, name="TOKEN", value="secret")
    get(WebHook, project=project, url="https://example.com/hook")
    get(Integration, project=project, integration_type=Integration.GITHUB_WEBHOOK)
    subproject = get(Project, slug="sub", users=[user], main_language_project=None)
    project.add_subproject(subproject)
    get(
        Project,
        slug="pip-es",
        language="es",
        users=[user],
        main_language_project=project,
    )
    project.users.add(get(User, username="santos"))
    get(EmailHook, project=project, email="team@example.com")
    get(
        SearchQuery,
        project=project,
        version=version,
        query="install",
        total_results=3,
    )
    Invitation.objects.invite(from_user=user, obj=project, to_email="new@example.com")
    return project


@pytest.fixture
def full_organization(organizations, user, full_project):
    organization = get(
        Organization,
        slug="pypa",
        name="PyPA",
        owners=[user],
        projects=[full_project],
    )
    team = get(Team, organization=organization, name="Maintainers", slug="maintainers")
    get(TeamMember, team=team, member=get(User, username="anthony"))
    return organization
