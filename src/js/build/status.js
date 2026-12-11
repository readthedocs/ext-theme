/**
 * Update a build status icon from a build API response
 *
 * This follows the logic in ``builds/includes/status_icon.html``, for icons
 * marked with ``data-build-status-icon``.
 *
 * @param {Element} icon - Status icon element
 * @param {Object} build - Build API response
 */
export function updateStatusIcon(icon, build) {
  const state = build.state?.code;
  const classes = {
    "green fa-check": state === "finished" && build.success,
    "red fa-xmark": state === "finished" && !build.success,
    // ``Build.is_stale`` is not in the API response, so all triggered builds
    // are treated the same for now.
    // See https://github.com/readthedocs/readthedocs.org/issues/10122
    "yellow fa-stop":
      !build.success && (state === "cancelled" || state === "triggered"),
    "loading grey fa-spinner-third": ![
      "finished",
      "triggered",
      "cancelled",
    ].includes(state),
  };
  for (const [names, enabled] of Object.entries(classes)) {
    for (const name of names.split(" ")) {
      icon.classList.toggle(name, enabled);
    }
  }
}
