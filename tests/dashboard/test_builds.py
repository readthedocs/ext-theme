import re
from datetime import timedelta

import pytest
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone
from django_dynamic_fixture import get
from playwright.sync_api import expect

from readthedocs.builds.constants import BUILD_STATE_BUILDING
from readthedocs.builds.constants import BUILD_STATE_FINISHED
from readthedocs.builds.constants import LATEST
from readthedocs.builds.models import Build
from readthedocs.builds.models import BuildCommandResult
from readthedocs.doc_builder.exceptions import BuildUserError
from readthedocs.notifications.models import Notification


def add_command(build, command, output="", exit_code=0, finished=True):
    start = timezone.now() - timedelta(seconds=30)
    return get(
        BuildCommandResult,
        build=build,
        command=command,
        output=output,
        exit_code=exit_code,
        start_time=start,
        end_time=start + timedelta(seconds=3) if finished else None,
    )


@pytest.fixture
def build(project):
    build = get(
        Build,
        project=project,
        version=project.versions.get(slug=LATEST),
        state=BUILD_STATE_FINISHED,
        success=True,
        length=95,
        commit="a1b2c3d4e5f6a7b8c9d0",
        cold_storage=False,
    )
    add_command(build, "git clone https://github.com/pypa/pip", "Cloning\ndone")
    add_command(build, "pip freeze", "sphinx==9.0")
    add_command(
        build,
        "python -m sphinx -b html docs out",
        "Running Sphinx\nbuild succeeded",
    )
    return build


@pytest.fixture
def failed_build(project):
    build = get(
        Build,
        project=project,
        version=project.versions.get(slug=LATEST),
        state=BUILD_STATE_FINISHED,
        success=False,
        length=12,
        cold_storage=False,
    )
    add_command(build, "git clone https://github.com/pypa/pip", "done")
    add_command(build, "python -m sphinx", "Extension error\nconf.py not found", 1)
    Notification.objects.create(
        message_id=BuildUserError.GENERIC,
        attached_to_content_type=ContentType.objects.get_for_model(Build),
        attached_to_id=build.pk,
    )
    return build


def command_row(page, command):
    return page.locator("tr.command", has_text=command)


def output_line(page, text):
    return page.locator("td.stdout code", has_text=text)


def test_build_metadata(dashboard, project, build):
    dashboard.open("builds_detail", project.slug, build.pk)
    expect(dashboard.get_by_text("1m 35s")).to_be_visible()
    commit = dashboard.locator("a", has_text="a1b2c3d4")
    expect(commit).to_be_visible()
    assert "a1b2c3d4e5f6a7b8c9d0" in commit.get_attribute("href")
    expect(dashboard.locator(".ui.progress")).to_contain_text("Build succeeded")
    expect(dashboard.locator(".ui.progress")).to_have_class(re.compile("success"))
    view_docs = dashboard.locator("a.item", has_text="View docs")
    expect(view_docs).not_to_have_class(re.compile("disabled"))
    assert view_docs.get_attribute("href")
    expect(dashboard.locator("a.item", has_text="Cancel")).to_be_hidden()
    expect(dashboard.locator(".item", has_text="Rebuild")).to_be_visible()


def test_build_commands_expand(dashboard, project, build):
    dashboard.open("builds_detail", project.slug, build.pk)
    clone = command_row(dashboard, "git clone")
    expect(clone).to_be_visible()
    expect(clone.get_by_text("3s", exact=True)).to_be_visible()
    expect(output_line(dashboard, "Cloning")).to_be_hidden()
    clone.locator("code", has_text="git clone").click()
    expect(output_line(dashboard, "Cloning")).to_be_visible()
    expect(output_line(dashboard, "done")).to_be_visible()
    clone.locator("code", has_text="git clone").click()
    expect(output_line(dashboard, "Cloning")).to_be_hidden()


def test_build_debug_commands(dashboard, project, build):
    dashboard.open("builds_detail", project.slug, build.pk)
    expect(command_row(dashboard, "git clone")).to_be_visible()
    expect(command_row(dashboard, "pip freeze")).to_be_hidden()
    expect(command_row(dashboard, "readthedocs-build --show-config")).to_be_hidden()
    dashboard.locator("a.item", has_text="Debug").click()
    expect(command_row(dashboard, "pip freeze")).to_be_visible()
    expect(command_row(dashboard, "readthedocs-build --show-config")).to_be_visible()
    dashboard.locator("a.item", has_text="Debug").click()
    expect(command_row(dashboard, "pip freeze")).to_be_hidden()


