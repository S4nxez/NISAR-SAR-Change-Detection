// The page is in Brazilian Portuguese by default. The tests that check its English texts import this first, so the
// modules they load write in English; tests/i18n.test.js and the Portuguese cases set the language themselves.
import { setLocale } from "../../src/i18n.js";

setLocale("en");
