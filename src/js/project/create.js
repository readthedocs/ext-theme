import jquery from "jquery";
import { html, nothing, render } from "lit";
import { map } from "lit/directives/map.js";
import { msg } from "@lit/localize";

import * as tasks from "../tasks";
import { LightDOMElement } from "../application/elements";

/**
 * Project creation from a remote repository
 *
 * Wraps ``projects/partials/project_create_automatic.html``. The user searches
 * for a remote repository, and the selected repository is shown in a card that
 * explains whether the repository can be used.
 *
 * In the card, ``[data-repo]`` elements show a field of the selected
 * repository, ``[data-if]`` elements are only shown when the condition named
 * in :meth:`conditions` is true, and the form inputs are filled in from the
 * repository.
 *
 * @property {String} remoteRepositoriesUrl - Remote repository list API URL
 * @property {String} syncUrl - URL to resync remote repositories
 * @property {String} csrfToken - CSRF token for the resync request
 * @property {Boolean} allowPrivateRepos - Can private repositories be used?
 */
export class ProjectCreateElement extends LightDOMElement {
  static properties = {
    remoteRepositoriesUrl: {
      type: String,
      attribute: "remote-repositories-url",
    },
    syncUrl: { type: String, attribute: "sync-url" },
    csrfToken: { type: String, attribute: "csrf-token" },
    allowPrivateRepos: { type: Boolean, attribute: "allow-private-repos" },
  };

  connectedCallback() {
    super.connectedCallback();
    this.search = this.querySelector(".ui.search");
    // The modal is moved out of this element when it is set up
    this.modal = this.querySelector(".ui.modal");
    this.syncButton = this.modal.querySelector("[data-sync]");

    this.setUpSearch();
    jquery(this.modal).modal({
      // Link users in support directly to this modal with a ``#repair`` hash
      autoShow: window.location.hash === "#repair",
      centered: false,
    });
    this.querySelector("[data-repair]").addEventListener("click", () => {
      jquery(this.search).popup("hide");
      jquery(this.modal).modal("show");
    });
    this.syncButton.addEventListener("click", () => this.syncRepositories());
  }

  setUpSearch() {
    // Show a popup to repair the listing when there are no results, or the
    // user tried searching multiple times unsuccessfully.
    let attemptsRemaining = 3;
    jquery(this.search).popup({
      on: "manual",
      position: "top right",
      hoverable: true,
      closable: true,
      preserve: true,
      onHidden: () => {
        // If the user did something to hide the popup, like click outside the
        // popup, reset the attempts so that the popup can show again.
        attemptsRemaining = 3;
      },
      // Add a long delay so that hover doesn't accidentally dismiss the popup
      delay: {
        hide: 5000,
      },
    });

    jquery(this.search).search({
      type: "repositories",
      templates: {
        repositories: (response) => this.renderResults(response.results),
      },
      error: {
        noResultsHeader: "No matching repositories found",
      },
      apiSettings: {
        url: this.remoteRepositoriesUrl + "?full_name={query}&ordering=import",
      },
      selector: {
        // Required because the default of ``prompt`` is a rounded input
        prompt: ".ui.text",
        // Required as we use `.title` to style a complex result title. SUI uses
        // the `text()` of this element to look up the result
        title: ".title .text",
      },
      fullTextSearch: true,
      onSelect: (result) => this.select(result),
      onResults: (response) => {
        if ((response && response.count == 0) || attemptsRemaining <= 0) {
          jquery(this.search).popup("show");
        }
        attemptsRemaining--;
      },
    });
    this.setLoading(false);
  }

