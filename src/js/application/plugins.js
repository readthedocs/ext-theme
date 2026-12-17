import jquery from "jquery";

// TODO this is only really needed while testing, it could be behind a
// conditional
import "./globals";

import Plausible from "plausible-tracker";

// Required for FUI tab module
import * as jqueryAddress from "jquery-address";

/* CommonJS require instead of import syntax on purpose */
import * as fomanticVisibility from "fomantic-ui-less/definitions/behaviors/visibility.js";
import * as fomaticForm from "fomantic-ui-less/definitions/behaviors/form.js";
import * as fomaticState from "fomantic-ui-less/definitions/behaviors/state.js";
import * as fomaticAPI from "fomantic-ui-less/definitions/behaviors/api.js";
import * as fomaticTransition from "fomantic-ui-less/definitions/modules/transition.js";
import * as fomaticTab from "fomantic-ui-less/definitions/modules/tab.js";
import * as fomaticDropdown from "fomantic-ui-less/definitions/modules/dropdown.js";
import * as fomaticModal from "fomantic-ui-less/definitions/modules/modal.js";
import * as fomaticSearch from "fomantic-ui-less/definitions/modules/search.js";
import * as fomaticSticky from "fomantic-ui-less/definitions/modules/sticky.js";
import * as fomaticShape from "fomantic-ui-less/definitions/modules/shape.js";
import * as fomaticAccordian from "fomantic-ui-less/definitions/modules/accordion.js";
import * as fomaticSidebar from "fomantic-ui-less/definitions/modules/sidebar.js";
import * as fomaticDimmer from "fomantic-ui-less/definitions/modules/dimmer.js";
import * as fomaticCheckbox from "fomantic-ui-less/definitions/modules/checkbox.js";
import * as fomaticSlider from "fomantic-ui-less/definitions/modules/slider.js";
import * as fomaticPopup from "fomantic-ui-less/definitions/modules/popup.js";
import * as fomaticEmbed from "fomantic-ui-less/definitions/modules/embed.js";
import * as fomaticProgress from "fomantic-ui-less/definitions/modules/progress.js";
import * as fomaticToast from "fomantic-ui-less/definitions/modules/toast.js";
import * as fomaticSite from "fomantic-ui-less/definitions/globals/site.js";

/**
 * Set up jQuery plugins. SemanticUI jQuery plugins are brought in piecemeal,
 * through separate dependencies. This allows for a smaller footprint.
 */
export function configure_jquery_plugins() {
  jquery.fn.site("normalize");
  jquery.fn.tabs = jquery_tabmenu;
  // ``tabmenu`` was ported from our website, but ``tabs`` is nicer
  jquery.fn.tabmenu = jquery_tabmenu;
  jquery.fn.plausible = jqueryPlausible;
}

/**
 * Set up FUI modules on elements configured from templates
 *
 * Templates configure a module with a ``data-semanticui-<module>`` attribute,
 * where the value is the module configuration as JSON:
 *
 * .. code:: html
 *
 *     <div class="ui dropdown" data-semanticui-dropdown='{"action": "hide"}'>
 *
 * This is the same as calling ``$(element).dropdown({action: "hide"})``.
 *
 * Web components that set up a module themselves use ``true`` as the value,
 * which only marks the element so it is skipped here and by the generic set up
 * in :meth:`Application.add_jquery_plugins`.
 */
export function configure_semanticui_elements(root = document) {
  for (const module of [
    "dropdown",
    "popup",
    "modal",
    "tabs",
    "tabmenu",
    "toast",
  ]) {
    for (const elem of root.querySelectorAll(`[data-semanticui-${module}]`)) {
      const config = jquery(elem).data(`semanticui-${module}`);
      if (jquery.isPlainObject(config)) {
        jquery(elem)[module](config);
      }
    }
  }
}

