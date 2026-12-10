// Build - detail view

import jquery from "jquery";
import dayjs from "dayjs";
import RelativeTime from "dayjs/plugin/relativeTime";
import Duration from "dayjs/plugin/duration";
import LocalizedFormat from "dayjs/plugin/localizedFormat";
import { html, nothing, render } from "lit";
import { map } from "lit/directives/map.js";
import { repeat } from "lit/directives/repeat.js";

import { LightDOMElement } from "../application/elements";
import { updateStatusIcon } from "./status";

dayjs.extend(RelativeTime);
dayjs.extend(Duration);
dayjs.extend(LocalizedFormat);

const STATES = [
  "triggered",
  "queued",
  "cloning",
  "installing",
  "building",
  "uploading",
  "finished",
];

/**
 * Build command from the API, with display helpers
 *
 * @param {Object} command - APIv3 build command data
 */
class BuildCommand {
  constructor(command) {
    // Remove the full path from build command display, and hack debug flag
    // TODO rely on debug flag from build model when it's added
    const re_command_trim =
      /(\/usr\/src\/app|\/home\/docs)\/checkouts\/readthedocs.org\/user_builds\/[^\/]+\/[^\/]+\/[^\/]+\//g;
    this.id = command.id;
    this.command = command.command.replace(re_command_trim, "");
    this.is_debug =
      command.is_debug ?? /^(pip freeze|cat .*conf.py)$/.test(this.command);
    // Failed commands are expanded by default
    this.is_expanded = false;
    this.update(command);
  }

  update(command) {
    this.output_lines = command.output.split(/\n/);
    this.exit_code = command.exit_code || 0;
    this.run_time = command.run_time;
    this.start_time = command.start_time;
    this.end_time = command.end_time;
    if (this.exit_code > 0) {
      this.is_expanded = true;
    }
  }

  get finished() {
    return this.end_time !== null;
  }

  /** Command metadata line, same format as the text log */
  get info_display() {
    return (
      `start-time: ${this.start_time}, ` +
      `end-time: ${this.end_time}, ` +
      `duration: ${this.run_time}, ` +
      `exit-code: ${this.exit_code}`
    );
  }

  get command_class() {
    if (this.is_debug) {
      return "grey";
    } else if (this.exit_code === 183) {
      return "yellow";
    }
    return this.exit_code === 0 ? "olive" : "red";
  }
}

/**
 * Build detail shows build metadata, build commands, and build command output.
 *
 * The build is polled from the API until it is finished. Most of the page is
 * rendered by Django, and this element updates it from the API response:
 *
 * - ``[data-build-loading]`` is in a loading state until the API responds,
 *   ``[data-build-loaded]`` is hidden until then.
 * - ``[data-build-date]``, ``[data-build-duration]``, ``[data-build-commit]``
 *   show the build metadata.
 * - ``[data-build-cancel]``, ``[data-build-rebuild]``, ``[data-build-docs]``
 *   are build actions that depend on the build state.
 * - ``[data-build-notifications]`` and ``[data-build-error]`` show build
 *   errors.
 * - The command output table renders before ``[data-build-polling]``.
 *
 * @property {String} url - APIv3 build detail URL
 * @property {String} notificationsUrl - APIv3 build notification list URL
 * @property {Number} pollInterval - Milliseconds between API polls
 * @property {String} csrfToken - CSRF token, for dismissing notifications
 * @property {String} textRunning - Translated label for running commands
 * @property {String} textKilled - Translated label for killed commands
 * @property {String} textExit - Translated label for the command exit code
 */
export class BuildDetailElement extends LightDOMElement {
  static properties = {
    url: { type: String },
    notificationsUrl: { type: String, attribute: "notifications-url" },
    pollInterval: { type: Number, attribute: "poll-interval" },
    csrfToken: { type: String, attribute: "csrf-token" },
    textRunning: { type: String, attribute: "text-running" },
    textKilled: { type: String, attribute: "text-killed" },
    textExit: { type: String, attribute: "text-exit" },
  };

  constructor() {
    super();
    this.pollInterval = 2000;
    this.build = null;
    this.commands = new Map();
    this.isFinished = false;
    this.showDebug = false;
    this.isWrapped = true;
    // The view mode is kept in the ``view`` query parameter, so the raw log
    // can be linked to directly.
    this.showRaw = new URLSearchParams(location.search).get("view") === "raw";
    this.selected = null;
  }

  connectedCallback() {
    super.connectedCallback();
    this.progress = jquery(this.querySelector(".ui.progress")).progress({
      autoSuccess: false,
      value: 0,
      total: STATES.length - 1,
    });

    for (const item of this.querySelectorAll("[data-view]")) {
      item.addEventListener("click", () => {
        this.setShowRaw(item.dataset.view === "raw");
      });
    }
    this.querySelector("[data-build-debug]").addEventListener("click", () => {
      this.showDebug = !this.showDebug;
      this.renderCommands();
    });
    this.querySelector("[data-build-wrap]").addEventListener("change", (ev) => {
      this.isWrapped = ev.target.checked;
      this.renderCommands();
    });
    this.updateMenu();

    if (this.url) {
      this.pollBuild();
    }
    if (this.notificationsUrl) {
      this.pollNotifications();
    }
  }

