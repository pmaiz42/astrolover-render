const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {runInNewContext} = require("node:vm");
const {test} = require("node:test");

const source = readFileSync(new URL("../static/app.js", `file://${__filename}`), "utf8");
const startup = source.lastIndexOf("\n  renderCalendar();");
const script = source.slice(0, startup) + `
  if (!globalThis.useRealObservation) loadObservation = () => globalThis.observation();
  renderObservation = data => globalThis.rendered.push(data.marker);
  globalThis.app = { selectDate, changeWeek, loadWeekEvents, updateTimezone,
    loadObservation, utcMidnight, searchBestLocation, renderChart, formatLunarEvent };
})();`;
const later = () => {
  let resolve, reject;
  const promise = new Promise((done, fail) => { resolve = done; reject = fail; });
  return {promise, resolve, reject};
};
const flush = () => new Promise(resolve => setImmediate(resolve));

function browser({useRealObservation = false} = {}) {
  const elements = new Map(), handlers = {}, timers = new Map(), lookups = [], bulletins = [], searches = [], rendered = [];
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
    getElementById(id) { return this.querySelector("#" + id); },
  };
  const map = {on(n, fn) { handlers[n] = fn; }, setView() { return this; }, getZoom() { return 8; }, getCenter() { return {lng: 6.1}; }};
  const layer = () => ({addTo() { return this; }, setLatLng() {}, setRadius() {}});
  const context = {
    Date: class extends Date { constructor(...args) { super(...(args.length ? args : ["2026-12-11T13:00:00Z"])); } static now() { return 1800000000000 + now; } },
    useRealObservation, rendered, document, window: {addEventListener() {}}, console, URLSearchParams, AbortController,
    L: {map: () => map, marker: layer, circle: layer, tileLayer: layer, control: {zoom: layer, scale: layer}},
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
      if (url.startsWith("/api/v1/observation?")) {
        const pending = later();
        bulletins.push({url, options, pending});
        return pending.promise;
      }
      if (url.startsWith("/api/v1/best-location?")) searches.push(url);
      return {ok: true, json: async () => url.startsWith("/api/v1/best-location?") ? {
        status: "better_found",
        best_location: {latitude: 46.21, longitude: 6.15, distance_km: 1},
        improvement: {estimated_quality_hours: 1},
      } : {events: []}};
    },
  };
  runInNewContext(script, context);
  return {
    ...context, lookups, bulletins, searches, get observations() { return observations; },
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

const bulletin = marker => ({ok: true, json: async () => ({marker})});
const query = request => new URL(request.url ?? request, "https://example.test").searchParams;

test("rapid dates and points coordinate on the last selection before sending", async () => {
  const ui = browser({useRealObservation: true});
  ui.app.selectDate("2026-12-12");
  await ui.advance(70);
  ui.click(46.3, 6.25);
  await ui.advance(70);
  ui.app.selectDate("2026-12-13");
  ui.click(46.4, 6.3);
  assert.equal(ui.document.querySelector("#coordinates").textContent, "46.4000, 6.3000");
  assert.equal(ui.bulletins.length, 0);
  await ui.advance(149);
  assert.equal(ui.bulletins.length, 0);
  await ui.advance(1);
  assert.equal(ui.bulletins.length, 1);
  assert.deepEqual(Object.fromEntries(query(ui.bulletins[0])),
    {lat: "46.4000", lon: "6.3000", date: "2026-12-13"});
});

test("identical bulletins share the active request and an old response cannot render", async () => {
  const ui = browser({useRealObservation: true});
  const original = ui.app.loadObservation();
  assert.equal(ui.app.loadObservation(), original);
  assert.equal(ui.bulletins.length, 1);
  ui.app.selectDate("2026-12-15");
  assert.equal(await original, false);
  assert.equal(ui.bulletins[0].options.signal.aborted, true);
  await ui.advance(150);
  ui.bulletins[1].pending.resolve(bulletin("current"));
  await flush();
  ui.bulletins[0].pending.resolve(bulletin("old"));
  await flush();
  assert.deepEqual(ui.rendered, ["current"]);
});

test("explicit search flushes the current selection and applies the recommendation without a timer", async () => {
  const ui = browser({useRealObservation: true});
  ui.app.selectDate("2026-12-16");
  ui.click(46.3, 6.25);
  const search = ui.app.searchBestLocation();
  assert.equal(ui.searches.length, 1);
  assert.equal(query(ui.searches[0]).get("lat"), "46.3000");
  assert.equal(query(ui.searches[0]).get("date"), "2026-12-16");
  await flush();
  assert.equal(ui.bulletins.length, 2);
  assert.equal(ui.bulletins[0].options.signal.aborted, true);
  assert.equal(query(ui.bulletins[1]).get("lat"), "46.2100");
  ui.bulletins[1].pending.resolve(bulletin("recommendation"));
  await search;
  assert.deepEqual(ui.rendered, ["recommendation"]);
});

test("a failed current bulletin renders its error even when calendar also fails", async () => {
  const ui = browser({useRealObservation: true});
  ui.app.selectDate("2026-12-12");
  ui.lookups[0].pending.resolve({ok: false});
  await ui.advance(150);
  ui.bulletins[0].pending.reject(new TypeError("hors ligne"));
  await flush();
  assert.match(ui.document.querySelector("#coverage").textContent, /hors ligne/);
  assert.match(ui.document.querySelector("#event-summary").children[0].textContent, /indisponibles/);
});

function calendarWindow({end = "2026-12-15", flybys = 1800000600} = {}) {
  const start = Date.parse("2026-12-06") / 1000;
  const until = Date.parse(end) / 1000;
  return {ok: true, json: async () => ({
    events: [], calendar: {status: "complete", expires_at: 1800000600},
    utc_window: {
      coverage: {computed: [[start, until, 1800000900]],
        showers: [[start, until, 1800000800]], flybys: [[start, until, flybys]]},
      events: [{time: "2026-12-11T23:30:00Z", date: "2026-12-11", name: "Nouvelle lune", icon: "🌑"}],
    },
  })};
}

test("complete UTC coverage reprojects events into fractional zones at the civil date", async () => {
  const ui = browser();
  ui.app.updateTimezone("UTC");
  ui.app.selectDate("2026-12-12");
  ui.lookups[0].pending.resolve(calendarWindow());
  await flush();
  const count = ui.lookups.length;
  await ui.app.updateTimezone("Asia/Kathmandu").events;
  assert.equal(ui.lookups.length, count);
  assert.equal(ui.document.querySelector("#event-summary").children[0].children[0].children[1].textContent,
    "Nouvelle lune");
});

test("coverage gaps and expired individual families require a server request", async () => {
  for (const window of [calendarWindow({end: "2026-12-14"}), calendarWindow({flybys: 1800000001})]) {
    const ui = browser();
    const request = ui.app.loadWeekEvents();
    ui.lookups[0].pending.resolve(window);
    await request;
    await ui.advance(1500);
    ui.app.updateTimezone("America/St_Johns");
    assert.equal(ui.lookups.length, 2);
  }
});

test("civil week boundaries account for DST, fractional offsets and skipped midnight", () => {
  const {utcMidnight} = browser().app;
  assert.equal(new Date(utcMidnight("2026-03-23", "Europe/Zurich")).toISOString(), "2026-03-22T23:00:00.000Z");
  assert.equal(new Date(utcMidnight("2026-03-30", "Europe/Zurich")).toISOString(), "2026-03-29T22:00:00.000Z");
  assert.equal(new Date(utcMidnight("2026-12-11", "Asia/Kathmandu")).toISOString(), "2026-12-10T18:15:00.000Z");
  assert.equal(Number.isFinite(utcMidnight("2011-12-30", "Pacific/Apia")), false);
});

test("an older calendar response for the same zone cannot overwrite a newer snapshot", async () => {
  const ui = browser();
  ui.app.selectDate("2026-12-12");
  const initialZone = query(ui.lookups[0]).get("timezone");
  ui.app.updateTimezone("Asia/Kathmandu");
  ui.app.updateTimezone(initialZone);
  assert.equal(ui.lookups.length, 3);
  const event = name => ({date: "2026-12-12", name, icon: "🌑"});
  ui.lookups[2].pending.resolve(fixture([event("Actuel")]));
  await flush();
  ui.lookups[0].pending.resolve(fixture([event("Obsolète")]));
  ui.lookups[1].pending.resolve(fixture([event("Autre fuseau")]));
  await flush();
  assert.equal(ui.document.querySelector("#event-summary").children[0].children[0].children[1].textContent,
    "Actuel");
});

test("Open-Meteo chart shows the native half-hour label and only known precipitation", () => {
  const ui = browser();
  ui.app.updateTimezone("Australia/Lord_Howe");
  ui.app.renderChart({
    source: "open_meteo",
    hours: [
      {time: "2026-10-04T02:30:00+11:00", clear_sky: 90, precipitation_mm: 0.2},
      {time: "2026-10-04T03:30:00+11:00", clear_sky: 90, precipitation_mm: null},
    ],
  });
  const [first, second] = ui.document.querySelector("#chart").children;
  assert.match(first.children[0].title, /Précipitations 0\.2 mm/);
  assert.match(first.children[1].textContent, /02:30/);
  assert.doesNotMatch(second.children[0].title, /Précipitations/);
  assert.equal(first.style.flexGrow, "1");
});


test("lunar times distinguish a crossing, a civil day without one, and a failed calculation", () => {
  const ui = browser();
  ui.app.updateTimezone("Europe/Zurich", { adjustDate: false });
  assert.equal(ui.app.formatLunarEvent(["2026-12-12T09:53:56Z"], "available"), "10:53");
  assert.equal(ui.app.formatLunarEvent([], "no_event"), "Aucun pendant cette journée");
  assert.equal(ui.app.formatLunarEvent([], "unavailable"), "Calcul indisponible");
});
