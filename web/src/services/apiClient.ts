import createClient from "openapi-fetch";
import type { paths } from "../types/api-schema";

export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "/api"
).replace(/\/+$/, "");

export const apiClient = createClient<paths>({
  baseUrl: API_BASE_URL,
});