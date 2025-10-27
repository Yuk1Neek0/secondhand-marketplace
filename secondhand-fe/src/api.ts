// secondhand-fe/src/api.js
// Lightweight API wrapper for your backend.
// - Reads base URL and auth endpoints from .env
// - Injects Authorization: Bearer <token> when present
// - Normalizes error surfaces for UI

// First, let's add necessary interfaces
interface UserProfile {
  name: string;
  username: string;
  home_address: string;
  description: string;
  birthday: string;
  gender: 'male' | 'female' | 'other';
  email?: string;
  phone?: string;
  profile_picture_url?: string;
}

interface ListingPayload {
  title: string;
  description?: string;
  price_cents: number;
  image_url?: string;
}

interface ListingParams {
  page?: number;
  size?: number;
  include_inactive?: boolean;
  seller_id?: number;
  sort_by?: string;
  order?: string;
  q?: string;
}

interface NegotiationParams {
  role?: 'buyer' | 'seller';
  page?: number;
  size?: number;
}

interface RequestOptions {
  method?: string;
  body?: any;
  auth?: boolean;
  headers?: Record<string, string>;
}

const BASE = import.meta.env.VITE_API_BASE || "http://localhost:5000";
const OTP_PATH = import.meta.env.VITE_AUTH_OTP_PATH || "/auth/otp/request";
const VERIFY_PATH = import.meta.env.VITE_AUTH_VERIFY_PATH || "/auth/otp/verify";

export function setToken(jwt: string | null): void {
  localStorage.setItem("jwt", jwt || "");
}

export function getToken(): string {
  return localStorage.getItem("jwt") || "";
}

export function isAuthed(): boolean {
  const t = getToken();
  if (!t || typeof t !== "string") return false;
  const parts = t.split(".");
  if (parts.length !== 3) return false;
  try {
    const payload = JSON.parse(atob(parts[1].replace(/-/g, "+").replace(/_/g, "/")));
    if (payload && typeof payload.exp === "number") {
      const now = Math.floor(Date.now() / 1000);
      return now < payload.exp;
    }
    return true;
  } catch {
    return false;
  }
}

async function request(
  path: string,
  { method = "GET", body, auth = true, headers = {} }: RequestOptions = {}
): Promise<any> {
  const h: Record<string, string> = { "Content-Type": "application/json", ...headers };

  if (auth) {
    const jwt = getToken();
    if (jwt) h["Authorization"] = `Bearer ${jwt}`;
  }

  const res = await fetch(`${BASE}${path}`, {
    method,
    headers: h,
    body: body ? JSON.stringify(body) : undefined,
  });

  const text = await res.text();
  let data;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = text;
  }

  if (!res.ok) {
    const msg = (data && (data.details || data.message)) || `HTTP ${res.status}`;
    const err: Error & { status?: number; payload?: any } = new Error(msg);
    err.status = res.status;
    err.payload = data;

    if (res.status === 401) {
      try { localStorage.removeItem("jwt"); } catch {}
      const here = window.location.pathname + window.location.search;
      const isAuthReq = String(path).startsWith("/auth/");
      if (!isAuthReq) {
        window.location.replace(`/login?from=${encodeURIComponent(here)}`);
      }
    }

    throw err;
  }

  return data;
}

export const api = {
  base: BASE,

  // ----- Health (no auth) -----
  health: () => request("/listings/_health", { auth: false }),

  // ----- Auth (OTP -> JWT) -----
  // Backend expects: POST /auth/otp/request with { phone }
  sendOtp: (rawPhone: string, isForRegistration: boolean = false) =>
    request(OTP_PATH, {
      method: "POST",
      body: { phone: rawPhone, is_for_registration: isForRegistration }, // match backend param name
      auth: false,
    }),

  // Backend expects: POST /auth/otp/verify with { phone, code }
  verifyOtp: (rawPhone: string, code: string) =>
    request(VERIFY_PATH, {
      method: "POST",
      body: { phone: rawPhone, code }, // match backend param names
      auth: false,
    }),
  // ----- register -----
  registerProfile: async (profile: UserProfile) => {
    return request("/users/register", {
      method: "POST",
      body: profile,
    });
  },

  // ----- Get current user info -----
  getCurrentUser: () => request("/users/me", { method: "GET" }),

  // ----- Breach History -----
  getMyBreachHistory: () => request("/users/me/breach-history", { method: "GET" }),
  getUserBreachHistory: (userId: number) => request(`/users/${userId}/breach-history`, { method: "GET", auth: false }),

  // ----- Listings -----
  listListings: (params: ListingParams = {}) => {
    // Build query string; include only defined and non-empty values
    const usp = new URLSearchParams();

    // Pagination
    if (params.page != null) usp.set("page", String(params.page));
    if (params.size != null) usp.set("size", String(params.size));

    // Toggles / options
    if (params.include_inactive != null) {
      usp.set("include_inactive", params.include_inactive ? "1" : "0");
    }
    if (params.seller_id != null) usp.set("seller_id", String(params.seller_id));
    if (params.sort_by) usp.set("sort_by", params.sort_by);
    if (params.order) usp.set("order", params.order);

    // Keyword
    if (typeof params.q === "string" && params.q.trim()) {
      usp.set("q", params.q.trim());
    }

    const suffix = usp.toString();
    // Listing list is public in your current design → auth: false
    return request(`/listings/?${suffix}`, { auth: false });
  },

  getListing: (id: number) => request(`/listings/${id}`, { auth: false }),
  createListing: (payload: ListingPayload) => {
    // Validate required fields
    if (!payload.title || !payload.price_cents) {
      throw new Error('Title and price are required');
    }

    // Sanitize payload to match backend schema
    const sanitizedPayload = {
      title: payload.title.trim(),
      description: payload.description?.trim() || null,
      price_cents: Number(payload.price_cents),
      image_url: payload.image_url?.trim() || null
    };

    // Validate price_cents is a positive integer
    if (!Number.isInteger(sanitizedPayload.price_cents) || sanitizedPayload.price_cents <= 0) {
      throw new Error('Price must be a positive number');
    }

    return request("/listings/", {
      method: "POST",
      body: sanitizedPayload,
      // Make sure we're sending with auth
      auth: true,
      headers: {
        'Accept': 'application/json'
      }
    });
  },
  deactivateListing: (id: number) =>
    request(`/listings/${id}/deactivate`, { method: "PATCH" }),
  deleteListing: (id: number) =>
    request(`/listings/${id}`, { method: "DELETE" }),

  // ----- Negotiations -----
  createNegotiation: (payload: any) =>
    request(`/negotiations`, { method: "POST", body: payload }),
  getNegotiation: (id: number) => 
    request(`/negotiations/${id}`),
  submitAnswers: (id: number, answers: any) =>
    request(`/negotiations/${id}/answers:submit`, {
      method: "POST",
      body: answers,
    }),
  buyerDecision: (id: number, decision: string, reason: string) =>
    request(`/negotiations/${id}/decision`, {
      method: "POST",
      body: { decision, reason },
    }),

  // List my negotiations (buyer/seller)
  // params: { role?: "buyer"|"seller", page?: number, size?: number }
  listNegotiations: (params: NegotiationParams = {}) => {
    const usp = new URLSearchParams();
    if (params.role) usp.set("role", params.role);
    if (params.page != null) usp.set("page", String(params.page));
    if (params.size != null) usp.set("size", String(params.size));
    return request(`/negotiations?${usp.toString()}`);
  },
};
