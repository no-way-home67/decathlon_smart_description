// Use a same-origin /api proxy locally and the configured API origin in production.
const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/+$/, "");

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE_URL}/api${path}`, {
    headers: { Accept: "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!response.ok) {
    let detail = `HTTP ${response.status}`;
    try {
      const body = await response.json();
      if (body && typeof body.detail === "string") detail = body.detail;
    } catch {
      /* non-JSON error body */
    }
    const error = new Error(detail);
    error.status = response.status;
    throw error;
  }
  return response.status === 204 ? null : response.json();
}

export function getProduct(productId) {
  return request(`/products/${encodeURIComponent(productId)}`);
}

export function getFacts(productId) {
  return request(`/ai/products/${encodeURIComponent(productId)}/facts`);
}

export function getAiPage(productId, { userId, language } = {}) {
  const params = new URLSearchParams();
  if (userId) params.set("user_id", userId);
  if (language) params.set("language", language);
  const query = params.toString();
  return request(`/ai/products/${encodeURIComponent(productId)}/page${query ? `?${query}` : ""}`);
}

export function getUser(userId) {
  return request(`/users/${encodeURIComponent(userId)}`);
}

export function addToCart(sessionId, productId, variantId, quantity = 1) {
  return request("/carts/items", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Session-ID": sessionId },
    body: JSON.stringify({ product_id: productId, variant_id: variantId, quantity }),
  });
}

export function getCart(sessionId) {
  return request("/carts", { headers: { "X-Session-ID": sessionId } });
}

const auth = (token) => (token ? { Authorization: `Bearer ${token}` } : {});
const json = (body) => ({ "Content-Type": "application/json", body: JSON.stringify(body) });

export function register(payload) {
  const { body, ...headers } = json(payload);
  return request("/auth/register", { method: "POST", headers, body });
}

export function login(email, password) {
  const { body, ...headers } = json({ email, password });
  return request("/auth/login", { method: "POST", headers, body });
}

export function me(token) {
  return request("/auth/me", { headers: auth(token) });
}

export function logout(token) {
  return request("/auth/logout", { method: "POST", headers: auth(token) });
}

export function updateCartItem(sessionId, itemId, quantity) {
  return request(`/carts/items/${encodeURIComponent(itemId)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", "X-Session-ID": sessionId },
    body: JSON.stringify({ quantity }),
  });
}

export function removeCartItem(sessionId, itemId) {
  return request(`/carts/items/${encodeURIComponent(itemId)}`, { method: "DELETE", headers: { "X-Session-ID": sessionId } });
}

export function getCartAdvice(sessionId, { userId, language } = {}) {
  const params = new URLSearchParams();
  if (userId) params.set("user_id", userId);
  if (language) params.set("language", language);
  return request(`/ai/cart/suggestions?${params}`, { headers: { "X-Session-ID": sessionId } });
}

export function getProductSuggestions(productId, { userId, language } = {}) {
  const params = new URLSearchParams();
  if (userId) params.set("user_id", userId);
  if (language) params.set("language", language);
  return request(`/ai/products/${encodeURIComponent(productId)}/suggestions?${params}`);
}

export function checkout(sessionId, userId) {
  return request("/orders/checkout", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Session-ID": sessionId, "Idempotency-Key": `${sessionId}-checkout` },
    body: JSON.stringify(userId ? { user_id: userId } : {}),
  });
}

export function getUserOrders(userId) {
  return request(`/users/${encodeURIComponent(userId)}/orders?limit=20`);
}

export function getCatalogue() {
  return request("/ai/catalogue");
}
