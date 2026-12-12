const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const {test} = require("node:test");

const source = fs.readFileSync(new URL("../static/app.js", `file://${__filename}`), "utf8");
const boundary = source.lastIndexOf("\n  renderCalendar();");
const instrumented = source.slice(0, boundary) + `
  loadObservation = () => globalThis.observation(point);
  globalThis.run = { selectDate, searchBestLocation, setPoint };
})();`;

function browser({leaflet = true, observer = true} = {}) {
  const elements = new Map(), mapListeners = new Map(), events = new Map();
  const frames = new Map(), lookups = [], recenters = [], observations = [], invalidated = [];
  let nextFrame = 0, resize, markers = 0, circles = 0, layers = 0, options;
  let center = {lat: 46.2, lng: 6.1};
  let markerPoint, circlePoint, radius;
  const document = {
    createElement() {
      return {value: "5", dataset: {localizedNames: "[]", localizedPlanets: "[]"},
        style: {setProperty() {}}, classList: {add() {}},
        addEventListener(name, fn) { this[name] = fn; }, setAttribute() {},
        replaceChildren() {}, append() {}};
    },
    querySelector(s) {
      if (!elements.has(s)) elements.set(s, this.createElement());
      return elements.get(s);
    },
    addEventListener() {},
  };
  const container = document.querySelector("#map");
  container.clientWidth = 640;
  container.clientHeight = 360;
  const window = {
    addEventListener: (name, fn) => events.set(name, fn),
    removeEventListener(name, fn) { if (events.get(name) === fn) events.delete(name); },
  };
  class ResizeObserver {
    constructor(fn) { this.callback = fn; resize = this; }
    observe(target) { assert.equal(target, container); this.active = true; }
    disconnect() { this.active = false; }
  }
  if (observer) window.ResizeObserver = ResizeObserver;
  const map = {
    on(n, fn) { mapListeners.set(n, fn); },
    getCenter: () => center,
    setView(coords, zoom) {
      recenters.push({coords: [...coords], zoom});
      center = {lat: coords[0], lng: coords[1]};
      mapListeners.get("move")?.();
      return this;
    },
    getZoom() { return 8; },
    invalidateSize(opts) { invalidated.push({...opts}); },
  };
  const layer = () => ({addTo() { return this; }});
  const L = {
    map(_name, opts) { options = opts; return map; },
    control: {zoom: layer, scale: layer},
    tileLayer(url, opts) {
      layers++;
      assert.equal(url, "https://tile.openstreetmap.org/{z}/{x}/{y}.png");
      assert.match(opts.attribution, /OpenStreetMap contributors/);
      return layer();
    },
    marker(coords) {
      markers++;
      markerPoint = [...coords];
      return {...layer(), setLatLng(value) { markerPoint = [...value]; }};
    },
    circle(coords, opts) {
      circles++;
      circlePoint = [...coords];
      radius = opts.radius;
      return {...layer(), setLatLng(value) { circlePoint = [...value]; }, setRadius(value) { radius = value; }};
    },
  };
  const ctx = {
    document, window, ResizeObserver, URLSearchParams, AbortController, console,
    crypto: {getRandomValues: (bytes) => bytes.fill(1)},
    setTimeout: () => 1, clearTimeout() {},
    requestAnimationFrame: fn => { frames.set(++nextFrame, fn); return nextFrame; },
    cancelAnimationFrame: key => frames.delete(key),
    observation(point) { observations.push({...point}); return Promise.resolve(true); },
    async fetch(path) {
      lookups.push(path);
      return {ok: true, json: async () => path.startsWith("/api/v1/best-location?") ? {
        status: "better_found",
        best_location: {latitude: 1, longitude: -179.95, distance_km: 2},
        improvement: {estimated_quality_hours: 1},
      } : {events: []}};
    },
  };
  if (leaflet) ctx.L = L;
  vm.runInNewContext(instrumented, ctx);
  return {
    ...ctx, container, events, frames, observations, lookups, recenters, invalidated,
    get resize() { return resize; }, get options() { return options; },
    get marker() { return markerPoint; }, get circle() { return circlePoint; },
    get radius() { return radius; }, get counts() { return [markers, circles, layers]; },
    fly(lng) { center.lng = lng; mapListeners.get("move")(); },
    click(lat,lng) { return mapListeners.get("click")({latlng:{lat,lng}}); },
    flush() { for (const [key, fn] of frames) { frames.delete(key); fn(); } },
  };
}

