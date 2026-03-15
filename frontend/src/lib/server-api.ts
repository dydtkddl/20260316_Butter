import "server-only";

import bootstrapStats from "@/data/bootstrap-stats.json";
import bootstrapStoresResponse from "@/data/bootstrap-stores.json";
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

const useBootstrapSnapshot = process.env.USE_BOOTSTRAP_SNAPSHOT === "true";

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

function isWholeKoreaRequest(params: BboxParams): boolean {
  return (
    params.sw_lat === KOREA_BOUNDS.south &&
    params.sw_lng === KOREA_BOUNDS.west &&
    params.ne_lat === KOREA_BOUNDS.north &&
    params.ne_lng === KOREA_BOUNDS.east &&
    (params.limit ?? FETCH_LIMIT) === FETCH_LIMIT &&
    !params.keyword &&
    (params.offset ?? 0) === 0
  );
}

export async function fetchStoreStatsServer(
  revalidate?: number,
): Promise<StatsResponse> {
  if (useBootstrapSnapshot) {
    return bootstrapStats as StatsResponse;
  }

  try {
    return await serverRequest<StatsResponse>("stores/stats", undefined, {
      revalidate,
    });
  } catch (error) {
    console.warn("Falling back to bootstrap stats snapshot.", error);
    return bootstrapStats as StatsResponse;
  }
}

export async function fetchStoresByBboxServer(
  params: BboxParams,
  revalidate?: number,
): Promise<StoresListResponse> {
  if (useBootstrapSnapshot && isWholeKoreaRequest(params)) {
    return bootstrapStoresResponse as StoresListResponse;
  }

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

  try {
    return await serverRequest<StoresListResponse>("stores", searchParams, {
      revalidate,
    });
  } catch (error) {
    if (isWholeKoreaRequest(params)) {
      console.warn("Falling back to bootstrap stores snapshot.", error);
      return bootstrapStoresResponse as StoresListResponse;
    }

    throw error;
  }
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
