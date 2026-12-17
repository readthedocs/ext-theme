import { LightDOMElement } from "../application/elements";

/**
 * Reload the page when windows opened from ``[data-track-window]`` links close
 *
 * Useful when we depend on changes done outside of the app, but we don't want
 * to have users manually reload the page, or constantly poll the server.
 */
export class WindowTrackerElement extends LightDOMElement {
  openedWindows = [];

  connectedCallback() {
    super.connectedCallback();
    this.addEventListener("click", (event) => {
      const link = event.target.closest("[data-track-window]");
      if (link) {
        event.preventDefault();
        this.trackWindow(window.open(link.href, "_blank"));
      }
    });
  }

  trackWindow(newWindow) {
    if (!newWindow) {
      return;
    }
    this.openedWindows.push(newWindow);
    this.interval ??= setInterval(() => {
      if (this.openedWindows.some((win) => win.closed)) {
        clearInterval(this.interval);
        // Wait before reloading the page, so our app has time to update.
        setTimeout(() => window.location.reload(), 500);
      }
    }, 250);
  }
}

customElements.define("readthedocs-window-tracker", WindowTrackerElement);
