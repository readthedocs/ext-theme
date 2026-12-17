import jquery from "jquery";
import { html, render } from "lit";
import { map } from "lit/directives/map.js";
import { when } from "lit/directives/when.js";
import { classMap } from "lit/directives/class-map.js";

import * as admin from "./admin";
import * as create from "./create";

import { LightDOMElement } from "../application/elements";

export { admin, create };

/**
 * Version search, for activating a version from the version create form
 *
 * @property {String} url - Version list API URL
 * @property {String} noResults - Message shown when there are no results
 */
export class VersionSearchElement extends LightDOMElement {
  static properties = {
    url: { type: String },
    noResults: { type: String, attribute: "no-results" },
  };

  connectedCallback() {
    super.connectedCallback();
    jquery(this.querySelector(".ui.search")).search(this.searchConfig());
  }

  searchConfig() {
    const maxResults = 100;
    // String interpolation over URLSearchParams here as FUI uses basic string
    // replacement for `{query}`, but this is encoded for URLSearchParams.
    const url = this.url + `?limit=${maxResults}&verbose_name={query}`;
    return {
      apiSettings: {
        url: url,
      },
      error: { noResults: this.noResults },
      fullTextSearch: true,
      maxResults: maxResults,
      onSelect: (result, response) => {
        window.location.href = result.urls.dashboard.edit;
      },
      selector: {
        // Required because this uses ``.ui.text`` instead of ``.ui.prompt``
        // because prompt uses a rounded input style
        prompt: ".ui.text",
        // Required as ``.title`` is a complex element in our use, not a simple
        // string like normal. The inner ``.title .text`` sets the field result
        // to just the string value.
        title: ".title .text",
      },
      // Show results immediately on focus
      minCharacters: 0,
      searchOnFocus: true,
      // Use custom template for rich result display
      type: "versions",
      templates: {
        versions: (response) => {
          // FUI search templates return HTML, so this renders to a temporary
          // element and returns its HTML.
          const container = document.createElement("div");
          const results = html`
            <div class="results">
              ${map(
                response.results,
                (version) => html`
                  <a class="result">
                    <div class="image"></div>
                    <div class="content">
                      <div class="title">
                        <span class="text">${version.verbose_name}</span>
                        <i
                          class="fas ${classMap({
                            "fa-code-branch": version.type === "branch",
                            "fa-tag": version.type === "tag",
                          })} small icon"
                        ></i>
                        ${when(
                          version.active,
                          () => html`
                            <span class="ui horizontal label">
                              <i class="fas fa-check icon"></i>
                              Active
                            </span>
                          `,
                        )}
                      </div>
                      <div class="description">
                        <code>${version.identifier}</code>
                      </div>
                    </div>
                  </a>
                `,
              )}
            </div>
          `;

          // Lit renders on an element, but FUI search templates expect HTML return
          render(results, container);
          const htmlResults = container.innerHTML;
          container.remove();
          return htmlResults;
        },
      },
    };
  }
}

customElements.define("readthedocs-version-search", VersionSearchElement);

/**
 * Dismissable announcement card
 *
 * The card is hidden by default, and is shown unless it was dismissed before.
 *
 * @property {String} key - Key to remember the dismissal in local storage
 */
export class AnnouncementElement extends LightDOMElement {
  static properties = {
    key: { type: String },
  };

  get storageKey() {
    return `announcements.${this.key}`;
  }

  connectedCallback() {
    super.connectedCallback();
    const card = this.querySelector(".card");
    card.hidden = Boolean(localStorage.getItem(this.storageKey));
    this.querySelector(".close.icon").addEventListener("click", () => {
      card.hidden = true;
      localStorage.setItem(this.storageKey, true);
    });
  }
}

customElements.define("readthedocs-announcement", AnnouncementElement);
