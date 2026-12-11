import jquery from "jquery";

import { LightDOMElement } from "../application/elements";

/**
 * Collapsing header, for project and organization detail pages
 *
 * The header starts collapsed. The ``[data-collapse-toggle]`` element shows or
 * hides the ``[data-collapsible]`` elements.
 */
export class CollapsingHeaderElement extends LightDOMElement {
  connectedCallback() {
    super.connectedCallback();
    this.toggle = this.querySelector("[data-collapse-toggle]");
    this.toggle.addEventListener("click", () => this.toggleCollapsed());
  }

  toggleCollapsed() {
    const collapsible = this.querySelectorAll("[data-collapsible]");
    const collapsed = !collapsible[0]?.hidden;
    for (const elem of collapsible) {
      elem.hidden = collapsed;
    }
    const icon = this.toggle.querySelector(".icon");
    icon.classList.toggle("fa-caret-down", collapsed);
    icon.classList.toggle("fa-caret-up", !collapsed);
  }
}

customElements.define("readthedocs-collapsing-header", CollapsingHeaderElement);

/**
 * Project search in the application header
 *
 * @property {String} url - Project list API URL
 */
export class ProjectSearchElement extends LightDOMElement {
  static properties = {
    url: { type: String },
  };

  connectedCallback() {
    super.connectedCallback();
    const url = new URL(this.url, window.location.origin);
    url.search = "?name={query}";
    jquery(this.querySelector(".ui.search")).search({
      type: "category",
      apiSettings: {
        url: url.href,
        onResponse: (resp) => ({
          results: {
            "category-projects": {
              name: "Projects",
              results: resp.results.map((project) => this.result(project)),
            },
          },
        }),
      },
      minCharacters: 2,
    });
  }

  result(project) {
    let description = project.slug;
    if (project.subproject_of) {
      description = "Subproject of " + project.subproject_of.name;
    } else if (project.translation_of) {
      description =
        project.language.name +
        " translation of " +
        project.translation_of.name;
    }

    // Link on the current dashboard domain, which isn't always the domain
    // from the API (alternative domains, local development ports)
    const url = new URL(
      new URL(project.urls.home).pathname,
      window.location.origin,
    );

    return {
      title: project.name,
      description: description,
      url: url.toString(),
    };
  }
}

customElements.define("readthedocs-project-search", ProjectSearchElement);
