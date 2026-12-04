// localStorage can be missing or throw (private mode, sandboxed previews): never let it break the page.
export function load(key, fallback) {
  try {
    const raw = window.localStorage.getItem(key);
    return raw === null ? fallback : JSON.parse(raw);
  } catch {
    return fallback;
  }
}

export function save(key, value) {
  try {
    window.localStorage.setItem(key, JSON.stringify(value));
  } catch {
    /* ignore */
  }
}

export function newSessionId() {
  save("sd.session", null);
  return sessionId();
}

export function sessionId() {
  let id = load("sd.session", null);
  if (typeof id !== "string" || !/^[A-Za-z0-9_-]{8,128}$/.test(id)) {
    const random =
      typeof crypto !== "undefined" && crypto.randomUUID
        ? crypto.randomUUID()
        : `${Date.now()}-${Math.random().toString(36).slice(2)}`;
    id = `web-${random}`.replace(/[^A-Za-z0-9_-]/g, "");
    save("sd.session", id);
  }
  return id;
}
