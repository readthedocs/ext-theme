import jquery from "jquery";
import { msg } from "@lit/localize";

import { LightDOMElement } from "../application/elements";

/**
 * Login methods, for the login, signup, and account connection views
 *
 * With ``remember``, clicking a ``[data-save-login-method]`` element saves the
 * login method in a cookie, and ``[data-last-used]`` elements matching the
 * last login method show a "Last used" popup. The ``data-semanticui-tabs``
 * menu opens on the last used tab.
 *
 * .. code:: html
 *
 *     <readthedocs-login-methods last-method="email" remember>
 *       <button data-last-used="email" data-save-login-method="email">
 *         Log in
 *       </button>
 *     </readthedocs-login-methods>
 *
 * @property {String} lastMethod - Last login method, from the view
 * @property {String} lastTab - Last login tab, from the view
 * @property {Boolean} remember - Save the login method and show popups
 */
export class LoginMethodsElement extends LightDOMElement {
  static properties = {
    lastMethod: { type: String, attribute: "last-method" },
    lastTab: { type: String, attribute: "last-tab" },
    remember: { type: Boolean },
  };

  connectedCallback() {
    super.connectedCallback();
    if (!this.remember) {
      return;
    }

    // Set up tabs first, the popups are positioned on the active tab
    jquery(this.querySelectorAll("[data-semanticui-tabs] > .item")).tab({
      autoTabActivation: this.lastTab,
    });

    this.addEventListener("click", (event) => {
      const elem = event.target.closest("[data-save-login-method]");
      if (elem) {
        this.saveLoginMethod(elem.dataset.saveLoginMethod);
      }
    });

    const popups = [...this.querySelectorAll("[data-last-used]")].filter(
      (elem) => elem.dataset.lastUsed.split(" ").includes(this.lastMethod),
    );
    for (const elem of popups) {
      jquery(elem).popup({
        content: msg("Last used"),
        position: elem.dataset.lastUsedPosition || "top center",
        variation: "mini teal",
        closable: true,
        preserve: true,
        on: "manual",
      });
    }

    // Popups inside the GitHub modal can only be shown once it is visible
    const modal = this.querySelector("[data-modal-id=github-providers]");
    const isInModal = (elem) => modal?.contains(elem);
    jquery(popups.filter((elem) => !isInModal(elem))).popup("show");
    if (modal) {
      jquery(modal).modal({
        onVisible: () => jquery(popups.filter(isInModal)).popup("show"),
      });
    }
  }

  saveLoginMethod(method) {
    console.debug("Saving last login method:", method);
    let cookie = `last-login-method=${method}`;
    if (window.isSecureContext) {
      cookie = cookie + `; Secure`;
    }
    document.cookie = cookie;
  }
}

customElements.define("readthedocs-login-methods", LoginMethodsElement);
