from allauth.mfa.models import Authenticator
from django_dynamic_fixture import get
from playwright.sync_api import expect

from readthedocs.invitations.models import Invitation
from readthedocs.organizations.models import Team


def open_modal(page, trigger, header):
    modal = page.locator(".ui.modal", has=page.locator(".header", has_text=header))
    expect(modal).to_be_hidden()
    trigger.click()
    expect(modal).to_be_visible()
    return modal


def test_project_debug_modal(dashboard, project, user):
    user.is_staff = True
    user.save()
    dashboard.open("projects_detail", project.slug)
    trigger = dashboard.locator("a.item", has_text="Debug").locator("visible=true")
    modal = open_modal(dashboard, trigger.first, "Debug")
    expect(modal).to_contain_text("Project maintainers")


def test_project_invitation_revoke(dashboard, full_project):
    dashboard.open("projects_users", full_project.slug)
    trigger = dashboard.locator("[data-content='Revoke invitation']")
    modal = open_modal(dashboard, trigger, "Revoke invitation")
    modal.locator("[type=submit]").click()
    dashboard.wait_for_load_state("networkidle")
    assert not Invitation.objects.exists()


def test_team_delete_modal(dashboard, full_organization):
    team = full_organization.teams.get()
    dashboard.open("organization_team_edit", full_organization.slug, team.slug)
    trigger = dashboard.locator(".ui.segment a.button", has_text="Delete team")
    modal = open_modal(dashboard, trigger, "Delete team")
    modal.locator("[type=submit]").click()
    dashboard.wait_for_load_state("networkidle")
    assert not Team.objects.exists()


def test_mfa_deactivate_modal(dashboard, user):
    get(Authenticator, user=user, type=Authenticator.Type.TOTP, data={})
    dashboard.goto(dashboard.url_for("/accounts/2fa/"))
    trigger = dashboard.locator("a.button", has_text="Deactivate")
    open_modal(dashboard, trigger, "Deactivate two-factor authentication?")


def test_mfa_recovery_codes_modal(dashboard, user):
    get(Authenticator, user=user, type=Authenticator.Type.TOTP, data={})
    get(
        Authenticator,
        user=user,
        type=Authenticator.Type.RECOVERY_CODES,
        data={"seed": "00" * 20, "used_mask": 0},
    )
    dashboard.goto(dashboard.url_for("/accounts/2fa/recovery-codes/"))
    trigger = dashboard.locator("a.button", has_text="Generate new codes")
    open_modal(dashboard, trigger, "Generate new codes")


def test_import_config_help_modal(dashboard):
    dashboard.goto(dashboard.url_for("/dashboard/import/manual/"))
    dashboard.locator("[name=basics-name]").fill("New project")
    dashboard.locator("[name=basics-repo]").fill("https://github.com/pypa/new")
    dashboard.get_by_role("button", name="Next").click()
    trigger = dashboard.get_by_role("button", name="I need help").locator(
        "visible=true"
    )
    open_modal(dashboard, trigger.first, "Add configuration file to your project")