/**
 * Plausible tracking module
 *
 * This reuses jQuery to provide explicit tracking of events at Plausible. To
 * use events, add the ``data-analytics-events`` attribute to an element. In most
 * cases, this should be a link element, however in the case of other UI
 * components, it may be a ``<div>`` or ``<button>``
 *
 * You may also define custom event properties with
 * ``data-analytics-property-*`` attributes, the attribute value is passed to
 * Plausible.
 *
 *     <button class="ui button"
 *            data-analytics-events="some-event-id,another-id"
 *            data-analytics-property-foo="bar">
 *       Something
 *     </button>
 *
 * In the case of a link with a ``href`` attribute, the link click event will
 * continue after all events have been tracked at Plausible, or after a 1s
 * timeout passes.
 */
function jqueryPlausible(domain, debug = false) {
  let plausibleSettings = { domain: domain };
  if (debug === true) {
    plausibleSettings.trackLocalhost = true;
  }
  const { trackEvent } = Plausible(plausibleSettings);
  const { trackPageview } = Plausible(plausibleSettings);

  // Track pageview for all pages
  trackPageview();

  return this.each((index, elem) => {
    // ``data-analytics`` is used on the website, but we added some more
    // functionality here so ``data-analytics-events`` is preferred.
    const data = jquery(elem).data();
    const eventNames =
      data.analyticsEvents?.split(/,/) || data.analytics?.split(/,/) || [];
    const eventProperties = {};

    // ``data-analytics-property-*`` attributes are used to populate properties.
    Object.keys(data).forEach((key) => {
      const match = key.match(/analyticsProperty(.*)/);
      if (match) {
        const [_, property] = match;
        eventProperties[property.toLowerCase()] = data[key];
      }
    });

    function handleAnalyticsEvent(event) {
      const isLink =
        elem.tagName != undefined && elem.tagName.toLowerCase() == "a";
      const isMiddleClick = event.type == "auxclick" && event.which == 2;
      const isClick = event.type == "click";
      const isLinkClick =
        isLink &&
        isClick &&
        !elem.target &&
        !(event.ctrlKey || event.metaKey || event.shiftKey);

      if (isMiddleClick || isClick) {
        Promise.all(
          eventNames.map((eventName) => {
            return new Promise((resolve, reject) => {
              const options = { callback: resolve, props: eventProperties };
              trackEvent(eventName, options);
              // Fallback timeout
              setTimeout(() => {
                reject();
              }, 1000);
            });
          }),
        )
          .catch((e) => {
            console.debug(
              "Plausible didn't receive a response for one or more event",
            );
          })
          .finally(() => {
            console.debug(
              "Plausible tracked events:",
              eventNames,
              eventProperties,
            );
            if (isLinkClick && elem.href && elem.href != "#") {
              console.debug("Plausible replaying click event", elem.href);
              window.location = elem.href;
            }
          });
      }

      // If this is a normal click of an anchor element, prevent the default
      // event from propagating and instead wait until the callback
      // returns/expires to redirect the current page URL. If the user held
      // control/shift/meta while clicking, we're assuming the browser is doing
      // something special instead and will not block the default event.
      if (isLinkClick) {
        event.preventDefault();
        return false;
      }
    }

    // TODO support other methods than click
    elem.addEventListener("click", handleAnalyticsEvent);
    elem.addEventListener("auxclick", handleAnalyticsEvent);
  });
}

/**
 * Tab group SUI module helper
 *
 * The tab module is instantiated in a unique way that conflicts with the normal
 * patterns used for instantiating FUI modules here. Instead of being called on
 * a singular element, the tab module is called on child elements of a menu.
 * That is, the tab module would normally be set up on multiple modules at a
 * time with ``$(".ui.menu > .item").tab({...})``.
 *
 * Calling the module on multiple ``.item`` elements in a query is important,
 * or we end up instantiating a tab menu for each menu item and the tab menu
 * does not work correctly.
 *
 * In short, this consolidates the tab module instantiation onto a query
 * instead of a singular element, like ``data-semanticui-tabs`` would normally.
 */
function jquery_tabmenu(settings) {
  return this.each((index, elem) => {
    $(elem).find(".item").tab(settings);
  });
}
