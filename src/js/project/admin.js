import jquery from "jquery";

import { html, nothing, render } from "lit";
import { when } from "lit/directives/when.js";
import { classMap } from "lit/directives/class-map.js";
import { ref, createRef } from "lit/directives/ref.js";
import { map } from "lit/directives/map.js";
import { msg } from "@lit/localize";

import { LightDOMElement } from "../application/elements";

/**
 * Combination field for project repository
 *
 * This element uses progressive enhancement of the existing form fields from
 * Django/Crispy. This web component adds dynamic interaction between the
 * fields and some additional UI elements to help describe what the user is
 * changing about the project.
 *
 * This uses :js:class:`InputFieldElement` and :js:class:`RichSelectFieldElement`
 * to isolate direct DOM manipulation from template driven web component logic.
 *
 * @property {String} label - Combination field label text
 *
 * @property {String} repoValue - Value for the repo field
 * @property {Boolean} repoError - Error state for the repo field
 * @property {String} remoteRepositoryValue - Value for the remote repository field
 * @property {String} remoteRepositoryUrl - URL for the remote repository field
 * @property {Boolean} remoteRepositoryError - Error state for the remote repository field
 *
 * @property {Boolean} useManual - Switch field to use manual repository URL
 * @property {String} previousChoice - Store previous value for remote repository
 *
 * @property {Boolean} dontSync - Don't update the repo field, project is flagged with DONT_SYNC_REMOTE_REPO
 * @property {String} showConnectedServiceWarning - Show a warning about missing connected services?
 * @property {String} showManualUrlWarning - Show a warning about switching to manual URL?
 * @property {String} urlDocsManual - URL for manual warning
 * @property {String} urlConnectedServices - URL for connected services warning
 */
export class ProjectRepositoryMultifieldElement extends LightDOMElement {
  static properties = {
    label: { type: String },

    repoValue: { type: String },
    repoError: { state: true },
    remoteRepositoryValue: { type: String },
    remoteRepositoryUrl: { type: String },
    remoteRepositoryError: { state: true },

    useManual: { state: true },
    previousChoice: { state: true },

    dontSync: {
      type: Boolean,
      attribute: "dont-sync",
    },
    showConnectedServiceWarning: {
      type: Boolean,
      attribute: "show-connected-service-warning",
    },
    showManualUrlWarning: {
      type: Boolean,
      attribute: "show-manual-url-warning",
    },
    urlConnectedServices: {
      type: String,
      attribute: "url-connected-services",
    },
    urlDocsManual: {
      type: String,
      attribute: "url-docs-manual",
    },
  };

  /** @attr {Ref} refRemoteRepository - Reference to the field web component for
   * remote repository field */
  refRemoteRepository = createRef();
  /** @attr {Ref} refRepo - Reference to the field web component for repo field */
  refRepo = createRef();

  constructor() {
    super();
    this.remoteRepositoryValue = "";
    this.useManual = true;
  }

  /**
   * Pick up elements for enhancement
   *
   * This is like fake slotting, something we can't use because we're not using
   * shadow DOM. The targeted elements are used in :js:class:`render`, which is
   * how these elements are moved into this light DOM.
   *
   * Children are manipulated slightly, we don't use all the child elements and
   * work with the output DOM that Crispy gives for now.
   */
  connectedCallback() {
    super.connectedCallback();
    this.slotRemoteRepository = Array.from(
      this.querySelector("#div_id_remote_repository").children,
    );
    this.slotRepo = Array.from(this.querySelector("#div_id_repo").children);

    // Mimic shadow DOM default slot behavior. All children are moved into a
    // disconnected element, so after slotted children are placed in the DOM the
    // leftover element aren't displayed.
    this.slotDefault = document.createElement("div");
    this.slotDefault.replaceChildren(...this.children);
  }

  listenerRemoteRepository(event) {
    if (
      event.type == "change" &&
      event.target === this.refRemoteRepository.value
    ) {
      this.remoteRepositoryValue = event.target.value;
      this.remoteRepositoryUrl = event.target.description;
      this.remoteRepositoryError = event.target.hasError;
    }
  }

  listenerRepo(event) {
    if (event.type == "change" && event.target === this.refRepo.value) {
      this.repoValue = event.target.value;
      this.repoError = event.target.hasError;
    }
  }

  toggleManual(event) {
    this.useManual = Boolean(event.target.checked);
    this.showManualUrlWarning = this.useManual;
  }

