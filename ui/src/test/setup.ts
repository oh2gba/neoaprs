import { enableAutoUnmount } from "@vue/test-utils";
import { afterEach } from "vitest";
import { setLocale } from "@/i18n";
import { setSureGap } from "@/composables/useSure";
import { setViewerZone, takeClock } from "@/lib/format";
import { takeUnits } from "@/lib/units";

// No network in a test: a fetch a test has not replaced fails.
globalThis.fetch = () => Promise.reject(new Error("no network in the tests: give the code a fetch of its own"));

// The tests read English whatever the browser says: pin the language before a file runs and after
// each test.
setLocale("en");
afterEach(() => setLocale("en"));
// The units are the station's: metric until a test gives a config that says otherwise.
afterEach(() => takeUnits(undefined));
// The viewer is in Helsinki, as in the browser suite, whatever zone the machine is in; the clock is
// theirs until a test gives a config with `units/utc`.
setViewerZone("Europe/Helsinki");
afterEach(() => takeClock(undefined));

// The second press of a press-twice button counts however soon it comes (a test's presses come at
// once); the tests of useSure and of a double-click set the page's gap.
setSureGap(0);
afterEach(() => setSureGap(0));

// A real socket is never opened either: a running page would reach the machine's daemon. Tests that
// need a socket use FakeSocket.
globalThis.WebSocket = class {
  constructor() {
    throw new Error("no network in the tests: give the code a socket of its own");
  }
} as unknown as typeof WebSocket;

// Whatever a test mounts is unmounted when it ends, so nothing runs on after the file's environment
// is gone.
enableAutoUnmount(afterEach);
