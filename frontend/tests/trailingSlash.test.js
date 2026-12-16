// The inline script at the top of index.html adds the trailing slash that /terra-pulse lacks, so the page's relative
// URLs (./src/...) resolve under the prefix instead of at the site root.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { JSDOM } from "jsdom";

const html = readFileSync(new URL("../index.html", import.meta.url), "utf8");
const document = new JSDOM(html).window.document;
const script = document.getElementById("trailing-slash");

/** Runs the inline script against a fake location and returns where it sent the browser, or null. */
function redirectFor(pathname, search = "", hash = "") {
  let target = null;
  const location = { pathname, search, hash, replace: (url) => (target = url) };
  new Function("window", script.textContent)({ location });
  return target;
}

test("the redirect runs before any stylesheet or script with a relative URL", () => {
  const first = document.querySelector('head link[rel="stylesheet"], head script[src]');
  assert.ok(script.compareDocumentPosition(first) & 4, "the inline script must come first");
});

test("adds the trailing slash to the bare prefix", () => {
  assert.equal(redirectFor("/terra-pulse"), "/terra-pulse/");
  assert.equal(redirectFor("/terra-pulse-dev/pr-12"), "/terra-pulse-dev/pr-12/");
});

test("keeps the query string and the hash", () => {
  assert.equal(redirectFor("/terra-pulse", "?lang=en", "#site=tefe"), "/terra-pulse/?lang=en#site=tefe");
});

test("leaves URLs that already end in a slash alone", () => {
  assert.equal(redirectFor("/terra-pulse/"), null);
  assert.equal(redirectFor("/"), null);
});

test("leaves file URLs alone", () => {
  assert.equal(redirectFor("/terra-pulse/index.html"), null);
});