  render() {
    const classesRemoteRepositoryField = {
      disabled: this.useManual,
      error: Boolean(this.remoteRepositoryError),
    };
    const classesRepoField = {
      disabled: !this.useManual,
      error: Boolean(this.repoError),
    };

    return html`
      <div class="ui required field">
        <label> ${this.label} </label>

        <div class="ui field segment">
          <readthedocs-richselect-field
            .value="${this.remoteRepositoryValue}"
            .disabled="${this.useManual}"
            @change="${this.listenerRemoteRepository}"
            ${ref(this.refRemoteRepository)}
          >
            ${when(
              this.showConnectedServiceWarning && !this.useManual,
              () => html`
                <div class="ui message">
                  <div class="header">
                    <i class="fas fa-circle-info icon"></i>
                    ${msg(
                      `No connected services are configured for your account`,
                    )}
                  </div>
                  ${msg(
                    html`You must
                      <a href="${this.urlConnectedServices}"
                        >add a connected service</a
                      >
                      in order to modify a project's connected repository.`,
                  )}
                </div>
              `,
            )}
            <div
              class="ui basic fitted segment ${classMap(
                classesRemoteRepositoryField,
              )} field"
            >
              ${this.slotRemoteRepository}

              <div class="ui divider"></div>
            </div>
          </readthedocs-richselect-field>

          <div class="ui basic fitted segment field">
            <div class="ui checkbox">
              <input
                type="checkbox"
                ?checked="${this.useManual}"
                @change="${this.toggleManual}"
              />
              <label> Use manually configured repository URL </label>
            </div>
          </div>

          <readthedocs-input-field
            .value="${this.repoValue}"
            .disabled="${!this.useManual}"
            @change="${this.listenerRepo}"
            ${ref(this.refRepo)}
          >
            ${when(
              this.showManualUrlWarning,
              () => html`
                <div class="ui message">
                  <div class="header">
                    <i class="fas fa-circle-info icon"></i>
                    ${msg(`Additional setup steps are required`)}
                  </div>
                  ${msg(html`
                    To learn how to set up a project with a manually configured
                    repository URL,
                    <a href="${this.urlDocsManual}" target="_blank">
                      see our guide on configuring manual Git integrations </a
                    >.
                  `)}
                </div>
              `,
            )}
            <div class="ui ${classMap(classesRepoField)} last field">
              ${this.slotRepo}
            </div>
          </readthedocs-input-field>
        </div>
      </div>
    `;
  }

  willUpdate(changed) {
    if (changed.has("remoteRepositoryValue")) {
      if (this.remoteRepositoryValue !== "" && !changed.has("useManual")) {
        this.useManual = false;
        // Project is flagged to not sync the repo field, we'll do the same in
        // our UX in this form for now.
        if (!this.dontSync) {
          this.repoValue = this.remoteRepositoryUrl;
        }
        // Reset errors on the repo field
        if (this.repoError) {
          this.repoError = false;
          this.refRepo.value.clearErrors();
        }
      }
    } else if (changed.has("useManual")) {
      // Store default so we can restore it if the user unchecks useManual
      if (this.useManual) {
        this.previousChoice = this.remoteRepositoryValue;
        this.remoteRepositoryValue = "";
      } else {
        this.remoteRepositoryValue = this.previousChoice;
      }
    }
  }
}
customElements.define(
  "readthedocs-project-repository-multifield",
  ProjectRepositoryMultifieldElement,
);

/**
 * Project automation rule form
 *
 * The custom match pattern field is only enabled for custom matches, and the
 * ``[data-match]`` message for the predefined match is shown.
 */
export class AutomationRuleFormElement extends LightDOMElement {
  connectedCallback() {
    super.connectedCallback();
    this.predefined = this.querySelector(
      "[name=version_predefined_match_pattern]",
    );
    this.predefined.addEventListener("change", () => this.update());
    this.update();
  }

  update() {
    const value = this.predefined.value;
    this.querySelector("[name=version_match_pattern]").disabled =
      value !== "custom-match";
    const messages = this.querySelectorAll("[data-match]");
    for (const message of messages) {
      message.hidden = message.dataset.match !== value;
    }
    // Form messages are only shown with the ``visible`` class
    this.querySelector(".message").classList.toggle(
      "visible",
      [...messages].some((message) => !message.hidden),
    );
  }
}

customElements.define(
  "readthedocs-automation-rule-form",
  AutomationRuleFormElement,
);

