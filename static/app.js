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
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, "0");
    const day = String(date.getDate()).padStart(2, "0");
    return `${year}-${month}-${day}`;
  }

  const layerDate = new Date();
  layerDate.setDate(layerDate.getDate() - 1);
  const satelliteDate = localDateString(layerDate);
  document.querySelector("#layer-date").textContent = satelliteDate;
  L.tileLayer(
    `https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/VIIRS_NOAA21_GapFilled_BRDF_Corrected_DayNightBand_Radiance/default/${satelliteDate}/GoogleMapsCompatible_Level8/{z}/{y}/{x}.png`,
    {
      maxNativeZoom: 8,
      maxZoom: 19,
      opacity: 0.58,
      attribution: '<a href="https://earthdata.nasa.gov/">NASA GIBS / Black Marble</a>',
    },
  ).addTo(map);

  let point = defaultPoint;
  const marker = L.marker([point.lat, point.lon]).addTo(map);
  let activeRequest = 0;
  const dateInput = document.querySelector("#night-date");
  dateInput.value = localDateString(new Date());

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
  dateInput.addEventListener("change", loadObservation);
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

  loadObservation();
})();
