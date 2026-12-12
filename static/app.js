(() => {
  const defaultPoint = { lat: 46.2044, lon: 6.1432, localName: "Genève · Suisse" };
  const mapContainer = document.querySelector("#map");
  const map = typeof L === "undefined" ? null : L.map("map", {
    zoomControl: false,
    worldCopyJump: true,
    trackResize: false,
  }).setView([defaultPoint.lat, defaultPoint.lon], 8);
  if (map) {
    L.control.zoom({ position: "topright" }).addTo(map);
    L.control.scale({ position: "bottomleft", metric: true, imperial: false }).addTo(map);
    const tileUrl = mapContainer.dataset?.tileUrl || "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
    const defaultAttribution = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>';
    const configuredAttribution = mapContainer.dataset?.mapAttribution;
    L.tileLayer(tileUrl, {
      maxZoom: 19,
      referrerPolicy: "strict-origin-when-cross-origin",
      attribution: configuredAttribution === undefined ? defaultAttribution : configuredAttribution,
    }).addTo(map);
  }

  let timezone = Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";

  function localDateString(date, timeZone = timezone) {
    const parts = new Intl.DateTimeFormat("en-CA", {
      timeZone,
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
    }).formatToParts(date);
    const values = Object.fromEntries(parts.map(({ type, value }) => [type, value]));
    return `${values.year}-${values.month}-${values.day}`;
  }

  let point = defaultPoint;
  let observationZone;
  const marker = map ? L.marker([point.lat, point.lon]).addTo(map) : null;
  const searchRadius = document.querySelector("#search-radius");
  const searchRadiusValue = document.querySelector("#search-radius-value");
  const searchButton = document.querySelector("#search-button");
  const searchStatus = document.querySelector("#search-status");
  const returnLocationButton = document.querySelector("#return-location");
  const radiusCircle = map ? L.circle([point.lat, point.lon], {
    radius: Number(searchRadius.value) * 1000,
    color: "#31556a",
    weight: 1,
    fillColor: "#4b8db0",
    fillOpacity: 0.16,
    interactive: false,
  }).addTo(map) : null;
  const observationDelay = 150;
  let activeObservation = null;
  let weatherUnavailable = false;
  let searchBlockedByWeather = false;
  let activeLocationLookup = null;
  let searchState = "idle";
  let searchRequestId = 0;
  let activeSearchController = null;
  let activeSearchToken = null;
  let cancellationActivity = 0;
  let pageLeaving = false;
  let previousSearchOrigin = null;
  const weekCache = new Map();
  const weekPending = new Map();
  const phaseWeeks = new Map();
  const phasePending = new Set();
  const utcWeeks = new Map();
  let weekPresentation = null;
  let weekExpiryTimer;
  let calendarGeneration = 0;
  const eventsByDate = new Map();
  const loadedEventDates = new Set();
  const weekErrors = new Map();
  let selectedDate = localDateString(new Date(), timezone);
  let hasUserSelectedDate = false;
  let visibleWeekStart = startOfWeek(selectedDate);

  function resetSearchState() {
    cancelActiveSearch();
    previousSearchOrigin = null;
    returnLocationButton.hidden = true;
    clearSearchMessage();
  }

  function setSearchState(state) {
    searchState = state;
    const busy = state === "searching" || state === "applying";
    searchButton.disabled = busy || searchBlockedByWeather;
    searchButton.setAttribute("aria-busy", String(busy));
    searchButton.textContent = busy ? "Recherche en cours…" : "Trouver un meilleur endroit";
  }

  async function notifySearchCancellation(token) {
    const url = `/api/v1/best-location/cancel?${new URLSearchParams({ search_id: token })}`;
    const activity = cancellationActivity;
    const retryDelays = [250, 750];
    const retryStatuses = new Set([408, 429, 500, 502, 503, 504]);
    const pageActive = () => !pageLeaving && document.visibilityState === "visible"
      && activity === cancellationActivity;

    for (let attempt = 0; attempt <= retryDelays.length; attempt += 1) {
      if (attempt > 0 && !pageActive()) break;
      const controller = new AbortController();
      const timeout = setTimeout(() => controller.abort(), 3000);
      let retryAfter = 0;
      try {
        const response = await fetch(url, {
          method: "POST", keepalive: true, signal: controller.signal,
        });
        if (response.ok) return;
        if (!retryStatuses.has(response.status)) break;
        const header = response.headers.get("Retry-After");
        if (header) {
          retryAfter = /^\d+$/.test(header)
            ? Number(header) * 1000 : Date.parse(header) - Date.now();
        }
      } catch {
        // A network failure or attempt timeout is eligible for a bounded retry.
      } finally {
        clearTimeout(timeout);
      }
      if (attempt === retryDelays.length || !pageActive() || retryAfter > 10000) break;
      await new Promise((resolve) => setTimeout(
        resolve, Math.max(retryDelays[attempt], retryAfter || 0),
      ));
    }
    console.warn("Le serveur n’a pas confirmé l’annulation de la recherche.");
  }

  function cancelActiveSearch(message = "") {
    if (!activeSearchController) return;
    activeSearchController.abort();
    if (searchState === "searching" && activeSearchToken) {
      void notifySearchCancellation(activeSearchToken);
    }
    activeSearchToken = null;
    activeSearchController = null;
    searchRequestId += 1;
    setSearchState("cancelled");
    searchStatus.textContent = message;
    searchStatus.className = "search-status";
  }

  function clearSearchMessage() {
    searchStatus.textContent = "";
    searchStatus.className = "search-status";
  }

  let displayedPoint = [point.lat, point.lon];

  function displayLongitude(longitude) {
    const center = map.getCenter().lng;
    return longitude + 360 * Math.round((center - longitude) / 360);
  }

  function syncMapPoint() {
    if (!map) return;
    const longitude = displayLongitude(point.lon);
    if (point.lat === displayedPoint[0] && longitude === displayedPoint[1]) return;
    displayedPoint = [point.lat, longitude];
    marker.setLatLng(displayedPoint);
    radiusCircle.setLatLng(displayedPoint);
  }

  function recenterMap(latitude, longitude, minimumZoom, options) {
    if (!map) return;
    map.setView([latitude, displayLongitude(longitude)], Math.max(map.getZoom(), minimumZoom), options);
  }

  function setPoint(latitude, longitude, { preserveSearch = false, localName = null, geocode = null, mapSelection = false, deferred = !preserveSearch } = {}) {
    if (!preserveSearch) resetSearchState();
    const normalizedLongitude = ((longitude + 180) % 360 + 360) % 360 - 180;
    if (latitude !== point.lat || normalizedLongitude !== point.lon) observationZone = undefined;
    point = { lat: latitude, lon: normalizedLongitude, localName, geocode };
    syncMapPoint();
    document.querySelector("#coordinates").textContent =
      `${point.lat.toFixed(4)}, ${point.lon.toFixed(4)}`;
    renderSelectedDate();
    updatePlaceName(mapSelection);
    return loadObservation({ deferred });
  }

  map?.on("click", (event) => setPoint(event.latlng.lat, event.latlng.lng, { mapSelection: true }));
  map?.on("move", syncMapPoint);
  function updateRadiusTrack() {
    const { value, min, max } = searchRadius;
    searchRadius.style.setProperty("--radius-progress", `${100 * (value - min) / (max - min)}%`);
  }

  updateRadiusTrack();
  searchRadius.addEventListener("input", () => {
    updateRadiusTrack();
    cancelActiveSearch("Recherche annulée car le rayon a changé.");
    searchRadiusValue.value = `${searchRadius.value} km`;
    radiusCircle?.setRadius(Number(searchRadius.value) * 1000);
  });
  searchButton.addEventListener("click", searchBestLocation);
  returnLocationButton.addEventListener("click", () => {
    if (!previousSearchOrigin) return;
    const origin = previousSearchOrigin;
    resetSearchState();
    hasUserSelectedDate = true;
    setPoint(origin.lat, origin.lon, { ...origin, deferred: false });
    recenterMap(origin.lat, origin.lon, 10);
  });
  document.querySelector("#week-previous").addEventListener("click", () => changeWeek(-7));
  document.querySelector("#week-next").addEventListener("click", () => changeWeek(7));
  document.querySelector("#today-button").addEventListener("click", () => selectDate(localDateString(new Date())));

  function showError(message) {
    document.querySelector("#coverage").textContent = message;
    document.querySelector("#coverage").className = "status error";
  }

  function stopPlaceLookup() {
    if (!activeLocationLookup) return;
    const { controller, scheduled, deadline } = activeLocationLookup;
    activeLocationLookup = null;
    clearTimeout(scheduled);
    clearTimeout(deadline);
    controller.abort();
  }

  function placeLabels(data) {
    const address = data.address || {};
    const road = address.road || address.pedestrian || address.path || address.cycleway || address.street;
    const locality = address.city || address.town || address.municipality || address.village || address.hamlet || data.locality;
    const region = address.state || address.region || address.province || address.department || address.county;
    const country = address.country || data.country;
    const seen = new Set();
    function unique(label) {
      const value = label?.trim();
      const key = value?.toLocaleLowerCase("fr");
      if (!key || seen.has(key)) return null;
      seen.add(key);
      return value;
    }
    const displayParts = (data.display_name || "").split(",");
    if (!Object.keys(address).length) {
      return [data.name !== data.locality ? data.name : null, ...displayParts, data.name, locality, country]
        .map(unique).filter(Boolean);
    }
    const street = road ? [road, address.house_number].filter(Boolean).join(" ") : null;
    const feature = data.name !== locality && data.name !== street && data.name !== road ? data.name : null;
    return [
      unique(feature),
      unique(street),
      [unique(address.postcode), unique(locality)].filter(Boolean).join(" "),
      [unique(region), unique(country)].filter(Boolean).join(" · "),
    ].filter(Boolean);
  }

  function updatePlaceName(mapSelection = false) {
    stopPlaceLookup();
    const placeName = document.querySelector("#place-name");
    const administration = document.querySelector("#place-administration");
    const source = document.querySelector("#place-source");
    const status = document.querySelector("#place-status");
    const { lat, lon, localName } = point;
    placeName.textContent = localName || "Point sur la carte";
    administration.textContent = "";
    source.hidden = true;
    status.textContent = "";
    function showPlace(data) {
      const labels = placeLabels(data);
      if (!labels.length) return false;
      placeName.textContent = labels.shift();
      administration.textContent = labels.join("\n");
      source.hidden = data.source !== "OpenStreetMap";
      status.textContent = "Nom approximatif";
      return true;
    }
    if (point.geocode && showPlace(point.geocode)) return;
    if (!mapSelection) return;
    if (mapContainer.dataset?.geocodeEnabled !== "true") {
      status.textContent = "Géocodage désactivé.";
      return;
    }

    status.textContent = "Recherche du nom du lieu…";
    const lookup = { controller: new AbortController() };
    activeLocationLookup = lookup;
    lookup.deadline = setTimeout(() => {
      status.textContent = "Nom du lieu indisponible.";
      stopPlaceLookup();
    }, 3000);
    lookup.scheduled = setTimeout(async () => {
      const params = new URLSearchParams({ lat: lat.toFixed(4), lon: lon.toFixed(4) });
      try {
        const response = await fetch(`/api/v1/location?${params}`, {
          signal: lookup.controller.signal,
        });
        if (!response.ok) throw new Error();
        const data = await response.json();
        if (activeLocationLookup !== lookup) return;
        if (!showPlace(data)) throw new Error();
        point.geocode = data;
      } catch {
        if (activeLocationLookup === lookup) status.textContent = "Nom du lieu indisponible.";
      } finally {
        if (activeLocationLookup === lookup) stopPlaceLookup();
      }
    }, 300);
  }

  function renderSelectedDate() {
    const date = document.querySelector("#selected-date");
    const day = parseDate(selectedDate);
    date.setAttribute("datetime", selectedDate);
    date.textContent = new Intl.DateTimeFormat("fr-CH", {
      timeZone: "UTC", dateStyle: "full",
    }).format(day);
    const zone = document.querySelector("#selected-zone");
    if (!observationZone) {
      zone.textContent = "Fuseau du lieu indisponible";
      return;
    }
    const { name, source } = observationZone;
    if (source === "utc_fallback") {
      zone.textContent = "UTC+00:00 utilisé par défaut";
      return;
    }
    const formatter = new Intl.DateTimeFormat("en", { timeZone: name, timeZoneName: "longOffset" });
    function offsetAt(instant) {
      return formatter.formatToParts(instant).find(({ type }) => type === "timeZoneName").value;
    }
    day.setUTCHours(12);
    const [, sign, hours, minutes, seconds] = /^GMT([+-])(\d{2}):(\d{2})(?::(\d{2}))?$/.exec(offsetAt(day)) || [];
    const offsetMs = sign ? (sign === "-" ? -1 : 1)
      * (Number(hours) * 3600 + Number(minutes) * 60 + Number(seconds || 0)) * 1000 : 0;
    const offset = offsetAt(new Date(day.getTime() - offsetMs)).slice(3) || "+00:00";
    zone.textContent = `${name} · UTC${offset}${source === "offline_approximate" ? " (estimé)" : ""}`;
  }

  function formatTime(value) {
    if (!value) return "—";
    return new Intl.DateTimeFormat("fr-CH", {
      timeZone: timezone,
      hour: "2-digit",
      minute: "2-digit",
    }).format(new Date(value));
  }

  function lunarEventFallback(status) {
    return status === "no_event" ? "Aucun pendant cette journée" : "Calcul indisponible";
  }

  const illuminationFormatter = new Intl.NumberFormat("fr-CH", {
    style: "percent",
    maximumFractionDigits: 0,
  });

  function phaseDisc(phase) {
    const { phase_value: angle, illuminated_fraction: fraction } = phase || {};
    if (!Number.isFinite(angle) || !Number.isFinite(fraction)) return null;
    const disc = document.createElement("canvas");
    disc.width = disc.height = 96;
    disc.setAttribute("aria-hidden", "true");
    const context = disc.getContext("2d");
    if (!context) return null;
    const center = 48;
    const radius = 46;
    context.beginPath();
    context.arc(center, center, radius, 0, 2 * Math.PI);
    context.fillStyle = "#243f55";
    context.fill();
    context.strokeStyle = "#536b7b";
    context.stroke();

    // The illuminated limb is circular. The signed elliptic terminator
    // gives the bright region the fraction returned by Astronomy Engine.
    const waxing = angle < 180;
    const terminator = (waxing ? 1 : -1) * (1 - 2 * fraction);
    context.beginPath();
    context.arc(center, center, radius, -Math.PI / 2, Math.PI / 2, !waxing);
    if (terminator === 0) {
      context.lineTo(center, center - radius);
    } else {
      context.ellipse(center, center, Math.abs(terminator) * radius, radius,
        0, Math.PI / 2, -Math.PI / 2, terminator > 0);
    }
    context.closePath();
    context.fillStyle = "#eaf2f6";
    context.fill();
    return disc;
  }

  function renderSkyTimes(id, times, emptyLabel, title = "") {
    const output = document.getElementById(id);
    output.replaceChildren();
    output.title = title;
    if (!times.length) {
      output.textContent = emptyLabel;
      return;
    }
    const dateFormatter = new Intl.DateTimeFormat("fr-CH", { timeZone: timezone, dateStyle: "medium" });
    for (const value of times) {
      const event = document.createElement("time");
      event.dateTime = value;
      const clock = document.createElement("strong");
      clock.textContent = formatTime(value);
      const date = document.createElement("small");
      date.textContent = dateFormatter.format(new Date(value));
      event.append(clock, date);
      output.append(event);
    }
  }

  function renderLunarPhase(moon) {
    const disc = document.getElementById("moon-disc");
    const graphic = phaseDisc(moon);
    disc.replaceChildren(...(graphic ? [graphic] : []));
    document.getElementById("moon-phase").textContent = moon.phase || "Phase indisponible";
    document.getElementById("moon-illumination").textContent = Number.isFinite(moon.illuminated_fraction)
      ? illuminationFormatter.format(moon.illuminated_fraction) : "";
  }

  function parseDate(value) {
    return new Date(`${value}T00:00:00Z`);
  }

  function dateString(value) {
    return value.toISOString().slice(0, 10);
  }

  function addDays(value, days) {
    const date = parseDate(value);
    date.setUTCDate(date.getUTCDate() + days);
    return dateString(date);
  }

  function startOfWeek(value) {
    const day = parseDate(value).getUTCDay();
    return addDays(value, -((day + 6) % 7));
  }

  function changeWeek(days) {
    calendarGeneration += 1;
    visibleWeekStart = addDays(visibleWeekStart, days);
    renderCalendar();
    loadWeekEvents();
  }

  function selectDate(value) {
    cancelActiveSearch("Recherche annulée car la date a changé.");
    hasUserSelectedDate = true;
    selectedDate = value;
    renderSelectedDate();
    visibleWeekStart = startOfWeek(value);
    renderCalendar();
    loadWeekEvents();
    loadObservation({ deferred: true });
  }

  function formatWeek(start, end) {
    return new Intl.DateTimeFormat("fr-CH", {
      timeZone: "UTC",
      day: "numeric",
      month: "short",
      year: "numeric",
    }).formatRange(parseDate(start), parseDate(end));
  }

  function eventSummaryText(event, shortDescriptions) {
    const {kind, name, description, category} = event;
    const shortDescription = Object.hasOwn(shortDescriptions, description) ? shortDescriptions[description] : description;
    if (kind === "flyby") {
      const passage = name?.match(/^(.+?) passes at (\d+(?:[.,]\d+)?) lunar distances?\.?$/i);
      if (passage) {
        const distance = passage[2].replace(".", ",");
        const unit = Number(passage[2].replace(",", ".")) === 1 ? "distance lunaire" : "distances lunaires";
        return [`Passage de l’astéroïde ${passage[1]}`, `Passage à ${distance} ${unit} de la Terre. Visibilité non garantie.`];
      }
    }
    if (kind === "eclipse") {
      if (/solar eclipse|éclipse solaire/i.test(name)) return ["Éclipse solaire", shortDescription];
      if (/lunar eclipse|éclipse lunaire/i.test(name)) return ["Éclipse lunaire", shortDescription];
    }
    if (kind === "elongation") {
      const planet = /\bmercury\b/i.test(name) ? "Mercure" : /\bvenus\b/i.test(name) ? "Vénus" : null;
      if (planet) {
        const direction = /\beastern\b/i.test(name) ? " est" : /\bwestern\b/i.test(name) ? " ouest" : "";
        return [`Élongation${direction} de ${planet}`, shortDescription];
      }
    }
    return [localizedNames.has(name) ? name : (category || name), shortDescription];
  }

  function renderEventSummary() {
    const summary = document.querySelector("#event-summary");
    summary.replaceChildren();
    if (loadedEventDates.has(selectedDate) || eventsByDate.has(selectedDate)) {
      const events = eventsByDate.get(selectedDate) || [];
      if (!events.length) {
        const message = document.createElement("p");
        message.className = "event-summary-empty";
        const key = `${timezone}:${startOfWeek(selectedDate)}`;
        const status = (weekPresentation?.key === key ? weekPresentation : weekCache.get(key))?.status;
        message.textContent = status === "partial" ? "Couverture astronomique partielle"
          : status === "expired" ? "Données astronomiques expirées"
          : "Aucun événement astronomique particulier";
        summary.append(message);
        return;
      }
      const shortDescriptions = JSON.parse(summary.dataset.shortDescriptions || "{}");
      events.forEach((event) => {
        const [title, text] = eventSummaryText(event, shortDescriptions);
        const card = document.createElement("article");
        card.className = "event-summary-card";
        const heading = document.createElement("div");
        heading.className = "event-summary-heading";
        const icon = document.createElement("span");
        icon.className = "event-summary-icon";
        icon.setAttribute("aria-hidden", "true");
        icon.textContent = event.icon;
        const name = document.createElement("h3");
        name.textContent = title;
        heading.append(icon, name);
        const description = document.createElement("p");
        description.textContent = text;
        card.append(heading, description);
        summary.append(card);
      });
      return;
    }
    if (weekErrors.has(visibleWeekStart) && startOfWeek(selectedDate) === visibleWeekStart) {
      const message = document.createElement("p");
      message.className = "event-summary-error";
      message.textContent = "Événements astronomiques indisponibles pour le moment.";
      summary.append(message);
      return;
    }
    const message = document.createElement("p");
    message.className = "event-summary-loading";
    message.textContent = "Chargement des événements astronomiques…";
    summary.append(message);
  }

  const calendarDays = document.querySelector("#calendar-days");
  const localizedNames = new Set(JSON.parse(calendarDays.dataset.localizedNames));
  const localizedPlanets = JSON.parse(calendarDays.dataset.localizedPlanets);
  for (const planet of localizedPlanets) {
    localizedNames.add(`Opposition de ${planet}`);
    for (const otherPlanet of localizedPlanets) {
      localizedNames.add(`Conjonction de ${planet} et ${otherPlanet}`);
    }
  }

  function renderCalendar() {
    const focusedDate = document.activeElement?.dataset?.calendarDate;
    calendarDays.replaceChildren();
    const weekEnd = addDays(visibleWeekStart, 6);
    document.querySelector("#week-label").textContent = formatWeek(visibleWeekStart, weekEnd);
    const weekdayFormatter = new Intl.DateTimeFormat("fr-CH", {
      timeZone: "UTC",
      weekday: "short",
    });
    const today = localDateString(new Date());
    const phases = phaseWeeks.get(`${timezone}:${visibleWeekStart}`);

    for (let offset = 0; offset < 7; offset += 1) {
      const value = addDays(visibleWeekStart, offset);
      const date = parseDate(value);
      const button = document.createElement("button");
      button.type = "button";
      button.className = "calendar-day";
      if (value === selectedDate) button.classList.add("selected");
      if (value === today) button.classList.add("today");
      button.dataset.calendarDate = value;
      button.setAttribute("aria-pressed", String(value === selectedDate));
      const dateLabel = new Intl.DateTimeFormat("fr-CH", {
        timeZone: "UTC",
        dateStyle: "full",
      }).format(date);
      const phase = phases?.[value];
      const heading = document.createElement("span");
      heading.className = "calendar-day-heading";
      const weekday = document.createElement("span");
      weekday.className = "calendar-weekday";
      weekday.textContent = weekdayFormatter.format(date);
      const dayNumber = document.createElement("span");
      dayNumber.className = "calendar-date";
      dayNumber.textContent = new Intl.DateTimeFormat("fr-CH", {
        timeZone: "UTC",
        day: "numeric",
      }).format(date);
      const lunar = document.createElement("span");
      lunar.className = "calendar-phase";
      const graphic = phaseDisc(phase);
      if (graphic) lunar.append(graphic);
      else if (phases) lunar.title = "Phase lunaire indisponible";
      heading.append(weekday, lunar, dayNumber);
      button.append(heading);

      const eventList = document.createElement("span");
      eventList.className = "calendar-event-list";
      const events = eventsByDate.get(value) || [];
      const eventNames = [];
      for (const event of events) {
        const name = event.name || event.category;
        if (name) eventNames.push(name);
        if (!event.icon) continue;
        const icon = document.createElement("span");
        icon.className = "calendar-event-icon";
        icon.setAttribute("aria-hidden", "true");
        icon.textContent = event.icon;
        if (name) icon.title = name;
        eventList.append(icon);
      }
      button.setAttribute("aria-label", [dateLabel, ...eventNames].join(", "));
      if (eventNames.length) button.title = eventNames.join(" · ");
      button.append(eventList);
      button.addEventListener("click", () => selectDate(value));
      calendarDays.append(button);
      if (focusedDate === value && typeof button.focus === "function") button.focus();
    }
    const status = document.querySelector("#calendar-status");
    const key = `${timezone}:${visibleWeekStart}`;
    const state = (weekPresentation?.key === key ? weekPresentation : weekCache.get(key))?.status;
    status.textContent = weekErrors.has(visibleWeekStart)
      ? "Événements indisponibles — réessayez en changeant de semaine."
      : state === "partial" ? "Couverture astronomique partielle."
      : state === "expired" ? "Données astronomiques expirées." : "";
    status.className = `calendar-status${weekErrors.has(visibleWeekStart) ? " error" : ""}`;
    const calendarAttribution = document.querySelector("#calendar-attribution");
    const source = (weekPresentation?.attribution || (weekCache.get(key) || {}).attribution);
    calendarAttribution.textContent = source?.name ? `Source : ${source.name}` : "";
    if (source?.url) {
      calendarAttribution.textContent = "Source : ";
      const link = document.createElement("a");
      link.href = source.url;
      link.textContent = source.name || source.url;
      calendarAttribution.append(link);
    }
    renderEventSummary();
  }

  function applyCalendarWeek(weekStart, snapshot) {
    clearTimeout(weekExpiryTimer);
    const key = `${timezone}:${weekStart}`;
    const expired = snapshot.expires <= Date.now();
    weekPresentation = { ...snapshot, status: expired ? "expired" : snapshot.status, key };
    const remaining = snapshot.expires - Date.now();
    if (!expired && snapshot.status === "complete" && remaining > 0 && remaining <= 2147483647) {
      weekExpiryTimer = setTimeout(() => {
        if (weekPresentation?.key !== key || visibleWeekStart !== weekStart) return;
        weekPresentation.status = "expired";
        renderCalendar();
      }, remaining);
    }
    for (let day = 0; day < 7; day += 1) {
      const date = addDays(weekStart, day);
      eventsByDate.set(date, []);
      loadedEventDates.add(date);
    }
    for (const event of snapshot.events) {
      eventsByDate.get(event.date)?.push(event);
    }
    weekErrors.delete(weekStart);
    renderCalendar();
  }

  function utcMidnight(date, zone) {
    const nominal = Date.parse(`${date}T00:00:00Z`);
    const format = new Intl.DateTimeFormat("en-CA", {
      timeZone: zone, year: "numeric", month: "2-digit", day: "2-digit",
      hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23",
    });
    function wallTime(instant) {
      const parts = Object.fromEntries(format.formatToParts(instant).map(({type, value}) => [type, value]));
      return Date.parse(`${parts.year}-${parts.month}-${parts.day}T${parts.hour}:${parts.minute}:${parts.second}Z`);
    }
    // Probe both sides of a possible offset transition. Missing midnights
    // fall back to the server. Ambiguous midnights use the first occurrence.
    const candidates = [nominal - 86400000, nominal, nominal + 86400000]
      .map(instant => nominal - (wallTime(instant) - instant))
      .filter(instant => wallTime(instant) === nominal);
    return Math.min(...candidates);
  }

  function reuseWeek(start, zone) {
    if (!utcWeeks.size) return null;
    let left, right;
    try {
      left = utcMidnight(start, zone) / 1000;
      right = utcMidnight(addDays(start, 7), zone) / 1000;
    } catch {
      return null;
    }
    if (!Number.isFinite(left) || !Number.isFinite(right)) return null;
    const now = Date.now() / 1000;
    for (const window of [...utcWeeks.values()].reverse()) {
      let expiry = Infinity;
      const complete = ["computed", "showers", "flybys"].every(family => {
        let covered = left;
        for (const [a, b, until] of [...(window.coverage[family] || [])].sort(([a], [b]) => a - b)) {
          if (until <= now || b <= covered || a > covered) continue;
          covered = b;
          expiry = Math.min(expiry, until);
          if (covered >= right) return true;
        }
        return false;
      });
      if (complete) {
        const events = window.events.filter(event => {
          const instant = Date.parse(event.time) / 1000;
          return left <= instant && instant < right;
        }).map(event => ({ ...event, date: localDateString(new Date(event.time), zone) }));
        return { events, status: "complete", expires: expiry * 1000 };
      }
    }
    return null;
  }

  async function loadWeekPhases(weekStart, zone) {
    const key = `${zone}:${weekStart}`;
    if (phaseWeeks.has(key) || phasePending.has(key)) return;
    phasePending.add(key);
    try {
      const params = new URLSearchParams({ from: weekStart, timezone: zone });
      const response = await fetch(`/api/v1/lunar-phases?${params}`);
      if (!response.ok) return;
      const { phases } = await response.json();
      if (!phases) return;
      phaseWeeks.set(key, phases);
      if (phaseWeeks.size > 24) phaseWeeks.delete(phaseWeeks.keys().next().value);
      if (zone === timezone && weekStart === visibleWeekStart) renderCalendar();
    } catch {
      // Calendar events and the observation remain independent of this response.
    } finally {
      phasePending.delete(key);
    }
  }

  async function loadWeekEvents() {
    const weekStart = visibleWeekStart;
    const requestTimezone = timezone;
    void loadWeekPhases(weekStart, requestTimezone);
    const generation = calendarGeneration;
    const cacheKey = `${requestTimezone}:${weekStart}`;
    const cached = weekCache.get(cacheKey);
    if (cached && cached.expires > Date.now()) {
      applyCalendarWeek(weekStart, cached);
      return;
    }
    const reused = reuseWeek(weekStart, requestTimezone);
    if (reused) {
      applyCalendarWeek(weekStart, reused);
      return;
    }
    if (cached || weekPresentation?.key === cacheKey) {
      weekCache.delete(cacheKey);
      weekPresentation = null;
      for (let day = 0; day < 7; day += 1) {
        loadedEventDates.delete(addDays(weekStart, day));
        eventsByDate.delete(addDays(weekStart, day));
      }
    }
    if (weekPending.get(cacheKey) === generation) return;
    weekPending.set(cacheKey, generation);
    renderCalendar();
    const params = new URLSearchParams({ from: weekStart, to: addDays(weekStart, 6), timezone: requestTimezone, utc_window: "1" });
    try {
      const response = await fetch(`/api/v1/events?${params}`);
      if (!response.ok) throw new Error("Événements indisponibles");
      const data = await response.json();
      if (weekPending.get(cacheKey) !== generation) return;
      if (data.calendar?.status === "complete" && data.calendar.reusable !== false
          && data.utc_window?.coverage && Array.isArray(data.utc_window.events)) {
        utcWeeks.set(cacheKey, data.utc_window);
        if (utcWeeks.size > 24) utcWeeks.delete(utcWeeks.keys().next().value);
      }
      if (generation !== calendarGeneration) return;
      const snapshot = {
        events: Array.isArray(data.events) ? data.events : [],
        status: data.calendar?.status || "complete",
        expires: data.calendar ? data.calendar.expires_at * 1000 : Date.now() + 60000,
        attribution: data.attribution || data.calendar?.attribution || null,
      };
      if (snapshot.status !== "expired" && data.calendar?.reusable !== false) weekCache.set(cacheKey, snapshot);
      if (weekCache.size > 24) weekCache.delete(weekCache.keys().next().value);
      if (weekStart === visibleWeekStart) applyCalendarWeek(weekStart, snapshot);
    } catch (error) {
      if (generation !== calendarGeneration) return;
      weekErrors.set(weekStart, error);
      if (weekStart === visibleWeekStart) renderCalendar();
    } finally {
      if (weekPending.get(cacheKey) === generation) weekPending.delete(cacheKey);
    }
  }

  function updateTimezone(nextTimezone, { adjustDate = true } = {}) {
    if (typeof nextTimezone !== "string" || nextTimezone === timezone) return false;
    timezone = nextTimezone;
    calendarGeneration += 1;
    clearSearchMessage();
    weekPresentation = null;
    clearTimeout(weekExpiryTimer);
    eventsByDate.clear();
    loadedEventDates.clear();
    weekErrors.clear();

    let dateChanged = false;
    if (!hasUserSelectedDate && adjustDate) {
      const locationDate = localDateString(new Date(), timezone);
      dateChanged = locationDate !== selectedDate;
      if (dateChanged) cancelActiveSearch("Recherche annulée car la date a changé.");
      selectedDate = locationDate;
    }
    visibleWeekStart = startOfWeek(selectedDate);
    renderCalendar();
    return { dateChanged, events: loadWeekEvents() };
  }

  function renderChart(forecast) {
    const chart = document.querySelector("#chart");
    chart.replaceChildren();
    if (!forecast.hours.length) {
      chart.innerHTML = '<p class="empty-state">Aucune heure de prévision disponible pour cette nuit.</p>';
      return;
    }
    forecast.hours.forEach((hour, index) => {
      const wrapper = document.createElement("div");
      wrapper.className = "chart-column";
      wrapper.setAttribute("role", "listitem");
      const current = Date.parse(hour.time);
      const next = index + 1 < forecast.hours.length ? Date.parse(forecast.hours[index + 1].time) : NaN;
      const previous = index > 0 ? Date.parse(forecast.hours[index - 1].time) : NaN;
      const seconds = Number.isFinite(next - current) && next > current
        ? (next - current) / 1000
        : Number.isFinite(current - previous) && current > previous ? (current - previous) / 1000 : 3600;
      wrapper.style.flexGrow = String(Math.max(1, seconds / 3600));
      wrapper.title = `Intervalle de prévision : ${seconds / 3600} h`;
      const value = hour.clear_sky;
      const localLabel = formatTime(hour.time);
      const utcLabel = new Intl.DateTimeFormat("fr-CH", { timeZone: "UTC", hour: "2-digit", minute: "2-digit" }).format(new Date(hour.time));
      wrapper.setAttribute("aria-label", `${localLabel} (UTC ${utcLabel}) : ${value === null ? "donnée indisponible" : `${value}% de ciel dégagé`}${hour.precipitation_mm != null ? `, ${hour.precipitation_mm} mm de précipitations` : ""}`);
      const bar = document.createElement("div");
      bar.className = `chart-bar${value === null ? " unavailable" : ""}`;
      bar.style.height = value === null ? "6px" : `${Math.max(value, 3)}%`;
      bar.title = value === null ? "Donnée indisponible" : `${value}% de ciel dégagé`;
      if (hour.precipitation_mm != null) bar.title += ` · Précipitations ${hour.precipitation_mm} mm`;
      if (hour.relative_humidity != null) bar.title += ` · Humidité ${hour.relative_humidity}%`;
      const label = document.createElement("span");
      if (forecast.source === "met_norway") {
        label.textContent = formatTime(hour.time);
      } else {
        label.textContent = new Intl.DateTimeFormat("fr-CH", {
          timeZone: timezone,
          hour: "2-digit",
          ...(hour.time.slice(14, 16) !== "00" ? { minute: "2-digit" } : {}),
        }).format(new Date(hour.time));
      }
      if (label.textContent.length > 4) wrapper.className += " chart-column-wide";
      wrapper.append(bar, label);
      chart.append(wrapper);
    });
  }

  function renderObservation(data) {
    const solarTitle = data.night.source === "local" ? "Calcul local" : "";
    for (const name of ["sunset", "sunrise"]) {
      const value = data.night[name];
      const noEvent = data.night.status === "polar_day" || data.night.status === "polar_night";
      renderSkyTimes(name, value ? [value] : [], noEvent ? "Aucun pendant cette période" : "Horaire indisponible", solarTitle);
    }
    for (const name of ["moonset", "moonrise"]) {
      const times = data.moon[name];
      const status = data.moon[`${name}_status`];
      renderSkyTimes(name, status === "available" ? times : [], lunarEventFallback(status),
        "Horaires calculés localement sur la journée civile");
    }
    renderLunarPhase(data.moon);
    weatherUnavailable = data.forecast.status === "unavailable";
    const metFallback = data.forecast.source === "met_norway";
    searchBlockedByWeather = weatherUnavailable || metFallback || data.forecast.stale === true;
    setSearchState(searchState);
    renderChart(data.forecast);
    let coverageMessage;
    if (metFallback) {
      const steps = data.forecast.sample_steps_seconds.map(seconds => `${seconds / 3600} h`).join(" / ");
      coverageMessage = steps ? `Prévisions de secours, pas observés ${steps}.` : "Prévisions de secours.";
      coverageMessage += " Visibilité et couches nuageuses indisponibles.";
    } else if (weatherUnavailable) {
      coverageMessage = "Prévisions météo indisponibles.";
    } else if (data.night.status === "polar_day") {
      coverageMessage = "Jour polaire : aucune nuit astronomique à analyser à cette date.";
    } else if (data.night.status === "polar_night") {
      coverageMessage = `Nuit polaire — ${data.forecast.available_hours}/${data.forecast.expected_hours} heures de prévisions disponibles.`;
    } else if (data.night.status === "unavailable") {
      coverageMessage = data.night.sunset || data.night.sunrise
        ? "Horaires solaires partiels pour cette date."
        : "Les horaires solaires ne sont pas disponibles pour cette date.";
    } else if (data.forecast.status === "complete") {
      coverageMessage = `${data.forecast.available_hours} heures couvertes par les prévisions.`;
    } else {
      coverageMessage = `Couverture partielle : ${data.forecast.available_hours}/${data.forecast.expected_hours} heures disponibles.`;
    }
    if (data.forecast.quality_coverage_complete === false || data.forecast.quality_available_intervals < data.forecast.quality_expected_intervals) {
      coverageMessage += " Qualité astronomique partiellement disponible.";
    }
    if (data.forecast.source === "open_meteo") coverageMessage += " Source Open-Meteo.";
    if (data.night.source === "local") coverageMessage += " Horaires solaires calculés localement.";
    if (data.timezone_source === "utc_fallback") coverageMessage += " Horaires en UTC.";
    if (data.timezone_source === "offline_approximate") coverageMessage += " Fuseau estimé.";
    const freshness = data.forecast.stale
      ? `Prévision expirée en cache, récupérée il y a ${Math.floor(data.forecast.age_seconds / 60)} min.`
      : metFallback ? `Prévision fraîche, vérifiée il y a ${Math.floor(data.forecast.age_seconds / 60)} min.` : "";
    if (freshness) coverageMessage += ` ${freshness}`;
    const coverage = document.querySelector("#coverage");
    coverage.textContent = coverageMessage;
    if (data.forecast.attribution?.url) {
      const provider = document.createElement("a");
      provider.href = data.forecast.attribution.url;
      provider.textContent = data.forecast.attribution.name;
      const license = document.createElement("a");
      license.href = data.forecast.attribution.license;
      license.textContent = "CC BY 4.0";
      coverage.append(metFallback ? " Données adaptées de " : " Données de ", provider, " · ", license, ".");
    }
    if (data.night.attribution?.url) coverage.append(" Calculs locaux : Astronomy Engine.");
    if (data.moon.attribution?.url) {
      const moonProvider = document.createElement("a");
      moonProvider.href = data.moon.attribution.url;
      moonProvider.textContent = data.moon.attribution.name;
      coverage.append(" Lune : ", moonProvider, ".");
    }
    document.querySelector("#coverage").className =
      `status${data.forecast.status === "complete" && !data.forecast.stale && data.night.status !== "polar_day" ? "" : " warning"}`;

    const recommendation = data.recommendation;
    document.querySelector("#recommendation-time").textContent = recommendation
      ? `${formatTime(recommendation.start)} – ${formatTime(recommendation.end)}`
      : metFallback ? "Score complet indisponible"
        : weatherUnavailable ? "Prévisions indisponibles" : "Aucun créneau ne répond aux critères";
    document.querySelector("#recommendation-explanation").textContent =
      metFallback ? "Recherche indisponible sans prévisions Open-Meteo fraîches."
        : freshness || recommendation?.explanation || (weatherUnavailable
        ? data.forecast.error?.code === "quota" ? "Limite météo temporairement atteinte." : "Les horaires restent disponibles selon les sources."
        : "Essayez une autre nuit ou un autre lieu.");
    const apiUrl = new URL("/api/v1/observation", window.location.origin);
    apiUrl.searchParams.set("lat", point.lat.toFixed(4));
    apiUrl.searchParams.set("lon", point.lon.toFixed(4));
    apiUrl.searchParams.set("date", selectedDate);
    const apiLink = document.querySelector("#api-link");
    apiLink.href = apiUrl;
    apiLink.hidden = false;
  }

  function loadObservation({ deferred = false } = {}) {
    const query = new URLSearchParams({
      lat: point.lat.toFixed(4),
      lon: point.lon.toFixed(4),
      date: selectedDate,
    }).toString();
    if (activeObservation?.query === query) {
      if (!deferred && activeObservation.timer !== undefined) activeObservation.send();
      return activeObservation.promise;
    }
    if (activeObservation) {
      clearTimeout(activeObservation.timer);
      activeObservation.controller.abort();
      activeObservation.finish(false);
    }
    const job = { query, controller: new AbortController() };
    job.promise = new Promise(resolve => { job.finish = resolve; });
    job.send = async () => {
      clearTimeout(job.timer);
      job.timer = undefined;
      const rendered = await fetchObservation(job);
      if (activeObservation === job) activeObservation = null;
      job.finish(rendered);
    };
    activeObservation = job;
    weatherUnavailable = false;
    searchBlockedByWeather = false;
    setSearchState(searchState);
    for (const id of ["sunset", "sunrise", "moonset", "moonrise"]) {
      renderSkyTimes(id, [], "Chargement…");
    }
    renderLunarPhase({ phase: "Chargement…" });
    document.querySelector("#chart").replaceChildren();
    document.querySelector("#api-link").hidden = true;
    document.querySelector("#recommendation-time").textContent = "Chargement des prévisions…";
    document.querySelector("#recommendation-explanation").textContent = "";
    document.querySelector("#coverage").textContent = "Chargement des sources…";
    document.querySelector("#coverage").className = "status";
    if (deferred) job.timer = setTimeout(job.send, observationDelay);
    else job.send();
    return job.promise;
  }

  async function fetchObservation(job) {
    try {
      const response = await fetch(`/api/v1/observation?${job.query}`, { signal: job.controller.signal });
      const data = await response.json();
      if (activeObservation !== job) return false;
      if (!response.ok) throw new Error(data.detail || data.error || "Erreur de chargement.");
      const calendar = updateTimezone(data.timezone, {
        adjustDate: data.timezone_source !== "utc_fallback",
      });
      observationZone = data.timezone ? { name: data.timezone, source: data.timezone_source } : undefined;
      renderSelectedDate();
      if (calendar?.dateChanged) {
        activeObservation = null;
        return loadObservation();
      }
      renderObservation(data);
      return true;
    } catch (error) {
      if (activeObservation === job) {
        document.querySelector("#recommendation-time").textContent = "Prévisions indisponibles";
        for (const id of ["sunset", "sunrise", "moonset", "moonrise"]) {
          renderSkyTimes(id, [], "Horaire indisponible");
        }
        renderLunarPhase({});
        showError(`Prévisions indisponibles : ${error.message}`);
      }
      return false;
    }
  }

  async function searchBestLocation() {
    if (searchState === "searching" || searchState === "applying") return;
    if (searchBlockedByWeather) {
      searchStatus.textContent = "Recherche indisponible sans prévisions Open-Meteo fraîches.";
      searchStatus.className = "search-status error";
      return;
    }
    const origin = { ...point };
    const requestedDate = selectedDate;
    const radiusKm = Number(searchRadius.value);
    const requestId = ++searchRequestId;
    const controller = new AbortController();
    activeSearchController = controller;
    activeSearchToken = Array.from(crypto.getRandomValues(new Uint8Array(16)),
      (value) => value.toString(16).padStart(2, "0")).join("");
    setSearchState("searching");
    let finalState = "error";
    searchStatus.textContent = "Analyse des prévisions dans le rayon sélectionné…";
    searchStatus.className = "search-status";

    if (activeObservation?.timer !== undefined) activeObservation.send();
    const query = new URLSearchParams({
      lat: origin.lat.toFixed(4),
      lon: origin.lon.toFixed(4),
      date: requestedDate,
      radius_km: String(radiusKm),
      search_id: activeSearchToken,
    });

    try {
      const response = await fetch(`/api/v1/best-location?${query}`, {
        signal: controller.signal,
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || data.error || "Erreur de recherche.");
      }
      if (
        requestId !== searchRequestId
        || point.lat !== origin.lat
        || point.lon !== origin.lon
        || selectedDate !== requestedDate
        || Number(searchRadius.value) !== radiusKm
      ) {
        return;
      }

      if (data.status === "better_found" && data.best_location) {
        const { latitude, longitude } = data.best_location;
        if (!Number.isFinite(latitude) || Math.abs(latitude) > 90
          || !Number.isFinite(longitude) || Math.abs(longitude) > 180
          || !Number.isFinite(data.best_location.distance_km)
          || !Number.isFinite(data.improvement?.estimated_quality_hours ?? data.improvement?.estimated_clear_hours)) {
          throw new Error("Emplacement proposé invalide.");
        }
        previousSearchOrigin = origin;
        returnLocationButton.hidden = false;
        hasUserSelectedDate = true;
        setSearchState("applying");
        const updates = setPoint(
          latitude,
          longitude,
          { preserveSearch: true },
        );
        recenterMap(point.lat, point.lon, 10, { animate: false });
        const observation = await updates;
        if (requestId !== searchRequestId) return;
        if (observation === false) {
          throw new Error("Lieu sélectionné, mais certaines données sont indisponibles.");
        }
        finalState = "success";
        const distance = data.best_location.distance_km.toFixed(1);
        const quality = data.improvement.estimated_quality_hours;
        const improvement = (quality ?? data.improvement.estimated_clear_hours).toFixed(2);
        const metric = quality == null ? "h de ciel dégagé" : "h équiv. de qualité astronomique";
        searchStatus.textContent =
          `${distance} km · gain estimé : +${improvement} ${metric}${data.partial ? " · Recherche partielle" : ""}`;
        searchStatus.className = "search-status";
      } else {
        finalState = data.status === "weather_unavailable" ? "error" : "no_result";
        clearSearchMessage();
        searchStatus.textContent = data.message;
        searchStatus.className = `search-status${data.status === "weather_unavailable" ? " error" : ""}`;
      }
    } catch (error) {
      if (error.name === "AbortError") return;
      if (requestId !== searchRequestId) return;
      searchStatus.textContent = error.message === "Lieu sélectionné, mais certaines données sont indisponibles."
        ? error.message : "Recherche indisponible. Réessayez dans un instant.";
      searchStatus.className = "search-status error";
    } finally {
      if (requestId === searchRequestId) {
        activeSearchController = null;
        activeSearchToken = null;
        setSearchState(finalState);
      }
    }
  }

  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState !== "visible") cancellationActivity += 1;
  });
  window.addEventListener("pagehide", () => {
    pageLeaving = true;
    stopPlaceLookup();
    stopMapResize();
    cancellationActivity += 1;
    cancelActiveSearch();
  });
  window.addEventListener("pageshow", () => {
    pageLeaving = false;
    startMapResize();
  });

  let mapSize = map ? [mapContainer.clientWidth, mapContainer.clientHeight] : null;
  let resizeObserver;
  let resizeFrame;
  let resizeActive = false;

  function scheduleMapResize() {
    if (resizeFrame !== undefined) return;
    resizeFrame = requestAnimationFrame(() => {
      resizeFrame = undefined;
      const size = [mapContainer.clientWidth, mapContainer.clientHeight];
      if (size[0] === mapSize[0] && size[1] === mapSize[1]) return;
      mapSize = size;
      map.invalidateSize({ pan: false });
    });
  }

  function startMapResize() {
    if (!map || resizeActive) return;
    resizeActive = true;
    if ("ResizeObserver" in window) {
      resizeObserver = new ResizeObserver(scheduleMapResize);
      resizeObserver.observe(mapContainer);
    } else {
      window.addEventListener("resize", scheduleMapResize);
    }
    if (mapContainer.clientWidth !== mapSize[0] || mapContainer.clientHeight !== mapSize[1]) {
      scheduleMapResize();
    }
  }

  function stopMapResize() {
    if (!resizeActive) return;
    resizeActive = false;
    if (resizeObserver) {
      resizeObserver.disconnect();
      resizeObserver = undefined;
    } else {
      window.removeEventListener("resize", scheduleMapResize);
    }
    if (resizeFrame !== undefined) {
      cancelAnimationFrame(resizeFrame);
      resizeFrame = undefined;
    }
  }

  startMapResize();

  renderSelectedDate();
  renderCalendar();
  loadWeekEvents();
  updatePlaceName();
  loadObservation();
})();