def test_build_expanded_view(dashboard, project, build):
    dashboard.open("builds_detail", project.slug, build.pk)
    expect(command_row(dashboard, "git clone")).to_be_visible()
    expect(output_line(dashboard, "Running Sphinx")).to_be_hidden()
    dashboard.locator(".ui.dropdown.item", has_text="Output").click()
    dashboard.locator(".menu a.item", has_text="Expanded").click()
    expect(dashboard).to_have_url(re.compile(r"\?view=raw$"))
    expect(output_line(dashboard, "Running Sphinx")).to_be_visible()
    expect(output_line(dashboard, "Cloning")).to_be_visible()
    expect(
        command_row(dashboard, "git clone").get_by_text("exit-code: 0")
    ).to_be_visible()

    dashboard.reload()
    expect(output_line(dashboard, "Running Sphinx")).to_be_visible()

    dashboard.locator(".ui.dropdown.item", has_text="Output").click()
    dashboard.locator(".menu a.item", has_text="Normal").click()
    expect(dashboard).not_to_have_url(re.compile(r"view=raw"))
    expect(output_line(dashboard, "Running Sphinx")).to_be_hidden()
    expect(
        command_row(dashboard, "git clone").get_by_text("exit-code: 0")
    ).to_be_hidden()


def test_build_wrap_output(dashboard, project, build):
    dashboard.open("builds_detail", project.slug, build.pk)
    table = dashboard.locator("table.command")
    expect(table).to_be_visible()
    expect(table).not_to_have_class(re.compile("single line"))
    dashboard.locator(".checkbox", has_text="Wrap output").locator("input").uncheck(
        force=True
    )
    expect(table).to_have_class(re.compile("single line"))


def test_build_select_line(dashboard, project, build):
    dashboard.open("builds_detail", project.slug, build.pk)
    command = command_row(dashboard, "python -m sphinx")
    command.locator("code", has_text="python -m sphinx").click()
    line = dashboard.locator("tr", has=output_line(dashboard, "build succeeded"))
    line.locator("td.line.number a").click()
    command_id = BuildCommandResult.objects.get(
        build=build, command__contains="sphinx"
    ).pk
    expect(dashboard).to_have_url(re.compile(f"#{command_id}--2$"))
    expect(line).to_have_class(re.compile("marked"))


def test_build_selected_line_from_url(dashboard, project, build):
    command_id = BuildCommandResult.objects.get(
        build=build, command__contains="sphinx"
    ).pk
    dashboard.goto(
        dashboard.url_for(
            f"/projects/{project.slug}/builds/{build.pk}/#{command_id}--2"
        )
    )
    line = dashboard.locator("tr", has=output_line(dashboard, "build succeeded"))
    expect(line).to_be_visible()
    expect(line).to_have_class(re.compile("marked"))
    expect(output_line(dashboard, "Cloning")).to_be_hidden()


def test_failed_build(dashboard, project, failed_build):
    dashboard.open("builds_detail", project.slug, failed_build.pk)
    expect(dashboard.locator(".ui.progress")).to_contain_text("Build failed")
    expect(dashboard.locator(".ui.progress")).to_have_class(re.compile("error"))
    command = command_row(dashboard, "python -m sphinx")
    expect(command.get_by_text("Exit: 1")).to_be_visible()
    expect(output_line(dashboard, "conf.py not found")).to_be_visible()
    expect(dashboard.locator("readthedocs-notification")).to_contain_text(
        "Unknown problem"
    )
    expect(dashboard.locator("a.item", has_text="View docs")).to_have_class(
        re.compile("disabled")
    )