/**
 * Project redirect form
 *
 * Shows an example of the redirect, and enables the URL fields used by the
 * selected redirect type.
 */
export class RedirectFormElement extends LightDOMElement {
  connectedCallback() {
    super.connectedCallback();
    this.type = this.querySelector("[name=redirect_type]");
    this.fromUrl = this.querySelector("[name=from_url]");
    this.toUrl = this.querySelector("[name=to_url]");
    for (const field of [this.type, this.fromUrl, this.toUrl]) {
      field.addEventListener("change", () => this.update());
      field.addEventListener("input", () => this.update());
    }
    this.update();
  }

  update() {
    const type = this.type.value;
    const lang = html`/<span class="ui violet text">$lang</span>`;
    const version = html`/<span class="ui violet text">$version</span>`;
    const file = html`/**/<span class="ui violet text">$file</span>`;
    const fromUrl = this.fromUrl.value;
    const toUrl = this.toUrl.value;

    const examples = {
      prefix: [html`${fromUrl}faq.html`, html`${lang}${version}/faq.html`],
      page: [
        html`${lang}${version}/${fromUrl.replace(/^\/+/, "")}`,
        html`${lang}${version}/${toUrl.replace(/^\/+/, "")}`,
      ],
      exact: [html`${fromUrl}`, html`${toUrl}`],
      clean_url_to_html: [html`${file}/`, html`${file}.html`],
      html_to_clean_url: [html`${file}.html`, html`${file}/`],
    };
    const example = examples[type];

    const segment = this.querySelector("[data-redirect-example]");
    segment.classList.toggle("disabled", !example);
    segment.firstElementChild.hidden = !example;
    this.fromUrl.disabled = !["prefix", "page", "exact"].includes(type);
    this.toUrl.disabled = !["page", "exact"].includes(type);
    if (example) {
      render(example[0], this.querySelector("[data-redirect-from]"));
      render(example[1], this.querySelector("[data-redirect-to]"));
    }
  }
}

customElements.define("readthedocs-redirect-form", RedirectFormElement);

/**
 * Project sharing form
 *
 * The password field is only shown for password access, and the versions
 * field when the share doesn't allow all versions.
 */
export class TemporaryAccessFormElement extends LightDOMElement {
  connectedCallback() {
    super.connectedCallback();
    this.accessType = this.querySelector("[name=access_type]");
    this.allowAll = this.querySelector("[name=allow_all]");
    this.accessType.addEventListener("change", () => this.update());
    this.allowAll.addEventListener("change", () => this.update());
    this.update();
  }

  update() {
    this.querySelector("[data-field=password]").hidden =
      this.accessType.value !== "password";
    this.querySelector("[data-field=versions]").hidden = this.allowAll.checked;
  }
}

customElements.define(
  "readthedocs-temporary-access-form",
  TemporaryAccessFormElement,
);

/**
 * Project token form
 *
 * The expiration date is only used with a custom expiration.
 */
export class TokenFormElement extends LightDOMElement {
  connectedCallback() {
    super.connectedCallback();
    this.expiresIn = this.querySelector("[name=expires_in]");
    this.expiresIn.addEventListener("change", () => this.update());
    this.update();
  }

  update() {
    this.querySelector("[name=expiration_date]").disabled =
      this.expiresIn.value !== "custom";
  }
}

customElements.define("readthedocs-token-form", TokenFormElement);

/**
 * Chart for search and traffic analytics
 *
 * The chart configuration is loaded from an ``application/json`` script
 * element, so that data, labels, and localized strings can be handled from
 * the templates. Chart.js is large, so it is loaded asynchronously.
 */
export class ChartElement extends LightDOMElement {
  connectedCallback() {
    super.connectedCallback();
    const config = JSON.parse(
      this.querySelector("script[type='application/json']").textContent,
    );
    for (const dataset of config.data.datasets) {
      dataset.backgroundColor = "rgb(65, 131, 196, 0.8)";
      dataset.borderColor = "rgb(65, 131, 196, 1)";
      dataset.pointBorderColor = "rgb(65, 131, 196, 1)";
      dataset.borderWidth = 2;
    }
    import(
      /* webpackChunkName: "chartjs" */
      "chart.js"
    ).then(({ default: chartjs }) => {
      new chartjs(this.querySelector("canvas"), config);
      this.classList.remove("loading");
    });
  }
}

customElements.define("readthedocs-chart", ChartElement);
