import { API_BASE, FETCH_LIMIT } from "@/lib/constants";
import type {
  BboxParams,
  ErrorResponse,
  StatsResponse,
  StoreDetail,
  StoresListResponse,
} from "@/lib/types";

interface RequestOptions {
  signal?: AbortSignal;
}

export class ApiError extends Error {
  status: number;
  detail: unknown | null;

  constructor(message: string, status: number, detail: unknown | null = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

function buildUrl(path: string, params?: Record<string, string>): string {
  const normalizedPath = path.startsWith("/") ? path.slice(1) : path;
  const base = API_BASE.endsWith("/") ? API_BASE : `${API_BASE}/`;
  const url = API_BASE.startsWith("http")
    ? new URL(normalizedPath, base)
    : new URL(`${base}${normalizedPath}`, "http://localhost");

  if (params) {
    for (const [key, value] of Object.entries(params)) {
      url.searchParams.set(key, value);
    }
  }

  return API_BASE.startsWith("http")
    ? url.toString()
    : `${url.pathname}${url.search}`;
}

async function parseJson<T>(response: Response): Promise<T> {
  try {
    return (await response.json()) as T;
  } catch {
    throw new ApiError("Invalid JSON response from API", response.status);
  }
}

async function requestJson<T>(
  url: string,
  options?: RequestOptions,
): Promise<T> {
  const response = await fetch(url, {
    headers: {
      Accept: "application/json",
    },
    signal: options?.signal,
  });

  if (!response.ok) {
    let errorPayload: ErrorResponse | null = null;

    try {
      errorPayload = await response.json();
    } catch {
      errorPayload = null;
    }

    throw new ApiError(
      errorPayload?.message ?? `API request failed with status ${response.status}`,
      response.status,
      errorPayload?.detail ?? null,
    );
  }

  return parseJson<T>(response);
}

export async function fetchStoresByBbox(
  params: BboxParams,
  options?: RequestOptions,
): Promise<StoresListResponse> {
  const searchParams: Record<string, string> = {
    sw_lat: params.sw_lat.toFixed(7),
    sw_lng: params.sw_lng.toFixed(7),
    ne_lat: params.ne_lat.toFixed(7),
    ne_lng: params.ne_lng.toFixed(7),
    limit: String(params.limit ?? FETCH_LIMIT),
    offset: String(params.offset ?? 0),
  };

  if (params.keyword) {
    searchParams.keyword = params.keyword;
  }

  return requestJson<StoresListResponse>(buildUrl("stores", searchParams), options);
}

export async function fetchStoreStats(
  options?: RequestOptions,
): Promise<StatsResponse> {
  return requestJson<StatsResponse>(buildUrl("stores/stats"), options);
}

export async function fetchStoreById(
  storeId: number,
  options?: RequestOptions,
): Promise<StoreDetail> {
  return requestJson<StoreDetail>(buildUrl(`stores/${storeId}`), options);
}