def test_build_in_progress_updates(dashboard, project, build):
    build.state = BUILD_STATE_BUILDING
    build.length = None
    build.save()
    BuildCommandResult.objects.filter(build=build, command__contains="sphinx").update(
        end_time=None, exit_code=None
    )
    dashboard.open("builds_detail", project.slug, build.pk)
    command = command_row(dashboard, "python -m sphinx -b html docs out")
    expect(command.get_by_text("Running")).to_be_visible()
    expect(dashboard.locator("a.item", has_text="Cancel")).to_be_visible()
    expect(dashboard.locator(".ui.header .loading.icon")).to_be_visible()

    BuildCommandResult.objects.filter(build=build, command__contains="sphinx").update(
        end_time=timezone.now(), exit_code=0
    )
    add_command(build, "python -m sphinx -b pdf", "Writing PDF")
    build.state = BUILD_STATE_FINISHED
    build.success = True
    build.length = 40
    build.save()

    expect(command_row(dashboard, "-b pdf")).to_be_visible(timeout=10000)
    expect(command.get_by_text("Running")).to_be_hidden()
    expect(dashboard.locator(".ui.progress")).to_contain_text("Build succeeded")
    expect(dashboard.locator("a.item", has_text="Cancel")).to_be_hidden()
    expect(dashboard.locator(".ui.header .fa-check.icon")).to_be_visible()


def test_build_cancel(dashboard, project, build):
    build.state = BUILD_STATE_BUILDING
    build.save()
    dashboard.open("builds_detail", project.slug, build.pk)
    with dashboard.expect_request(lambda request: request.method == "POST"):
        dashboard.locator("a.item", has_text="Cancel").click()


def test_build_list_date_popup(dashboard, project, build):
    dashboard.open("builds_project_list", project.slug)
    started = dashboard.locator(".sub.header .item", has_text="Started")
    started.dispatch_event("mouseover")
    expect(dashboard.locator(".ui.popup.visible")).to_contain_text(str(build.date.year))


def test_build_chip_popup(dashboard, project, failed_build):
    dashboard.open("projects_detail", project.slug)
    chip = dashboard.locator(".ui.chip.label", has_text=f"#{failed_build.pk}")
    chip.hover()
    card = dashboard.locator(".ui.popup.visible .card")
    expect(card).to_contain_text(f"#{failed_build.pk}")
    expect(card).to_contain_text("Unknown problem")


def test_version_chip_popup(dashboard, project, build):
    dashboard.open("builds_project_list", project.slug)
    chip = dashboard.locator(".ui.chip.label", has_text="latest")
    chip.hover()
    card = dashboard.locator(".ui.popup.visible .card")
    expect(card).to_contain_text("Version latest")
    docs = card.locator(".item", has_text="Documentation").locator("a")
    expect(docs).to_have_attribute("href", re.compile("pip"))
    expect(docs).to_have_text(re.compile("http"))


def test_version_chip_popup_not_built(dashboard, project, build):
    project.versions.filter(slug=LATEST).update(built=False)
    dashboard.open("builds_project_list", project.slug)
    chip = dashboard.locator(".ui.chip.label", has_text="latest")
    chip.hover()
    card = dashboard.locator(".ui.popup.visible .card")
    expect(card).to_contain_text("Version latest")
    dashboard.wait_for_load_state("networkidle")
    expect(card.locator(".item", has_text="Documentation")).to_have_count(0)


def test_build_view_state_survives_polling(dashboard, project, build):
    build.state = BUILD_STATE_BUILDING
    build.length = None
    build.save()
    dashboard.open("builds_detail", project.slug, build.pk)
    clone = command_row(dashboard, "git clone")
    clone.locator("code", has_text="git clone").click()
    dashboard.locator("a.item", has_text="Debug").click()
    dashboard.locator(".checkbox", has_text="Wrap output").locator("input").uncheck(
        force=True
    )
    expect(output_line(dashboard, "Cloning")).to_be_visible()

    add_command(build, "python -m sphinx -b pdf", "Writing PDF")
    expect(command_row(dashboard, "-b pdf")).to_be_visible(timeout=10000)

    expect(output_line(dashboard, "Cloning")).to_be_visible()
    expect(command_row(dashboard, "pip freeze")).to_be_visible()
    expect(dashboard.locator("table.command")).to_have_class(re.compile("single line"))


def test_build_command_output_grows(dashboard, project, build):
    build.state = BUILD_STATE_BUILDING
    build.save()
    command = add_command(
        build, "python -m sphinx -b epub", "first line", finished=False
    )
    dashboard.open("builds_detail", project.slug, build.pk)
    command_row(dashboard, "-b epub").locator("code", has_text="-b epub").click()
    expect(output_line(dashboard, "first line")).to_be_visible()
    command.output = "first line\nsecond line"
    command.save()
    expect(output_line(dashboard, "second line")).to_be_visible(timeout=10000)
    expect(output_line(dashboard, "first line")).to_have_count(1)