  /**
   * Render search results to HTML, FUI search templates return HTML
   */
  renderResults(repositories) {
    const container = document.createElement("div");
    render(
      html`
        <div class="results">
          ${map(
            repositories,
            (repo) => html`
              <a class="result">
                <div class="image">
                  <img src=${repo.avatar_url} />
                </div>
                <div class="content">
                  <div class="title">
                    <span class="text">${repo.full_name}</span>
                    ${
                      repo.private
                        ? html`<i
                            class="fa-duotone fa-eye-slash small icon"
                            title=${msg("Repository is private")}
                          ></i>`
                        : nothing
                    }
                    ${
                      repo.admin
                        ? html`<i
                            class="fa-duotone fa-magic small icon"
                            title=${msg(
                              "Repository can be automatically configured",
                            )}
                          ></i>`
                        : nothing
                    }
                    ${
                      repo.projects.length > 0
                        ? html`<i
                            class="fa-duotone fa-download small icon"
                            title=${msg("Repository is already configured")}
                          ></i>`
                        : nothing
                    }
                  </div>
                  <div class="description">
                    <span>${repo.clone_url}</span>
                  </div>
                </div>
              </a>
            `,
          )}
        </div>
      `,
      container,
    );
    return container.innerHTML;
  }

  conditions(repo) {
    const supported = !repo.private || this.allowPrivateRepos;
    return {
      public: !repo.private,
      private: repo.private,
      supported: supported,
      unsupported: !supported,
      admin: repo.admin,
      "not-admin": !repo.admin,
      "has-project": repo.projects.length > 0,
      importable: repo.admin && supported,
    };
  }

  select(repo) {
    const conditions = this.conditions(repo);
    const card = this.querySelector("[data-selected]");

    this.querySelector("[data-placeholder]").hidden = true;
    card.hidden = false;

    card.querySelector("[data-repo=avatar_url]").src = repo.avatar_url;
    for (const field of ["full_name", "clone_url"]) {
      card.querySelector(`[data-repo=${field}]`).textContent = repo[field];
    }
    for (const elem of card.querySelectorAll("[data-if]")) {
      elem.hidden = !conditions[elem.dataset.if];
    }
    card.querySelector(".fa-eye").classList.toggle("slash", repo.private);
    card
      .querySelector("[data-if=private]")
      .classList.toggle("red", conditions.unsupported);
    card.querySelector(".fa-magic").classList.toggle("red", !repo.admin);
    card
      .querySelector("[type=submit]")
      .classList.toggle("disabled", !conditions.importable);

    const fields = {
      name: repo.name,
      repo: repo.clone_url,
      repo_type: repo.vcs,
      project_url: repo.html_url,
      remote_repository: repo.pk,
    };
    for (const [name, value] of Object.entries(fields)) {
      card.querySelector(`input[name=${name}]`).value = value;
    }

    render(
      map(
        repo.projects,
        (project) => html`
          <a
            class="ui basic image label"
            href=${project.urls.home}
            target="_blank"
          >
            ${repo.avatar_url ? html`<img src=${repo.avatar_url} />` : nothing}
            <span>${project.name}</span>
          </a>
        `,
      ),
      card.querySelector("[data-repo=projects]"),
    );
  }

  setLoading(loading) {
    this.search.classList.toggle("disabled", loading);
    this.search.classList.toggle("loading", loading);
  }

  /**
   * Resync remote repositories, the search is disabled while this is running
   */
  syncRepositories() {
    const button = this.syncButton;
    const icon = button.querySelector(".icon");
    button.classList.remove("positive");
    button.classList.add("disabled", "loading");
    icon.classList.replace("fa-check", "fa-refresh");
    this.setLoading(true);

    return tasks
      .trigger_task({ url: this.syncUrl, token: this.csrfToken })
      .fail((error) => {
        console.error("Error syncing remote repositories:", error.message);
        this.querySelector("[data-sync-error]").hidden = false;
      })
      .always(() => {
        this.setLoading(false);
        button.classList.remove("disabled", "loading");
        button.classList.add("positive");
        icon.classList.replace("fa-refresh", "fa-check");
      });
  }
}

customElements.define("readthedocs-project-create", ProjectCreateElement);
