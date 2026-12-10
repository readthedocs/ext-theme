import jquery from "jquery";
import clipboard from "clipboard";
import * as Sentry from "@sentry/browser";

import { add_click_actions } from "./actions";
import * as plugins from "./plugins";

// Web components, these are defined on import
import "../account";
import "../build";
import "../gold";
import "../modules";
import "../organization";
import "../project";
import "../profile";

/**
 * This is the main entry point for the front end code and is used to set up and
 * instantiate Webpack and SemanticUI. Web components are defined when their
 * modules are imported. The main entry point is :meth:`Application.run`.
 */
export class Application {
  constructor(config) {
    this.config = config;
  }

  /**
   * This is the first method to be executed after instantiation. It handles
   * all of the set up and instantiation.
   *
   * - :meth:`Application.load_config` loads the site configuration
   * - :meth:`Application.configure_plugins` loads plugins
   * - :func:`~application.actions.add_click_actions` handles common clicks
   * - :meth:`Application.add_jquery_plugins` sets up jQuery plugins on some elements
   */
  run() {
    this.load_config();
    this.configure_plugins();
    add_click_actions();
    this.add_jquery_plugins();
  }

  /**
   * Load site configuration from a special ``application/json`` script element.
   * This configures paths for Webpack async imports, console debugging.
   *
   * .. seealso::
   *     Convention on :ref:`js-json-config`
   */
  load_config() {
    if (this.config === undefined) {
      console.debug("Loading site front end configuration from script tag");
      const site_config_src = jquery("script#site-config").text() || "{}";
      this.config = JSON.parse(site_config_src);
    }
    if (this.config?.webpack_public_path) {
      __webpack_public_path__ = this.config.webpack_public_path;
      globalThis.__webpack_public_path__ = this.config.webpack_public_path;
    }
    // Null route debug logging, don't do output anything that was debug
    if (!this.config?.debug) {
      console.debug = () => {};
    }
    // Load Sentry
    if (this.config?.sentry?.dsn) {
      Sentry.init({
        dsn: this.config.sentry.dsn,
        environment: this.config.sentry?.environment,
        integrations: [],
      });
    }

    return this.config;
  }

  /**
   * Add jQuery plugins so that HTML and JS can use these plugins. This is
   * mainly just the various import logic and configuration, not where we would
   * run something like ``$('.ui.modal').modal()``.
   */
  configure_plugins() {
    plugins.configure_jquery_plugins();
  }

  /**
   * Set up SUI jQuery plugins on elements. Elements that need specific plugin
   * configuration set it in templates with a ``data-semanticui-<module>``
   * attribute, see :func:`~application.plugins.configure_semanticui_elements`.
   * This should be the standard way to attach a jQuery plugin to an element.
   *
   * We don't do generic targeting of elements when setting up jQuery plugins as
   * there are a number of places where an element needs to be initialized with
   * specific plugin configuration. It's easiest to define in HTML what plugin
   * and plugin configuration the element needs.
   *
   * .. warning::
   *     Generic targeting use should be avoided and it's use deprecated.
   */
  add_jquery_plugins() {
    plugins.configure_semanticui_elements();

    jquery(".ui.progress:not([data-semanticui-progress])").progress();
    jquery(".ui.accordion:not([data-semanticui-accordion])").accordion();
    jquery(".ui.dropdown:not([data-semanticui-dropdown])").dropdown({
      placeholder: "",
    });
    // Automatically convert ``<select>`` in a nested dropdown element. This is
    // used with Crispy form fields and other Django form fields mostly.
    jquery(".ui.dropdown[data-semanticui-dropdown] > select").dropdown({
      placeholder: "",
    });

    // Enable popup functionality with a broad CSS selector here because
    // `data-content` is very basic usage of a popup. Anything more complicated
    // should use a `data-semanticui-popup` attribute.
    jquery("[data-content]:not([data-semanticui-popup])").popup({
      position: "top center",
      delay: {
        show: 500,
      },
      variation: "small",
    });
    jquery(".ui.menu > .item[data-tab]").tab();

    /* Initialize clipboard.js using a few selectors that we are using. The
     * library uses some builtin/hardcoded selectors. */
    var clipboard_global = new clipboard(
      "[data-clipboard-text], [data-clipboard-target]",
    );
    // Provide the user with some visual feedback using FUI popups
    jquery("[data-clipboard-text], [data-clipboard-target]").popup({
      on: "click",
      hoverable: false,
      content: "Copied!",
    });

    // Plausible. Only logged in users are tracked, the flag is set by the
    // ``settings_dashboard`` template tag.
    if (this.config.analytics_enabled) {
      jquery("[data-analytics], [data-analytics-events]").plausible(
        this.config.production_domain,
        this.config.debug,
      );
    }
  }
}