  /**
   * Poll the API for the build and update the page, until the build is
   * finished.
   */
  pollBuild() {
    jquery
      .getJSON(this.url, { expand: "commands" })
      .then((build) => {
        this.build = build;
        this.isFinished = ["finished", "cancelled"].includes(build.state.code);

        // This is a mock command used to preview the command output.
        // TODO probably do this in the application instead
        this.addCommand({
          id: 0,
          command: "readthedocs-build --show-config",
          output: JSON.stringify(build.config, null, "  "),
          exit_code: 0,
          run_time: 0,
          is_debug: true,
        });
        for (const command of build.commands) {
          this.addCommand(command);
        }
        this.updateBuild();
        this.renderCommands();
      })
      .always(() => {
        if (this.isFinished) {
          this.querySelector("[data-build-polling]").hidden = true;
          this.selectLineFromHash();
        } else {
          setTimeout(() => {
            this.pollBuild();
            this.pollNotifications();
          }, this.pollInterval);
        }
      });
  }

  /**
   * Poll notifications separately from the build detail endpoint
   *
   * TODO include notifications in the same build detail API request.
   */
  pollNotifications() {
    const params = { state__in: "read,unread" };
    jquery.getJSON(this.notificationsUrl, params).then((data) => {
      if (!data.results) {
        return;
      }
      const container = this.querySelector("[data-build-notifications]");
      container.hidden = data.results.length === 0;
      render(
        repeat(
          data.results,
          (notification) => notification.id,
          (notification) => html`
            <readthedocs-notification
              inverted
              csrf-token=${this.csrfToken}
              .notification=${notification}
            ></readthedocs-notification>
          `,
        ),
        container,
      );
    });
  }

  addCommand(data) {
    const command = this.commands.get(data.id);
    if (command) {
      command.update(data);
    } else {
      this.commands.set(data.id, new BuildCommand(data));
    }
  }

  /** Update the page from the build API response */
  updateBuild() {
    const build = this.build;

    for (const elem of this.querySelectorAll("[data-build-loading]")) {
      elem.classList.remove("loading");
    }
    for (const elem of this.querySelectorAll("[data-build-loaded]")) {
      elem.hidden = false;
    }
    for (const elem of this.querySelectorAll(
      "[data-build-loading-placeholder]",
    )) {
      elem.hidden = true;
    }
    this.querySelector("[data-build-polling]").hidden = this.isFinished;

    const icon = this.querySelector("[data-build-status-icon]");
    if (icon) {
      updateStatusIcon(icon, build);
    }
    this.updateProgress();

    const date = dayjs(build.created);
    const time = this.querySelector("[data-build-date]");
    time.dataset.tooltip = date.format("llll");
    time.textContent = date.fromNow();
    this.querySelector("[data-build-duration]").textContent =
      this.durationDisplay(build.duration);

    const commit = this.querySelector("[data-build-commit]");
    commit.hidden = !build.commit;
    if (build.commit) {
      commit.querySelector("a").href = build.urls.commit;
      commit.querySelector("[data-build-commit-short]").textContent =
        build.commit.substring(0, 8);
    }

    const cancel = this.querySelector("[data-build-cancel]");
    if (cancel) {
      cancel.hidden = this.isFinished;
    }
    // TODO there is more logic on whether a build can retry in the
    // application, but this is not surfaced in the API response.
    const rebuild = this.querySelector("[data-build-rebuild]");
    if (rebuild) {
      rebuild.hidden = !this.isFinished;
    }
    const docs = this.querySelector("[data-build-docs]");
    docs.href = build.urls.documentation;
    docs.classList.toggle("disabled", !(this.isFinished && build.success));

    const error = this.querySelector("[data-build-error]");
    error.hidden = !build.error;
    error.querySelector("p").textContent = build.error;
  }

  updateProgress() {
    const state = this.build.state.code;
    if (this.isFinished) {
      if (state === "cancelled") {
        this.progress.progress("set warning", "Build cancelled");
      } else if (this.build.error || this.build.success === false) {
        // TODO translate this in the application or templates
        this.progress.progress("set error", "Build failed");
      } else {
        // TODO translate this in the application or templates
        this.progress.progress("set success", "Build succeeded");
      }
    } else {
      this.progress.progress("set progress", STATES.indexOf(state));
      this.progress.progress("set label", this.build.state.name);
    }
  }