test("one observer coalesces resize notifications, ignores equal sizes and disconnects on pagehide", () => {
  const ui = browser();
  assert.equal(ui.options.trackResize, false);
  assert.equal(ui.events.has("resize"), false);
  const observer = ui.resize;
  observer.callback();
  ui.flush();
  assert.equal(ui.invalidated.length, 0);
  for (const width of [620, 610, 600]) {
    ui.container.clientWidth = width;
    observer.callback();
  }
  assert.equal(ui.frames.size, 1);
  ui.flush();
  assert.deepEqual(ui.invalidated, [{pan: false}]);
  ui.events.get("pagehide")();
  assert.equal(observer.active, false);
  ui.events.get("pageshow")();
  assert.equal(ui.resize.active, true);
});

test("window resize fallback is the only listener when ResizeObserver is unavailable", () => {
  const ui = browser({observer: false});
  assert.equal(ui.options.trackResize, false);
  ui.container.clientHeight = 288;
  ui.events.get("resize")();
  ui.events.get("resize")();
  ui.flush();
  assert.equal(ui.invalidated.length, 1);
  ui.events.get("pagehide")();
  assert.equal(ui.events.has("resize"), false);
});

test("both antimeridians and repeated world copies leave canonical API coordinates intact", async () => {
  const ui = browser();
  ui.fly(179.8);
  await ui.click(2, 180.05);
  assert.equal(ui.marker[1].toFixed(2), "180.05");
  assert.deepEqual(ui.marker, ui.circle);
  assert.equal(ui.observations.at(-1).lon.toFixed(2), "-179.95");
  ui.fly(-179.8);
  assert.equal(ui.marker[1].toFixed(2), "-179.95");
  await ui.click(3, -180.05);
  assert.equal(ui.marker[1].toFixed(2), "-180.05");
  assert.equal(ui.observations.at(-1).lon.toFixed(2), "179.95");
  await ui.click(3, 180);
  assert.equal(ui.observations.at(-1).lon, -180);
  ui.fly(539.8);
  assert.equal(ui.marker[1], 540);
  ui.fly(-539.8);
  assert.equal(ui.marker[1], -540);
  assert.deepEqual(ui.marker, ui.circle);
  assert.equal(ui.observations.length, 3);
  assert.deepEqual(ui.counts, [1, 1, 1]);
});

test("recommendation and return recenter in the nearby copy of the world", async () => {
  const ui = browser();
  ui.fly(179.8);
  await ui.click(1, 179.8);
  await ui.run.searchBestLocation();
  assert.equal(ui.recenters.at(-1).coords[1].toFixed(2), "180.05");
  assert.equal(ui.observations.at(-1).lon.toFixed(2), "-179.95");
  ui.document.querySelector("#return-location").click();
  assert.equal(ui.recenters.at(-1).coords[1].toFixed(2), "179.80");
});

function assertWeeklyCalendarRequests(lookups) {
  assert.deepEqual(lookups.map(path => {
    const url = new URL(path, "https://example.test");
    return [url.pathname, url.searchParams.get("from"), url.searchParams.get("timezone")];
  }).sort(), [
    ["/api/v1/events", "2026-12-07", "Europe/Zurich"],
    ["/api/v1/lunar-phases", "2026-12-07", "Europe/Zurich"],
  ]);
}

test("date and radius have independent API effects and no map recreation", async () => {
  const ui = browser();
  ui.run.selectDate("2026-12-11");
  assert.equal(ui.observations.length, 1);
  assertWeeklyCalendarRequests(ui.lookups);
  const radius = ui.document.querySelector("#search-radius");
  radius.value = "50";
  radius.input();
  assert.equal(ui.radius, 50000);
  assert.equal(ui.observations.length, 1);
  assertWeeklyCalendarRequests(ui.lookups);
  assert.deepEqual(ui.counts, [1, 1, 1]);
});

test("a missing map library leaves the calendar and observation usable", () => {
  const ui = browser({leaflet: false});
  ui.run.selectDate("2026-12-11");
  assert.equal(ui.observations.length, 1);
  assertWeeklyCalendarRequests(ui.lookups);
  assert.deepEqual(ui.counts, [0, 0, 0]);
});
