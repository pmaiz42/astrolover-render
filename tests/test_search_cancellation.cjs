const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {test} = require("node:test");
const {runInNewContext} = require("node:vm");

const source = readFileSync(new URL("./../static/app.js", `file://${__filename}`), "utf8");
const startup = source.lastIndexOf("\n  renderCalendar();");
assert.notEqual(startup, -1);
const testable = source.slice(0, startup)
  + "\n  globalThis.app = { searchBestLocation, cancelActiveSearch };\n})();";

function environment(outcomes) {
  const pending = new Map();
  const elements = new Map();
  const calls = [];
  const warnings = [];
  const listeners = {};
  let timerId = 0;
  let searches = 0;
  const document = {
    visibilityState: "visible",
    addEventListener(event, callback) { listeners[event] = callback; },
    querySelector(selector) {
      if (!elements.has(selector)) elements.set(selector, {
        value: "5", min: "1", max: "50",
        dataset: { localizedNames: "[]", localizedPlanets: "[]" },
        style: { setProperty() {} }, addEventListener() {}, setAttribute() {},
      });
      return elements.get(selector);
    },
  };
  const map = {setView() { return this; }, on() {}};
  const layer = () => ({addTo() {}});
  const sandbox = {
    document, URLSearchParams, AbortController,
    window: {addEventListener(event, callback) { listeners[event] = callback; }, removeEventListener() {}},
    L: {
      map: () => map, marker: layer, circle: layer, tileLayer: layer,
      control: {zoom: layer, scale: layer},
    },
    crypto: {getRandomValues: (bytes) => bytes.fill(++searches)},
    console: {warn: (...args) => warnings.push(args)},
    setTimeout(callback, delay) {
      pending.set(++timerId, {callback, delay});
      return timerId;
    },
    clearTimeout(id) { pending.delete(id); },
    async fetch(path, options) {
      const url = new URL(path, "http://localhost");
      const cancellation = url.pathname.endsWith("/cancel");
      calls.push({cancellation, token: url.searchParams.get("search_id"), options});
      if (!cancellation) return new Promise(() => {});
      const status = outcomes.shift();
      if (status instanceof Error) throw status;
      return {ok: status === 204, status, headers: {get: () => null}};
    },
  };
  runInNewContext(testable, sandbox);
  return {
    app: sandbox.app, calls, warnings, listeners, document, elements,
    async advance(delay) {
      const entry = [...pending].find(([, timer]) => timer.delay === delay);
      assert.ok(entry, `missing timer for ${delay} ms`);
      pending.delete(entry[0]);
      entry[1].callback();
      await flush();
    },
    pending,
  };
}

const flush = () => new Promise(resolve => setImmediate(resolve));
const sent = env => env.calls.filter(call => call.cancellation);

test("network failure and HTTP 500 retry with the same token while a new search starts", async () => {
  const env = environment([new TypeError("network"), 500, 204]);
  void env.app.searchBestLocation();
  env.app.cancelActiveSearch();
  assert.equal(env.elements.get("#search-button").disabled, false);
  void env.app.searchBestLocation();
  assert.equal(env.elements.get("#search-button").disabled, true);
  await flush();
  await env.advance(250);
  await env.advance(750);
  assert.equal(sent(env).length, 3);
  assert.notEqual(env.calls[0].token, env.calls.find(call => !call.cancellation && call.token !== env.calls[0].token).token);
  assert.ok(sent(env).every(call => call.token === env.calls[0].token));
  assert.ok(sent(env).every(call => call.options.method === "POST" && call.options.keepalive));
  assert.equal(env.warnings.length, 0);
  assert.equal(env.elements.get("#search-button").disabled, true);
});

test("permanent HTTP errors are logged once without retry", async () => {
  const env = environment([400]);
  void env.app.searchBestLocation();
  env.app.cancelActiveSearch();
  await flush();
  assert.equal(sent(env).length, 1);
  assert.equal(env.pending.size, 0);
  assert.equal(env.warnings.length, 1);
});

test("temporary failures stop after the second retry", async () => {
  const env = environment([500, 503, 502]);
  void env.app.searchBestLocation();
  env.app.cancelActiveSearch();
  await flush();
  await env.advance(250);
  await env.advance(750);
  assert.equal(sent(env).length, 3);
  assert.equal(env.pending.size, 0);
  assert.equal(env.warnings.length, 1);
});

test("hiding the page invalidates a retry even if it becomes visible again", async () => {
  const env = environment([500, 204]);
  void env.app.searchBestLocation();
  env.app.cancelActiveSearch();
  await flush();
  env.document.visibilityState = "hidden";
  env.listeners.visibilitychange();
  env.document.visibilityState = "visible";
  env.listeners.visibilitychange();
  await env.advance(250);
  assert.equal(sent(env).length, 1);
  assert.equal(env.warnings.length, 1);
});

test("pagehide sends the first keepalive request without retrying", async () => {
  const env = environment([503]);
  void env.app.searchBestLocation();
  env.listeners.pagehide();
  env.listeners.pagehide();
  await flush();
  assert.equal(sent(env).length, 1);
  assert.equal(env.pending.size, 0);
  assert.equal(env.warnings.length, 1);
});
