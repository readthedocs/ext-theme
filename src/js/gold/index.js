import { loadStripe } from "@stripe/stripe-js/dist/pure.esm.js";

import { LightDOMElement } from "../application/elements";

/**
 * Gold membership checkout
 *
 * The form isn't submitted, this posts to an internal URL to create the Stripe
 * checkout session and then redirects the user to Stripe Checkout.
 *
 * @property {String} stripeKey - Stripe publishable key
 * @property {String} checkoutSessionUrl - URL to create the checkout session
 * @property {String} csrfToken - CSRF token for the POST request
 */
export class GoldCheckoutElement extends LightDOMElement {
  static properties = {
    stripeKey: { type: String, attribute: "stripe-key" },
    checkoutSessionUrl: { type: String, attribute: "checkout-session-url" },
    csrfToken: { type: String, attribute: "csrf-token" },
  };

  connectedCallback() {
    super.connectedCallback();
    this.form = this.querySelector(".ui.form");
    this.querySelector("[type=submit]").addEventListener("click", () =>
      this.createCheckoutSession(),
    );
    this.initializeStripe();
  }

  /**
   * Load Stripe JS client dynamically
   *
   * The package installed through NPM is just a wrapper for the Stripe hosted
   * JS, which is required for PCI compliance. The form element will appear
   * disabled while the library is loading.
   */
  initializeStripe() {
    return loadStripe(this.stripeKey).then((stripe) => {
      this.stripe = stripe;
      this.form.classList.remove("loading");
    });
  }

  createCheckoutSession() {
    this.form.classList.add("loading");

    fetch(this.checkoutSessionUrl, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": this.csrfToken,
      },
      body: JSON.stringify({
        priceId: this.querySelector("[name=level]").value,
      }),
    })
      .then((result) => {
        this.form.classList.remove("loading");
        result.json().then((data) => {
          this.stripe.redirectToCheckout({ sessionId: data.session_id });
        });
      })
      .catch(() => {
        this.form.classList.remove("loading");
      });
  }
}

customElements.define("readthedocs-gold-checkout", GoldCheckoutElement);
