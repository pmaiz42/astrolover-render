const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {runInNewContext} = require("node:vm");
const {test} = require("node:test");

const source = readFileSync(new URL("../static/app.js", `file://${__filename}`), "utf8");
const startup = source.lastIndexOf("\n  renderCalendar();");
const script = source.slice(0, startup) + `
  loadObservation = () => globalThis.observation();
  globalThis.app = { selectDate, searchBestLocation };
  updatePlaceName();
})();`;
const later = () => { let resolve; const promise = new Promise(r => { resolve = r; }); return {promise, resolve}; };
const flush = () => new Promise(resolve => setImmediate(resolve));

function browser() {
  const elements = new Map(), handlers = {}, timers = new Map(), lookups = [];
  let nextTimer = 0, now = 0, observations = 0;
  function element() {
    return {
      value: "5", dataset: {geocodeEnabled: "true", localizedNames: "[]", localizedPlanets: "[]"},
      style: {setProperty() {}}, classList: {add() {}, toggle() {}},
      addEventListener(name, fn) { this[name] = fn; },
      setAttribute() {}, replaceChildren() {}, append() {}, appendChild() {},
    };
  }
  const document = {
    querySelector(s) { if (!elements.has(s)) elements.set(s, element()); return elements.get(s); },
    createElement: element, addEventListener() {},
  };
  const map = {on(n, fn) { handlers[n] = fn; }, setView() { return this; }, getCenter() { return {lng: 6.1432}; }, getZoom() { return 8; }};
  const layer = () => ({addTo() { return this; }, setLatLng() {}, setRadius() {}});
  const context = {
    document, window: {addEventListener() {}}, console, URLSearchParams, AbortController,
    L: {map: () => map, marker: layer, circle: layer, tileLayer: layer, control: {zoom: layer, scale: layer}},
    crypto: {getRandomValues: bytes => bytes.fill(1)},
    setTimeout(fn, delay) { timers.set(++nextTimer, {fn, at: now + delay}); return nextTimer; },
    clearTimeout(id) { timers.delete(id); },
    observation() { observations += 1; return Promise.resolve(true); },
    async fetch(url, options) {
      if (url.startsWith("/api/v1/location?")) {
        const pending = later();
        lookups.push({url, signal: options.signal, pending});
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
    coordinates() { return document.querySelector("#coordinates").textContent; },
    status() { return document.querySelector("#place-status").textContent; },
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
const named = name => ({ok: true, json: async () => ({name})});

test("public clicks are grouped, obsolete responses ignored, name bounded by a deadline", async () => {
  const ui = browser();
  assert.equal(ui.label(), "Genève · Suisse");
  for (let i = 1; i <= 5; i++) void ui.click(46 + i / 100, 6);
  assert.equal(ui.coordinates(), "46.0500, 6.0000");
  assert.equal(ui.status(), "Recherche du nom du lieu…");
  await ui.advance(299);
  assert.equal(ui.lookups.length, 0);
  await ui.advance(1);
  assert.equal(ui.lookups.length, 1);
  void ui.click(45, 5);
  assert.equal(ui.lookups[0].signal.aborted, true);
  ui.lookups[0].pending.resolve(named("Ancien"));
  await ui.advance(300);
  assert.equal(ui.coordinates(), "45.0000, 5.0000");
  assert.equal(ui.lookups.length, 2);
  await ui.advance(2700);
  assert.equal(ui.lookups[1].signal.aborted, true);
  assert.equal(ui.status(), "Nom du lieu indisponible.");
  ui.lookups[1].pending.resolve(named("Tardif"));
  await flush();
  assert.equal(ui.coordinates(), "45.0000, 5.0000");
  assert.equal(ui.label(), "Point sur la carte");
});

test("Geneva uses its local name on startup and on return from a recommendation", async () => {
  for (let load = 0; load < 2; load += 1) {
    const ui = browser();
    assert.equal(ui.label(), "Genève · Suisse");
    await ui.advance(3000);
    assert.equal(ui.lookups.length, 0);
    await ui.app.searchBestLocation();
    assert.equal(ui.coordinates(), "46.2100, 6.1500");
    ui.document.querySelector("#return-location").click();
    await ui.advance(3000);
    assert.equal(ui.label(), "Genève · Suisse");
    assert.equal(ui.document.querySelector("#coordinates").textContent, "46.2044, 6.1432");
    assert.equal(ui.lookups.length, 0);
    assert.equal(ui.observations, 2);
  }
});

test("a recommendation and its return never send a geocoding request", async () => {
  const ui = browser();
  await ui.click(46.123456, 6.123456);
  await ui.advance(300);
  ui.lookups[0].pending.resolve(named("Observatoire"));
  await flush();
  await ui.app.searchBestLocation();
  assert.equal(ui.document.querySelector("#search-button").disabled, false);
  assert.match(ui.document.querySelector("#search-status").textContent, /gain/);
  assert.equal(ui.coordinates(), "46.2100, 6.1500");
  ui.document.querySelector("#return-location").click();
  await ui.advance(3000);
  assert.equal(ui.label(), "Observatoire");
  assert.equal(ui.lookups.length, 1);
});

test("a map click identifies an approximate address without delaying the observation", async () => {
  const ui = browser();
  await ui.click(46.123456, 6.123456);
  assert.equal(ui.observations, 1);
  assert.equal(ui.lookups.length, 0);
  await ui.advance(300);
  ui.lookups[0].pending.resolve({ok: true, json: async () => ({
    name: "Observatoire",
    source: "OpenStreetMap",
    address: {
      road: "Chemin des Maillettes", house_number: "51", postcode: "1290",
      city: "Versoix", state: "Versoix", country: "Suisse",
    },
  })});
  await flush();
  assert.equal(ui.label(), "Observatoire");
  assert.equal(ui.status(), "Nom approximatif");
  assert.equal(ui.document.querySelector("#place-administration").textContent,
    "Chemin des Maillettes 51\n1290 Versoix\nSuisse");
  assert.equal(ui.coordinates(), "46.1235, 6.1235");
  assert.equal(ui.document.querySelector("#place-source").hidden, false);
  ui.app.selectDate("2026-12-11");
  await ui.advance(3000);
  assert.equal(ui.lookups.length, 1);
});