  durationDisplay(length) {
    // Infer length from build start time while the build is running
    const duration = length
      ? dayjs.duration(length, "seconds")
      : dayjs.duration(dayjs().diff(dayjs(this.build.created)));
    let formatParts = ["s[s]"];
    if (duration.minutes()) {
      formatParts.unshift("m[m]");
    }
    if (duration.hours()) {
      formatParts.unshift("H[h]");
    }
    return duration.format(formatParts.join(" "));
  }

  setShowRaw(showRaw) {
    this.showRaw = showRaw;
    const url = new URL(location);
    if (showRaw) {
      url.searchParams.set("view", "raw");
    } else {
      url.searchParams.delete("view");
    }
    history.replaceState(null, "", url);
    this.updateMenu();
    this.renderCommands();
  }

  updateMenu() {
    for (const item of this.querySelectorAll("[data-view]")) {
      item.classList.toggle(
        "active",
        (item.dataset.view === "raw") === this.showRaw,
      );
    }
    this.querySelector("[data-build-debug]").classList.toggle(
      "active",
      this.showDebug,
    );
  }

  /**
   * Select a command output line, from the line number link or the URL hash
   *
   * The selected line uses the anchor ``12--123``, the command id and the
   * output line number.
   */
  selectLine(command, lineNumber) {
    this.selected = { command: command.id, line: lineNumber };
    if (command.is_debug) {
      this.showDebug = true;
    }
    command.is_expanded = true;
    window.location.hash = `${command.id}--${lineNumber}`;
    this.updateMenu();
    this.renderCommands();

    const elem = this.querySelector("tr.marked");
    elem?.scrollIntoView({
      behavior: "auto",
      block: "center",
      inline: "center",
    });
  }

  selectLineFromHash() {
    const found = window.location.hash.match(/^#(\d+)--(\d+)$/);
    if (!found) {
      return;
    }
    const command = this.commands.get(Number(found[1]));
    const lineNumber = Number(found[2]);
    if (command && lineNumber <= command.output_lines.length) {
      this.selectLine(command, lineNumber);
    }
  }

  renderCommands() {
    const commands = [...this.commands.values()];
    const polling = this.querySelector("[data-build-polling]");
    render(
      html`
        <table
          class="ui small very basic compact inverted selectable command unstackable table ${
            this.isWrapped ? "" : "single line"
          } ${this.showRaw ? "raw" : ""}"
        >
          ${map(commands, (command) => this.renderCommand(command))}
        </table>
      `,
      // Render the table before the polling loader, in the output segment
      polling.parentElement,
      { renderBefore: polling },
    );
  }

  renderCommand(command) {
    const isVisible = !command.is_debug || this.showDebug;
    const isKilled = !command.finished && this.isFinished;
    const toggle = (event) => {
      event.preventDefault();
      command.is_expanded = !command.is_expanded;
      this.renderCommands();
    };
    return html`
      <tbody>
        <tr class="top aligned command" ?hidden=${!isVisible}>
          <td class="collapsing">
            <a
              class="ui icon left floated"
              ?hidden=${this.showRaw}
              @click=${toggle}
            >
              <i
                class="grey fa-solid ${
                  command.is_expanded ? "fa-angle-down" : "fa-angle-right"
                } icon"
              ></i>
            </a>
          </td>
          <td class="command">
            ${
              this.showRaw
                ? html`<code class="ui grey text info"
                    >${command.info_display}</code
                  >`
                : nothing
            }
            <code
              class="ui text ${isKilled ? "red" : command.command_class}"
              @click=${toggle}
              >${command.command}</code
            >
            ${this.showRaw ? nothing : this.renderCommandLabels(command)}
          </td>
        </tr>
      </tbody>
      <tbody ?hidden=${!isVisible || !(command.is_expanded || this.showRaw)}>
        ${map(command.output_lines, (output, index) =>
          this.renderLine(command, output, index + 1),
        )}
      </tbody>
    `;
  }

  renderCommandLabels(command) {
    if (!command.finished) {
      const text = this.isFinished ? this.textKilled : this.textRunning;
      return html`<a class="ui mini inverted label">${text}</a>`;
    }
    return html`
      <a class="ui mini inverted label">${command.run_time}s</a>
      ${
        command.exit_code > 0
          ? html`<a class="ui mini inverted label"
              >${this.textExit}: ${command.exit_code}</a
            >`
          : nothing
      }
    `;
  }

  renderLine(command, output, lineNumber) {
    const isSelected =
      this.selected?.command === command.id &&
      this.selected?.line === lineNumber;
    return html`
      <tr class="top aligned ${isSelected ? "left olive marked" : ""}">
        <td class="collapsing line number">
          <a
            class="ui small grey left floated text"
            href="#${command.id}--${lineNumber}"
            @click=${(event) => {
              event.preventDefault();
              this.selectLine(command, lineNumber);
            }}
          >
            <code>${lineNumber}</code>
          </a>
        </td>
        <td class="stdout">
          <code>${output}</code>
        </td>
      </tr>
    `;
  }
}

customElements.define("readthedocs-build-detail", BuildDetailElement);
