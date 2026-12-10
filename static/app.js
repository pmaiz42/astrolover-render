(() => {
  const defaultPoint = { lat: 46.2044, lon: 6.1432 };
  const swissBounds = L.latLngBounds([45.7, 5.8], [47.9, 10.6]);
  const map = L.map("map", { zoomControl: false, maxBounds: swissBounds })
    .setView([defaultPoint.lat, defaultPoint.lon], 8);
  L.control.zoom({ position: "topright" }).addTo(map);
  L.control.scale({ position: "bottomleft", metric: true, imperial: false }).addTo(map);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    referrerPolicy: "strict-origin-when-cross-origin",
    attribution:
      '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>',
  }).addTo(map);

  function localDateString(date) {
    const parts = new Intl.DateTimeFormat("en-CA", {
      timeZone: "Europe/Zurich",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
    }).formatToParts(date);
    const values = Object.fromEntries(parts.map(({ type, value }) => [type, value]));
    return `${values.year}-${values.month}-${values.day}`;
  }

  let point = defaultPoint;
  const marker = L.marker([point.lat, point.lon]).addTo(map);
  let activeRequest = 0;
  const weekCache = new Map();
  const eventsByDate = new Map();
  const loadedEventDates = new Set();
  const weekErrors = new Map();
  const dateInput = document.querySelector("#night-date");
  dateInput.value = localDateString(new Date());
  let visibleWeekStart = startOfWeek(dateInput.value);

  function setPoint(latitude, longitude) {
    if (!swissBounds.contains([latitude, longitude])) {
      showError("Le point choisi est hors de la zone suisse. Sélectionnez un lieu sur la carte.");
      return;
    }
    point = { lat: latitude, lon: longitude };
    marker.setLatLng([latitude, longitude]);
    document.querySelector("#coordinates").textContent =
      `${latitude.toFixed(4)}, ${longitude.toFixed(4)}`;
    loadObservation();
  }

  map.on("click", (event) => setPoint(event.latlng.lat, event.latlng.lng));
  dateInput.addEventListener("change", () => {
    visibleWeekStart = startOfWeek(dateInput.value);
    renderCalendar();
    loadWeekEvents();
    loadObservation();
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
        if (!swissBounds.contains([coords.latitude, coords.longitude])) {
          showError("Votre position est hors de la zone suisse. Cliquez sur la carte pour choisir un lieu.");
          return;
        }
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

  function formatTime(value) {
    if (!value) return "—";
    return new Intl.DateTimeFormat("fr-CH", {
      timeZone: "Europe/Zurich",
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
    dateInput.value = value;
    visibleWeekStart = startOfWeek(value);
    renderCalendar();
    loadWeekEvents();
    loadObservation();
  }

  function formatWeek(start, end) {
    return new Intl.DateTimeFormat("fr-CH", {
      timeZone: "Europe/Zurich",
      day: "numeric",
      month: "short",
      year: "numeric",
    }).formatRange(parseDate(start), parseDate(end));
  }

  function renderEventSummary() {
    const summary = document.querySelector("#event-summary");
    summary.replaceChildren();
    const selectedDate = dateInput.value;
    document.querySelector("#event-summary-date").textContent = selectedDate
      ? `Événements — ${new Intl.DateTimeFormat("fr-CH", {
        timeZone: "Europe/Zurich",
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
        const category = document.createElement("span");
        category.className = "event-category";
        category.textContent = event.category;
        heading.append(icon, name, category);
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

  function renderCalendar() {
    const calendarDays = document.querySelector("#calendar-days");
    calendarDays.replaceChildren();
    const weekEnd = addDays(visibleWeekStart, 6);
    document.querySelector("#week-label").textContent = formatWeek(visibleWeekStart, weekEnd);
    const weekdayFormatter = new Intl.DateTimeFormat("fr-CH", {
      timeZone: "Europe/Zurich",
      weekday: "short",
    });
    const today = localDateString(new Date());

    for (let offset = 0; offset < 7; offset += 1) {
      const value = addDays(visibleWeekStart, offset);
      const date = parseDate(value);
      const button = document.createElement("button");
      button.type = "button";
      button.className = "calendar-day";
      if (value === dateInput.value) button.classList.add("selected");
      if (value === today) button.classList.add("today");
      button.setAttribute("role", "gridcell");
      button.setAttribute("aria-pressed", String(value === dateInput.value));
      button.setAttribute("aria-label", new Intl.DateTimeFormat("fr-CH", {
        timeZone: "Europe/Zurich",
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
        timeZone: "Europe/Zurich",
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
        name.textContent = event.name;
        line.title = event.name;
        line.append(icon, name);
        eventList.append(line);
      });
      if (events.length > 2) {
        const count = document.createElement("span");
        count.className = "calendar-event-count";
        count.textContent = `+${events.length - 2}`;
        eventList.append(count);
      }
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
    const cached = weekCache.get(weekStart);
    if (cached) {
      for (let day = 0; day < 7; day += 1) loadedEventDates.add(addDays(weekStart, day));
      renderCalendar();
      return;
    }

    renderEventSummary();
    const params = new URLSearchParams({
      from: weekStart,
      to: addDays(weekStart, 6),
    });
    try {
      const response = await fetch(`/api/v1/events?${params}`);
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || data.error || "Erreur de chargement.");
      const events = Array.isArray(data.events) ? data.events : [];
      weekCache.set(weekStart, events);
      events.forEach((event) => {
        if (!eventsByDate.has(event.date)) eventsByDate.set(event.date, []);
        eventsByDate.get(event.date).push(event);
      });
      for (let day = 0; day < 7; day += 1) loadedEventDates.add(addDays(weekStart, day));
      weekErrors.delete(weekStart);
      if (weekStart === visibleWeekStart) renderCalendar();
    } catch (error) {
      weekErrors.set(weekStart, error);
      if (weekStart === visibleWeekStart) renderCalendar();
    }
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
        timeZone: "Europe/Zurich",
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
    const moonrise = data.moon.moonrise.map(formatTime).join(", ") || "—";
    const moonset = data.moon.moonset.map(formatTime).join(", ") || "—";
    document.querySelector("#moon-events").textContent = `Lever : ${moonrise} · Coucher : ${moonset}`;
    renderChart(data.forecast);
    document.querySelector("#coverage").textContent =
      data.forecast.status === "complete"
        ? `${data.forecast.available_hours} heures couvertes par les prévisions.`
        : `Couverture partielle : ${data.forecast.available_hours}/${data.forecast.expected_hours} heures disponibles.`;
    document.querySelector("#coverage").className =
      `status${data.forecast.status === "complete" ? "" : " warning"}`;

    const recommendation = data.recommendation;
    document.querySelector("#recommendation-time").textContent = recommendation
      ? `${formatTime(recommendation.start)} – ${formatTime(recommendation.end)}`
      : "Aucun créneau ne répond aux critères";
    document.querySelector("#recommendation-explanation").textContent =
      recommendation?.explanation || "Essayez une autre nuit ou un autre lieu.";
    const apiUrl = new URL("/api/v1/observation", window.location.origin);
    apiUrl.searchParams.set("lat", point.lat.toFixed(4));
    apiUrl.searchParams.set("lon", point.lon.toFixed(4));
    apiUrl.searchParams.set("date", dateInput.value);
    document.querySelector("#api-link").href = apiUrl;
  }

  async function loadObservation() {
    if (!dateInput.value) return;
    const requestId = ++activeRequest;
    document.querySelector("#coverage").textContent = "Chargement des sources…";
    document.querySelector("#coverage").className = "status";
    const query = new URLSearchParams({
      lat: point.lat.toFixed(4),
      lon: point.lon.toFixed(4),
      date: dateInput.value,
    });
    try {
      const response = await fetch(`/api/v1/observation?${query}`);
      const data = await response.json();
      if (requestId !== activeRequest) return;
      if (!response.ok) throw new Error(data.detail || data.error || "Erreur de chargement.");
      renderObservation(data);
    } catch (error) {
      if (requestId === activeRequest) showError(`Prévisions indisponibles : ${error.message}`);
    }
  }

  renderCalendar();
  loadWeekEvents();
  loadObservation();
})();
