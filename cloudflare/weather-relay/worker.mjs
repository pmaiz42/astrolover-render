const UPSTREAM = "https://api.open-meteo.com/v1/forecast";
const HOURLY = "cloud_cover,cloud_cover_low,cloud_cover_mid,cloud_cover_high,visibility,relative_humidity_2m,precipitation,is_day";
const COMMON = ["latitude", "longitude", "models", "hourly", "timezone", "timeformat"];
const DATED = [...COMMON, "daily", "start_date", "end_date"];
const HISTORICAL = [...COMMON, "forecast_days"];
const MAX_BODY = 2 * 1024 * 1024;
const TIMEOUT_MS = 15000;
const FORWARDED_HEADERS = [
  "Content-Type", "Retry-After", "X-RateLimit-Cost",
  "X-RateLimit-Remaining", "X-RateLimit-Limit",
  "X-RateLimit-Reset", "X-RateLimit-Window"
];

function json(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json", "Cache-Control": "no-store" }
  });
}

function dateValue(value) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value ?? "")) return NaN;
  const ms = Date.parse(value + "T00:00:00Z");
  if (!Number.isFinite(ms)) return NaN;
  return new Date(ms).toISOString().slice(0, 10) === value ? ms : NaN;
}

function coordinates(value, bound) {
  const items = (value ?? "").split(",");
  if (items.length > 46) return null;
  for (const item of items) {
    if (!/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/.test(item)) return null;
    const n = Number(item);
    if (!Number.isFinite(n) || Math.abs(n) > bound) return null;
  }
  return items;
}

function validQuery(params) {
  const keys = [...params.keys()];
  const dated = params.has("start_date");
  const allowed = dated ? DATED : HISTORICAL;
  if (keys.length !== allowed.length || new Set(keys).size !== keys.length ||
      keys.some(key => !allowed.includes(key))) return false;
  if (params.get("models") !== "best_match" || params.get("timezone") !== "auto" ||
      params.get("timeformat") !== "unixtime") return false;
  const lat = coordinates(params.get("latitude"), 90);
  const lon = coordinates(params.get("longitude"), 180);
  if (!lat || !lon || lat.length !== lon.length) return false;
  if (!dated) {
    return lat.length === 1 && params.get("hourly") === "cloud_cover" &&
      params.get("forecast_days") === "5";
  }
  if (params.get("hourly") !== HOURLY || params.get("daily") !== "sunrise,sunset") return false;
  const days = (dateValue(params.get("end_date")) - dateValue(params.get("start_date"))) / 86400000;
  return Number.isInteger(days) && days >= 1 && days <= 7;
}

async function readBounded(body, controller) {
  if (!body) return null;
  const reader = body.getReader();
  const chunks = [];
  let size = 0;
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > MAX_BODY) {
        controller.abort();
        throw new Error("response_too_large");
      }
      chunks.push(value);
    }
  } finally {
    reader.releaseLock();
  }
  const result = new Uint8Array(size);
  let offset = 0;
  for (const chunk of chunks) {
    result.set(chunk, offset);
    offset += chunk.byteLength;
  }
  return result;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (!env.RELAY_SECRET) return json({ error: "relay_not_configured" }, 503);
    if (request.headers.get("Authorization") !== `Bearer ${env.RELAY_SECRET}`) {
      return json({ error: "Unauthorized" }, 401);
    }
    if (request.method !== "GET") return json({ error: "method_not_allowed" }, 405);
    if (url.pathname === "/health") {
      return json({ service: "AstroLover Weather Relay", status: "ok", mode: env.RELAY_LIVE === "1" ? "live" : "disabled", upstream_calls: 0 });
    }
    if (url.pathname !== "/v1/forecast") return json({ error: "not_found" }, 404);
    if (url.search.length > 8192 || !validQuery(url.searchParams)) {
      return json({ error: "invalid_forecast_parameters" }, 400);
    }
    // Sans activation explicite, aucune requête météo ne peut partir.
    if (env.RELAY_LIVE !== "1") return json({ error: "relay_disabled" }, 503);

    const target = new URL(UPSTREAM);
    target.search = url.search;
    const controller = new AbortController();
    let timedOut = false;
    const timer = setTimeout(() => {
      timedOut = true;
      controller.abort();
    }, TIMEOUT_MS);
    try {
      // Destination fixe, un seul appel, aucun secret transmis en amont.
      const upstream = await fetch(target, {
        method: "GET",
        headers: { "Accept": "application/json", "User-Agent": "AstroLover-Weather-Relay/1.0" },
        redirect: "manual",
        cache: "no-store",
        signal: controller.signal
      });
      const headers = new Headers({ "Cache-Control": "no-store" });
      for (const name of FORWARDED_HEADERS) {
        const value = upstream.headers.get(name);
        if (value !== null) headers.set(name, value);
      }
      let body;
      try {
        body = await readBounded(upstream.body, controller);
      } catch (error) {
        if (error.message === "response_too_large" && upstream.status === 429) {
          // Préserver le signal de suspension même si le corps dépasse le plafond.
          headers.set("Content-Type", "application/json");
          return new Response(JSON.stringify({ error: "upstream_429_body_too_large" }), { status: 429, headers });
        }
        throw error;
      }
      // Ne jamais suivre ni propager une destination de redirection.
      return new Response([204, 205, 304].includes(upstream.status) ? null : body, {
        status: upstream.status, headers
      });
    } catch (error) {
      if (timedOut) return json({ error: "upstream_timeout" }, 504);
      return json({ error: error.message === "response_too_large" ? "upstream_response_too_large" : "upstream_transport_error" }, 502);
    } finally {
      clearTimeout(timer);
    }
  }
};
