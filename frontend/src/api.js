// Everything the app knows about a model comes from the Indra API server
// (APIServer/api_endpoints.py). Its address can be set with ?api=URL; the
// choice is remembered in localStorage. Otherwise a page served from this
// machine (npm run dev, vite preview) uses a local server, and the published
// site uses the one on PythonAnywhere.

const KEY = "indra-api";
export const LOCAL_API = "http://127.0.0.1:8000";
export const PUBLIC_API = "https://indrasnetabm.pythonanywhere.com";
const LOCAL_HOSTS = ["localhost", "127.0.0.1", "[::1]", ""];
export const DEFAULT_API = LOCAL_HOSTS.includes(window.location.hostname)
  ? LOCAL_API
  : PUBLIC_API;

export function initialApi() {
  const fromUrl = new URLSearchParams(window.location.search).get("api");
  if (fromUrl) {
    localStorage.setItem(KEY, fromUrl);
    return fromUrl;
  }
  return localStorage.getItem(KEY) || DEFAULT_API;
}

export function saveApi(url) {
  localStorage.setItem(KEY, url);
}

export class ApiError extends Error {
  constructor(message, status = 0) {
    super(message);
    this.status = status;
  }
}

async function call(base, method, path, body) {
  let res;
  try {
    res = await fetch(base.replace(/\/$/, "") + path, {
      method,
      headers: body === undefined ? {} : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(`Could not reach the Indra API at ${base}.`);
  }
  const text = await res.text();
  let data = text;
  try {
    data = JSON.parse(text);
  } catch {
    /* not JSON: keep the text */
  }
  if (!res.ok) {
    const msg = (data && data.message) || text || res.statusText;
    throw new ApiError(msg, res.status);
  }
  // Some endpoints return a JSON string that itself holds JSON.
  if (typeof data === "string") {
    try {
      return JSON.parse(data);
    } catch {
      return data;
    }
  }
  return data;
}

export const api = (base) => ({
  hello: () => call(base, "GET", "/hello"),
  models: () => call(base, "GET", "/models?active=true"),
  props: (id) => call(base, "GET", `/models/props/${id}`),
  create: (id, props) => call(base, "PUT", `/models/props/${id}`, props),
  run: (execKey, periods) =>
    call(base, "PUT", `/models/run/${periods}`, { exec_key: execKey }),
  msgs: (execKey) => call(base, "GET", `/user/msgs/${execKey}`),
  clear: (execKey) => call(base, "DELETE", `/modelmanager/clear/${execKey}`),
  // For page unloads, when an awaited fetch would be cut off.
  clearOnExit: (execKey) =>
    fetch(`${base.replace(/\/$/, "")}/modelmanager/clear/${execKey}`, {
      method: "DELETE",
      keepalive: true,
    }).catch(() => {}),
});
