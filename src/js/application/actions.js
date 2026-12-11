import jquery from "jquery";

/**
 * Click actions for plain elements
 *
 * These cover the few interactions that are common to a lot of templates, and
 * don't need a web component of their own:
 *
 * ``data-modal="<id>"``
 *   Show the modal with the matching ``data-modal-id`` attribute.
 *
 * ``data-submit-form``
 *   Submit the ``<form>`` that is a direct child of the element. This is
 *   useful for triggering a form POST from a link or menu item.
 *
 * ``data-history-back``
 *   Go back to the previous page.
 *
 * .. code:: html
 *
 *     <button data-modal="delete">Delete</button>
 *     <div class="ui modal" data-modal-id="delete"></div>
 *
 *     <a class="item" data-submit-form>
 *       Log out
 *       <form method="post" action="..."></form>
 *     </a>
 */
export function add_click_actions(root = document) {
  root.addEventListener("click", (event) => {
    const elem = event.target.closest(
      "[data-modal], [data-submit-form], [data-history-back]",
    );
    if (!elem) {
      return;
    }
    if (elem.dataset.modal) {
      event.preventDefault();
      show_modal(elem.dataset.modal);
    } else if (elem.hasAttribute("data-submit-form")) {
      event.preventDefault();
      elem.querySelector(":scope > form").submit();
    } else if (elem.hasAttribute("data-history-back")) {
      event.preventDefault();
      history.back();
    }
  });
}

/**
 * Show a modal by its ``data-modal-id`` attribute
 *
 * @param {string} modal_id - Modal id, references ``data-modal-id`` attribute
 */
export function show_modal(modal_id) {
  const modal = jquery(`[data-modal-id="${modal_id}"]`);
  if (modal.length === 0) {
    console.debug("Modal not found:", modal_id);
  }
  modal.modal("show");
}
