import createClient from "openapi-fetch";
import type { paths } from "../types/api-schema";

export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? "/api").replace(
  /\/+$/,
  "",
);

export const ACCESS_TOKEN_STORAGE_KEY = "atlas.accessToken";

export function getStoredAccessToken(): string | null {
  return typeof window === "undefined"
    ? null
    : window.sessionStorage.getItem(ACCESS_TOKEN_STORAGE_KEY);
}

export function getAuthorizationHeaders(
  token = getStoredAccessToken(),
): Record<string, string> {
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function fetchWithBearer(
  input: RequestInfo | URL,
  init?: RequestInit,
): Promise<Response> {
  const headers = new Headers(init?.headers);
  const token = getStoredAccessToken();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  return fetch(input, { ...init, headers });
}

export const apiClient = createClient<paths>({
  baseUrl: API_BASE_URL,
  fetch: fetchWithBearer,
});