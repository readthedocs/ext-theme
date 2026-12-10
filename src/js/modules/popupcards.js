import jquery from "jquery";
import { html, nothing, render } from "lit";
import { map } from "lit/directives/map.js";
import { unsafeHTML } from "lit/directives/unsafe-html.js";
import DOMPurify from "dompurify";

import { LightDOMElement } from "../application/elements";
import { updateStatusIcon } from "../build/status";

/**
 * Chip with a popup card, see ``includes/elements/chips/base.html``
 *
 * The popup card details are fetched from the API when the popup is first
 * shown. Until then, the card shows a loading state.
 *
 * - ``[data-docs-url]`` links point to the documentation URL from the API,
 *   and ``[data-docs-url-text]`` links show the URL as text too.
 * - ``[data-build-status-icon]`` icons are updated from the build API
 *   response.
 * - ``[data-notifications]`` lists the notification headers, if
 *   ``notifications-url`` is given.
 *
 * @property {String} url - API URL for the popup card details, optional
 * @property {String} notificationsUrl - Notifications API URL, optional
 */
export class PopupcardElement extends LightDOMElement {
  static properties = {
    url: { type: String },
    notificationsUrl: { type: String, attribute: "notifications-url" },
  };

  connectedCallback() {
    super.connectedCallback();
    jquery(this.querySelector(".chip")).popup({
      hoverable: true,
      delay: {
        show: 200,
        hide: 200,
      },
      onShow: () => {
        this.fetch();
      },
    });
  }

  fetch() {
    if (this.request) {
      return;
    }
    if (this.notificationsUrl) {
      jquery
        .getJSON(this.notificationsUrl, { state__in: "read,unread" })
        .then((data) => this.showNotifications(data.results || []))
        .catch((err) => {
          console.debug("Error fetching notifications:", err.responseJSON);
        });
    }
    if (!this.url) {
      // This popupcard is for a local only request, there might not be an API
      // to request from.
      this.request = Promise.resolve();
      this.showData({});
      return;
    }
    this.request = jquery
      .getJSON(this.url)
      .then((data) => this.showData(data))
      .catch((err) => {
        console.debug("Error fetching from API:", err.responseJSON);
        this.request = null;
        this.querySelector(".card").classList.remove("loading");
      });
  }

  showData(data) {
    this.querySelector(".card").classList.remove("loading");
    for (const elem of this.querySelectorAll("[data-loaded]")) {
      elem.hidden = false;
    }
    const url = data.urls?.documentation;
    for (const elem of this.querySelectorAll("[data-docs-url]")) {
      elem.hidden = !url;
      elem.href = url;
      if (elem.hasAttribute("data-docs-url-text")) {
        elem.textContent = url;
      }
    }
    for (const elem of this.querySelectorAll("[data-build-status-icon]")) {
      updateStatusIcon(elem, data);
    }
  }

  showNotifications(notifications) {
    const container = this.querySelector("[data-notifications]");
    if (!container) {
      return;
    }
    render(
      map(notifications, (notification) =>
        notification.message
          ? html`
              <div
                class="ui small notification message ${
                  notification.message.type
                }"
              >
                <div class="header">
                  <i class="fad ${notification.message.icon_classes} icon"></i>
                  <span
                    >${unsafeHTML(
                      DOMPurify.sanitize(notification.message.header),
                    )}</span
                  >
                </div>
              </div>
            `
          : nothing,
      ),
      container,
    );
  }
}

customElements.define("readthedocs-popupcard", PopupcardElement);
