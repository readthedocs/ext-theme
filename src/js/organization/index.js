import { LightDOMElement } from "../application/elements";

/**
 * Organization authorization settings form
 *
 * Shows the domain field for the email provider, and warns when the provider
 * is changed.
 */
export class OrganizationAuthorizationFormElement extends LightDOMElement {
  connectedCallback() {
    super.connectedCallback();
    this.provider = this.querySelector("[name=provider]");
    this.providerOriginal = this.provider.value;
    this.provider.addEventListener("change", () => this.update());
    this.update();
  }

  update() {
    const changed = this.provider.value !== this.providerOriginal;
    this.querySelector("form").classList.toggle("warning", changed);
    this.querySelector(".warning.message").hidden = !changed;
    this.querySelector("[data-field=domain]").hidden =
      this.provider.value !== "email";
  }
}

customElements.define(
  "readthedocs-organization-authorization-form",
  OrganizationAuthorizationFormElement,
);

/**
 * Organization creation form
 *
 * Fills in the slug from the name, and shows an example project URL.
 */
export class OrganizationCreateFormElement extends LightDOMElement {
  connectedCallback() {
    super.connectedCallback();
    this.name = this.querySelector("[name=name]");
    this.slug = this.querySelector("[name=slug]");
    this.name.addEventListener("input", () => {
      this.slug.value = this.slugify(this.name.value);
      this.update();
    });
    this.slug.addEventListener("input", () => this.update());
    this.update();
  }

  update() {
    const slug = this.slug.value || "organization";
    this.querySelector("[data-example-url]").textContent =
      "https://" + slug + "-project.readthedocs-hosted.com";
  }

  slugify(val) {
    return (
      val
        .toLowerCase()
        .trim()
        // Replace spaces, non-word chars, underscores and dashes with a single '-'
        // Copied from Django, which is what we are using under the hood
        // https://github.com/django/django/blob/1e9db35/django/utils/text.py#L469-L470
        .replace(/[^\w\s-_]+/g, "-")
        .replace(/[-\s]+/g, "-")
        // And then also replicate our dns_safe slugging from
        // :py:method:`readthedocs.core.utils.sluggify`
        .replace(/[\-\_]+/g, "-")
        .replace(/^\-+/, "")
        .replace(/\-+$/, "")
    );
  }
}

customElements.define(
  "readthedocs-organization-create-form",
  OrganizationCreateFormElement,
);
