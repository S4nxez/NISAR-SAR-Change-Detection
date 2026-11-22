// A button that opens a modal <dialog>. Escape and the dialog's own close button (a form with method="dialog") are the
// browser's; a click on the backdrop, outside the dialog's box, closes it too.

/** Wires `button` to `dialog`; does nothing without both. */
export function setUpDialog(button, dialog) {
  if (!button || !dialog) return;
  button.addEventListener("click", () => dialog.showModal());
  dialog.addEventListener("click", (event) => {
    // The content covers the whole box, so a click whose target is the dialog itself fell on the backdrop
    if (event.target === dialog) dialog.close();
  });
}
