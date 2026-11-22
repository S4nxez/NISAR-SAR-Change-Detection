import { test } from "node:test";
import assert from "node:assert/strict";
import { installDom } from "./helpers/browser.js";
import { setUpDialog } from "../src/components/dialog.js";

/** A page with a button and a dialog that records its calls (jsdom doesn't implement showModal). */
function page() {
  const document = installDom('<button id="b"></button><dialog id="d"><div id="body">Text</div></dialog>');
  const [button, dialog] = [document.querySelector("#b"), document.querySelector("#d")];
  const calls = [];
  dialog.showModal = () => calls.push("open");
  dialog.close = () => calls.push("close");
  setUpDialog(button, dialog);
  return { document, button, dialog, calls };
}

test("the button opens the dialog as a modal", () => {
  const { button, calls } = page();
  button.click();
  assert.deepEqual(calls, ["open"]);
});

test("a click on the backdrop closes it, one on its content doesn't", () => {
  const { document, dialog, calls } = page();
  document.querySelector("#body").click();
  assert.deepEqual(calls, []);
  dialog.click();
  assert.deepEqual(calls, ["close"]);
});

test("does nothing on a page without the button or the dialog", () => {
  assert.doesNotThrow(() => setUpDialog(null, null));
});
