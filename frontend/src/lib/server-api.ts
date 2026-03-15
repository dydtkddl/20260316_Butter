import "server-only";

import { API_BASE, FETCH_LIMIT, KOREA_BOUNDS } from "@/lib/constants";
import type { BboxParams, StatsResponse, Store, StoresListResponse } from "@/lib/types";

interface ServerRequestOptions {
  revalidate?: number;
}

class ServerApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ServerApiError";
    this.status = status;
  }
}

function buildUrl(path: string, params?: Record<string, string>): string {
  const internalApiBase =
    process.env.INTERNAL_API_URL?.trim() ||
    process.env.NEXT_PUBLIC_API_URL?.trim() ||
    API_BASE;
  const normalizedPath = path.startsWith("/") ? path.slice(1) : path;
  const url = new URL(
    normalizedPath,
    internalApiBase.endsWith("/") ? internalApiBase : `${internalApiBase}/`,
  );

  if (params) {
    for (const [key, value] of Object.entries(params)) {
      url.searchParams.set(key, value);
    }
  }

  return url.toString();
}

async function serverRequest<T>(
  path: string,
  params?: Record<string, string>,
  options?: ServerRequestOptions,
): Promise<T> {
  const response = await fetch(buildUrl(path, params), {
    headers: {
      Accept: "application/json",
    },
    next:
      options?.revalidate !== undefined
        ? { revalidate: options.revalidate }
        : undefined,
  });

  if (!response.ok) {
    throw new ServerApiError(
      `Server API request failed: ${response.status} ${response.statusText}`,
      response.status,
    );
  }

  return (await response.json()) as T;
}

export async function fetchStoreStatsServer(
  revalidate?: number,
): Promise<StatsResponse> {
  return serverRequest<StatsResponse>("stores/stats", undefined, {
    revalidate,
  });
}

export async function fetchStoresByBboxServer(
  params: BboxParams,
  revalidate?: number,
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

  return serverRequest<StoresListResponse>("stores", searchParams, {
    revalidate,
  });
}

export async function fetchAllStoresServer(revalidate?: number): Promise<Store[]> {
  const response = await fetchStoresByBboxServer(
    {
      sw_lat: KOREA_BOUNDS.south,
      sw_lng: KOREA_BOUNDS.west,
      ne_lat: KOREA_BOUNDS.north,
      ne_lng: KOREA_BOUNDS.east,
      limit: FETCH_LIMIT,
    },
    revalidate,
  );

  return response.data;
}
