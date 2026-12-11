const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {runInNewContext} = require("node:vm");
const {test} = require("node:test");

const source = readFileSync(new URL("../static/app.js", `file://${__filename}`), "utf8");
const startup = source.lastIndexOf("\n  renderCalendar();");
const script = source.slice(0, startup) + `
  loadObservation = () => globalThis.observation();
  globalThis.app = { selectDate, changeWeek, loadWeekEvents, updateTimezone };
})();`;
const later = () => { let resolve; const promise = new Promise(r => { resolve = r; }); return {promise, resolve}; };
const flush = () => new Promise(resolve => setImmediate(resolve));

function browser() {
  const elements = new Map(), handlers = {}, timers = new Map(), lookups = [];
  let nextTimer = 0, now = 0, observations = 0;
  function element() {
    return {
      children: [], value: "5", dataset: {localizedNames: "[]", localizedPlanets: "[]"},
      style: {setProperty() {}}, classList: {add() {}, toggle() {}},
      addEventListener(name, fn) { this[name] = fn; },
      setAttribute() {}, replaceChildren() { this.children = []; }, append(...items) { this.children.push(...items); }, appendChild(item) { this.children.push(item); },
    };
  }
  const document = {
    querySelector(s) { if (!elements.has(s)) elements.set(s, element()); return elements.get(s); },
    createElement: element, addEventListener() {},
  };
  const map = {on(n, fn) { handlers[n] = fn; }, setView() { return this; }, getZoom() { return 8; }};
  const layer = () => ({addTo() { return this; }, setLatLng() {}, setRadius() {}});
  const context = {
    Date: class extends Date { constructor(...args) { super(...(args.length ? args : ["2026-12-11T13:00:00Z"])); } static now() { return 1800000000000; } },
    document, window: {addEventListener() {}}, console, URLSearchParams, AbortController,
    L: {map: () => map, marker: layer, circle: layer, tileLayer: layer, control: {zoom: layer, scale: layer}},
    navigator: {geolocation: {getCurrentPosition(callback) { callback({coords: {latitude: 46.6, longitude: 6.6}}); }}},
    crypto: {getRandomValues: bytes => bytes.fill(1)},
    setTimeout(fn, delay) { timers.set(++nextTimer, {fn, at: now + delay}); return nextTimer; },
    clearTimeout(id) { timers.delete(id); },
    observation() { observations += 1; return Promise.resolve(true); },
    async fetch(url, options) {
      if (url.startsWith("/api/v1/events?")) {
        const pending = later();
        lookups.push({url, pending});
        return pending.promise;
      }
      return {ok: true, json: async () => url.startsWith("/api/v1/best-location?") ? {
        status: "better_found",
        best_location: {latitude: 46.21, longitude: 6.15, distance_km: 1},
        improvement: {estimated_quality_hours: 1},
      } : {events: []}};
    },
  };
  runInNewContext(script, context);
  return {
    ...context, lookups, get observations() { return observations; },
    click(lat, lng) { return handlers.click({latlng: {lat, lng}}); },
    label() { return document.querySelector("#place-name").textContent; },
    async advance(ms) {
      const end = now + ms;
      for (;;) {
        const entry = [...timers].filter(([, t]) => t.at <= end).sort((a, b) => a[1].at - b[1].at)[0];
        if (!entry) break;
        const [id, timer] = entry;
        timers.delete(id);
        now = timer.at;
        timer.fn();
        await flush();
      }
      now = end;
      await flush();
    },
  };
}

const fixture = (events, status = "complete") => ({
  ok: true,
  json: async () => ({events, calendar: {status, expires_at: 1800000600}}),
});

test("calendar requests are shared within a week and the current zone rejects obsolete data", async () => {
  const ui = browser();
  ui.app.selectDate("2026-12-11");
  ui.app.selectDate("2026-12-12");
  assert.equal(ui.lookups.length, 1);
  assert.equal(ui.observations, 2);
  ui.app.updateTimezone("Asia/Kathmandu");
  assert.equal(ui.lookups.length, 2);
  ui.lookups[0].pending.resolve(fixture([{date: "2026-12-12", name: "Obsolète", icon: "🌕"}]));
  await flush();
  ui.lookups[1].pending.resolve(fixture([], "partial"));
  await flush();
  assert.match(ui.document.querySelector("#event-summary").children[0].textContent, /partielle/);
  assert.match(ui.document.querySelector("#calendar-status").textContent, /partielle/);
  ui.app.selectDate("2026-12-13");
  assert.equal(ui.lookups.length, 2);
});

test("calendar transport failure does not stop date selection from refreshing the bulletin", async () => {
  const ui = browser();
  ui.app.selectDate("2026-12-11");
  assert.equal(ui.observations, 1);
  ui.lookups[0].pending.resolve({ok: false, status: 502});
  await flush();
  assert.match(ui.document.querySelector("#event-summary").children[0].textContent, /indisponibles/);
  ui.app.selectDate("2026-12-12");
  assert.equal(ui.observations, 2);
});
