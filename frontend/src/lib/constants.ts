export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.trim() || "http://localhost:8001/api/v1";

export const DEFAULT_CENTER = {
  lat: 37.5665,
  lng: 126.978,
} as const;

export const DEFAULT_LEVEL = 8;
export const DEBOUNCE_MS = 300;
export const FETCH_LIMIT = 500;

export const KOREA_BOUNDS = {
  south: 33.0,
  west: 124.0,
  north: 39.0,
  east: 132.0,
} as const;
