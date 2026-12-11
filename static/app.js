(() => {
  const defaultPoint = { lat: 46.2044, lon: 6.1432 };
  const map = L.map("map", { zoomControl: false, worldCopyJump: true })
    .setView([defaultPoint.lat, defaultPoint.lon], 8);
  L.control.zoom({ position: "topright" }).addTo(map);
  L.control.scale({ position: "bottomleft", metric: true, imperial: false }).addTo(map);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    referrerPolicy: "strict-origin-when-cross-origin",
    attribution:
      '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>',
  }).addTo(map);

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
  const marker = L.marker([point.lat, point.lon]).addTo(map);
  const searchRadius = document.querySelector("#search-radius");
  const searchRadiusValue = document.querySelector("#search-radius-value");
  const searchButton = document.querySelector("#search-button");
  const searchStatus = document.querySelector("#search-status");
  const returnLocationButton = document.querySelector("#return-location");
  const radiusCircle = L.circle([point.lat, point.lon], {
    radius: Number(searchRadius.value) * 1000,
    color: "#31556a",
    weight: 1,
    fillColor: "#4b8db0",
    fillOpacity: 0.16,
    interactive: false,
  }).addTo(map);
  let activeRequest = 0;
  let activeLocationRequest = 0;
  let searchState = "idle";
  let searchRequestId = 0;
  let activeSearchController = null;
  let activeSearchToken = null;
  let cancellationActivity = 0;
  let pageLeaving = false;
  let previousSearchOrigin = null;
  const weekCache = new Map();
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
    searchButton.disabled = busy;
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

  function setPoint(latitude, longitude, { preserveSearch = false } = {}) {
    if (!preserveSearch) resetSearchState();
    const normalizedLongitude = ((longitude + 180) % 360 + 360) % 360 - 180;
    point = { lat: latitude, lon: normalizedLongitude };
    marker.setLatLng([point.lat, point.lon]);
    radiusCircle.setLatLng([point.lat, point.lon]);
    document.querySelector("#coordinates").textContent =
      `${point.lat.toFixed(4)}, ${point.lon.toFixed(4)}`;
    return Promise.all([loadPlaceName(point.lat, point.lon), loadObservation()]);
  }

  map.on("click", (event) => setPoint(event.latlng.lat, event.latlng.lng));
  function updateRadiusTrack() {
    const { value, min, max } = searchRadius;
    searchRadius.style.setProperty("--radius-progress", `${100 * (value - min) / (max - min)}%`);
  }

  updateRadiusTrack();
  searchRadius.addEventListener("input", () => {
    updateRadiusTrack();
    cancelActiveSearch("Recherche annulée car le rayon a changé.");
    searchRadiusValue.value = `${searchRadius.value} km`;
    radiusCircle.setRadius(Number(searchRadius.value) * 1000);
  });
  searchButton.addEventListener("click", searchBestLocation);
  returnLocationButton.addEventListener("click", () => {
    if (!previousSearchOrigin) return;
    const origin = previousSearchOrigin;
    resetSearchState();
    hasUserSelectedDate = true;
    setPoint(origin.lat, origin.lon);
    map.setView([origin.lat, origin.lon], Math.max(map.getZoom(), 10));
  });
  document.querySelector("#week-previous").addEventListener("click", () => changeWeek(-7));
  document.querySelector("#week-next").addEventListener("click", () => changeWeek(7));
  document.querySelector("#today-button").addEventListener("click", () => selectDate(localDateString(new Date())));
  document.querySelector("#locate-button").addEventListener("click", () => {
    if (!navigator.geolocation) {
      showError("La géolocalisation n’est pas disponible dans ce navigateur.");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        map.setView([coords.latitude, coords.longitude], 10);
        setPoint(coords.latitude, coords.longitude);
      },
      () => showError("Position refusée ou indisponible. Cliquez sur la carte pour choisir un lieu."),
      { enableHighAccuracy: false, timeout: 10000 },
    );
  });

  function showError(message) {
    document.querySelector("#coverage").textContent = message;
    document.querySelector("#coverage").className = "status error";
  }

  async function loadPlaceName(latitude, longitude) {
    const requestId = ++activeLocationRequest;
    const placeName = document.querySelector("#place-name");
    placeName.textContent = "Recherche du lieu…";
    const params = new URLSearchParams({
      lat: latitude.toFixed(4),
      lon: longitude.toFixed(4),
    });
    try {
      const response = await fetch(`/api/v1/location?${params}`);
      const data = await response.json();
      if (requestId !== activeLocationRequest) return;
      if (!response.ok) throw new Error(data.detail || data.error || "Erreur de recherche.");
      const labels = [data.name, data.locality, data.country].filter(
        (label, index, labels) => label && labels.indexOf(label) === index,
      );
      placeName.textContent = labels.length ? labels.join(" - ") : "Lieu non identifié";
    } catch {
      if (requestId === activeLocationRequest) {
        placeName.textContent = "Nom du lieu indisponible";
      }
      return false;
    }
  }

  function formatTime(value) {
    if (!value) return "—";
    return new Intl.DateTimeFormat("fr-CH", {
      timeZone: timezone,
      hour: "2-digit",
      minute: "2-digit",
    }).format(new Date(value));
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
    visibleWeekStart = addDays(visibleWeekStart, days);
    renderCalendar();
    loadWeekEvents();
  }

  function selectDate(value) {
    cancelActiveSearch("Recherche annulée car la date a changé.");
    hasUserSelectedDate = true;
    selectedDate = value;
    visibleWeekStart = startOfWeek(value);
    renderCalendar();
    loadWeekEvents();
    loadObservation();
  }

  function formatWeek(start, end) {
    return new Intl.DateTimeFormat("fr-CH", {
      timeZone: "UTC",
      day: "numeric",
      month: "short",
      year: "numeric",
    }).formatRange(parseDate(start), parseDate(end));
  }

  function renderEventSummary() {
    const summary = document.querySelector("#event-summary");
    summary.replaceChildren();
    document.querySelector("#event-summary-date").textContent = selectedDate
      ? `Événements — ${new Intl.DateTimeFormat("fr-CH", {
        timeZone: "UTC",
        weekday: "long",
        day: "numeric",
        month: "long",
      }).format(parseDate(selectedDate))}`
      : "";
    if (loadedEventDates.has(selectedDate)) {
      const events = eventsByDate.get(selectedDate) || [];
      if (!events.length) {
        const message = document.createElement("p");
        message.className = "event-summary-empty";
        message.textContent = "Aucun événement astronomique particulier";
        summary.append(message);
        return;
      }
      events.forEach((event) => {
        const card = document.createElement("article");
        card.className = "event-summary-card";
        const heading = document.createElement("div");
        heading.className = "event-summary-heading";
        const icon = document.createElement("span");
        icon.className = "event-summary-icon";
        icon.setAttribute("aria-hidden", "true");
        icon.textContent = event.icon;
        const name = document.createElement("h3");
        name.textContent = event.name;
        heading.append(icon, name);
        const description = document.createElement("p");
        description.textContent = event.description;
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
    calendarDays.replaceChildren();
    const weekEnd = addDays(visibleWeekStart, 6);
    document.querySelector("#week-label").textContent = formatWeek(visibleWeekStart, weekEnd);
    const weekdayFormatter = new Intl.DateTimeFormat("fr-CH", {
      timeZone: "UTC",
      weekday: "short",
    });
    const today = localDateString(new Date());

    for (let offset = 0; offset < 7; offset += 1) {
      const value = addDays(visibleWeekStart, offset);
      const date = parseDate(value);
      const button = document.createElement("button");
      button.type = "button";
      button.className = "calendar-day";
      if (value === selectedDate) button.classList.add("selected");
      if (value === today) button.classList.add("today");
      button.setAttribute("role", "gridcell");
      button.setAttribute("aria-pressed", String(value === selectedDate));
      button.setAttribute("aria-label", new Intl.DateTimeFormat("fr-CH", {
        timeZone: "UTC",
        dateStyle: "full",
      }).format(date));
      const heading = document.createElement("span");
      heading.className = "calendar-day-heading";
      const weekday = document.createElement("span");
      weekday.className = "calendar-weekday";
      weekday.textContent = weekdayFormatter.format(date).replace(".", "");
      const dayNumber = document.createElement("span");
      dayNumber.className = "calendar-date";
      dayNumber.textContent = new Intl.DateTimeFormat("fr-CH", {
        timeZone: "UTC",
        day: "numeric",
      }).format(date);
      heading.append(weekday, dayNumber);
      button.append(heading);

      const eventList = document.createElement("span");
      eventList.className = "calendar-event-list";
      const events = eventsByDate.get(value) || [];
      events.slice(0, 2).forEach((event) => {
        const line = document.createElement("span");
        line.className = "calendar-event-line";
        const icon = document.createElement("span");
        icon.className = "calendar-event-icon";
        icon.setAttribute("aria-hidden", "true");
        icon.textContent = event.icon;
        const name = document.createElement("span");
        name.className = "calendar-event-name";
        name.textContent = localizedNames.has(event.name) ? event.name : event.category;
        line.title = name.textContent;
        line.append(icon, name);
        eventList.append(line);
      });
      button.append(eventList);
      button.addEventListener("click", () => selectDate(value));
      calendarDays.append(button);
    }
    const status = document.querySelector("#calendar-status");
    status.textContent = weekErrors.has(visibleWeekStart)
      ? "Événements indisponibles — réessayez en changeant de semaine."
      : "";
    status.className = `calendar-status${weekErrors.has(visibleWeekStart) ? " error" : ""}`;
    renderEventSummary();
  }

  async function loadWeekEvents() {
    const weekStart = visibleWeekStart;
    const requestTimezone = timezone;
    const generation = calendarGeneration;
    const cacheKey = `${requestTimezone}:${weekStart}`;
    const cached = weekCache.get(cacheKey);
    if (cached) {
      for (let day = 0; day < 7; day += 1) loadedEventDates.add(addDays(weekStart, day));
      renderCalendar();
      return;
    }

    renderEventSummary();
    const params = new URLSearchParams({
      from: weekStart,
      to: addDays(weekStart, 6),
      timezone,
    });
    try {
      const response = await fetch(`/api/v1/events?${params}`);
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || data.error || "Erreur de chargement.");
      if (generation !== calendarGeneration || weekCache.has(cacheKey)) return;
      const events = Array.isArray(data.events) ? data.events : [];
      weekCache.set(cacheKey, events);
      events.forEach((event) => {
        if (!eventsByDate.has(event.date)) eventsByDate.set(event.date, []);
        eventsByDate.get(event.date).push(event);
      });
      for (let day = 0; day < 7; day += 1) loadedEventDates.add(addDays(weekStart, day));
      weekErrors.delete(weekStart);
      if (weekStart === visibleWeekStart) renderCalendar();
    } catch (error) {
      if (generation !== calendarGeneration || weekCache.has(cacheKey)) return;
      weekErrors.set(weekStart, error);
      if (weekStart === visibleWeekStart) renderCalendar();
    }
  }

  function updateTimezone(nextTimezone) {
    if (typeof nextTimezone !== "string" || nextTimezone === timezone) return false;
    timezone = nextTimezone;
    calendarGeneration += 1;
    weekCache.clear();
    eventsByDate.clear();
    loadedEventDates.clear();
    weekErrors.clear();

    let dateChanged = false;
    if (!hasUserSelectedDate) {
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
    forecast.hours.forEach((hour) => {
      const wrapper = document.createElement("div");
      wrapper.className = "chart-column";
      const value = hour.clear_sky;
      const bar = document.createElement("div");
      bar.className = `chart-bar${value === null ? " unavailable" : ""}`;
      bar.style.height = value === null ? "6px" : `${Math.max(value, 3)}%`;
      bar.title = value === null ? "Donnée indisponible" : `${value}% de ciel dégagé`;
      const label = document.createElement("span");
      label.textContent = new Intl.DateTimeFormat("fr-CH", {
        timeZone: timezone,
        hour: "2-digit",
      }).format(new Date(hour.time));
      wrapper.append(bar, label);
      chart.append(wrapper);
    });
  }

  function renderObservation(data) {
    document.querySelector("#sunset").textContent = formatTime(data.night.sunset);
    document.querySelector("#sunrise").textContent = formatTime(data.night.sunrise);
    document.querySelector("#moon-phase").textContent = data.moon.phase || "Phase indisponible";
    document.querySelector(".moon-icon").textContent = data.moon.icon || "";
    const moonrise = data.moon.moonrise.map(formatTime).join(", ") || "—";
    const moonset = data.moon.moonset.map(formatTime).join(", ") || "—";
    document.querySelector("#moon-events").textContent = `Lever : ${moonrise} · Coucher : ${moonset}`;
    renderChart(data.forecast);
    let coverageMessage;
    if (data.night.status === "polar_day") {
      coverageMessage = "Jour polaire : aucune nuit astronomique à analyser à cette date.";
    } else if (data.night.status === "polar_night") {
      coverageMessage = `Nuit polaire — ${data.forecast.available_hours}/${data.forecast.expected_hours} heures de prévisions disponibles.`;
    } else if (data.night.status === "unavailable") {
      coverageMessage = "Les horaires solaires ne sont pas disponibles pour cette date.";
    } else if (data.forecast.status === "complete") {
      coverageMessage = `${data.forecast.available_hours} heures couvertes par les prévisions.`;
    } else {
      coverageMessage = `Couverture partielle : ${data.forecast.available_hours}/${data.forecast.expected_hours} heures disponibles.`;
    }
    if (data.forecast.quality_coverage_complete === false || data.forecast.quality_available_intervals < data.forecast.quality_expected_intervals) {
      coverageMessage += " Qualité astronomique partiellement disponible.";
    }
    const freshness = data.forecast.stale
      ? `Prévision expirée en cache, récupérée il y a ${Math.floor(data.forecast.age_seconds / 60)} min.`
      : "";
    if (freshness) coverageMessage += ` ${freshness}`;
    document.querySelector("#coverage").textContent = coverageMessage;
    document.querySelector("#coverage").className =
      `status${data.forecast.status === "complete" && !data.forecast.stale && data.night.status !== "polar_day" ? "" : " warning"}`;

    const recommendation = data.recommendation;
    document.querySelector("#recommendation-time").textContent = recommendation
      ? `${formatTime(recommendation.start)} – ${formatTime(recommendation.end)}`
      : "Aucun créneau ne répond aux critères";
    document.querySelector("#recommendation-explanation").textContent =
      freshness || recommendation?.explanation || "Essayez une autre nuit ou un autre lieu.";
    const apiUrl = new URL("/api/v1/observation", window.location.origin);
    apiUrl.searchParams.set("lat", point.lat.toFixed(4));
    apiUrl.searchParams.set("lon", point.lon.toFixed(4));
    apiUrl.searchParams.set("date", selectedDate);
    const apiLink = document.querySelector("#api-link");
    apiLink.href = apiUrl;
    apiLink.hidden = false;
  }

  async function loadObservation() {
    const requestId = ++activeRequest;
    for (const id of ["sunset", "sunrise", "moon-phase", "moon-events"]) {
      document.getElementById(id).textContent = "—";
    }
    document.querySelector(".moon-icon").textContent = "";
    document.querySelector("#chart").replaceChildren();
    document.querySelector("#api-link").hidden = true;
    document.querySelector("#recommendation-time").textContent = "Chargement des prévisions…";
    document.querySelector("#recommendation-explanation").textContent = "";
    document.querySelector("#coverage").textContent = "Chargement des sources…";
    document.querySelector("#coverage").className = "status";
    const query = new URLSearchParams({
      lat: point.lat.toFixed(4),
      lon: point.lon.toFixed(4),
      date: selectedDate,
    });
    try {
      const response = await fetch(`/api/v1/observation?${query}`);
      const data = await response.json();
      if (requestId !== activeRequest) return;
      if (!response.ok) throw new Error(data.detail || data.error || "Erreur de chargement.");
      const calendar = updateTimezone(data.timezone);
      if (calendar?.dateChanged) {
        await Promise.all([calendar.events, loadObservation()]);
        return;
      }
      renderObservation(data);
      await calendar?.events;
    } catch (error) {
      if (requestId === activeRequest) {
        document.querySelector("#recommendation-time").textContent = "Prévisions indisponibles";
        showError(`Prévisions indisponibles : ${error.message}`);
      }
      return false;
    }
  }

  async function searchBestLocation() {
    if (searchState === "searching" || searchState === "applying") return;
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
        map.setView(
          [point.lat, point.lon],
          Math.max(map.getZoom(), 10),
          { animate: false },
        );
        const [place, observation] = await updates;
        if (requestId !== searchRequestId) return;
        if (place === false || observation === false) {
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
    cancellationActivity += 1;
    cancelActiveSearch();
  });
  window.addEventListener("pageshow", () => { pageLeaving = false; });
  window.addEventListener("resize", () => map.invalidateSize({ pan: false }));
  if ("ResizeObserver" in window) {
    new ResizeObserver(() => map.invalidateSize({ pan: false }))
      .observe(document.querySelector("#map").parentElement);
  }

  renderCalendar();
  loadWeekEvents();
  loadPlaceName(point.lat, point.lon);
  loadObservation();
})();
