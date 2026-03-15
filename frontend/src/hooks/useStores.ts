"use client";

import { useEffect, useState } from "react";
import { ApiError, fetchStoresByBbox } from "@/lib/api";
import { DEBOUNCE_MS, FETCH_LIMIT } from "@/lib/constants";
import type { BboxParams, Store } from "@/lib/types";

interface UseStoresResult {
  bbox: BboxParams | null;
  stores: Store[];
  total: number;
  isLoading: boolean;
  error: string | null;
  setBbox: (nextBbox: BboxParams) => void;
}

function isAbortError(error: unknown): boolean {
  return error instanceof DOMException && error.name === "AbortError";
}

export function useStores(): UseStoresResult {
  const [bbox, setBboxState] = useState<BboxParams | null>(null);
  const [stores, setStores] = useState<Store[]>([]);
  const [total, setTotal] = useState(0);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!bbox) {
      return undefined;
    }

    const controller = new AbortController();
    const timeoutId = window.setTimeout(async () => {
      setIsLoading(true);

      try {
        const response = await fetchStoresByBbox(
          {
            ...bbox,
            limit: bbox.limit ?? FETCH_LIMIT,
          },
          { signal: controller.signal },
        );

        setStores(response.data);
        setTotal(response.total);
        setError(null);
      } catch (nextError: unknown) {
        if (isAbortError(nextError)) {
          return;
        }

        if (nextError instanceof ApiError) {
          setError(nextError.message);
        } else if (nextError instanceof Error) {
          setError(nextError.message);
        } else {
          setError("매장 데이터를 불러오지 못했습니다.");
        }

        setStores([]);
        setTotal(0);
      } finally {
        if (!controller.signal.aborted) {
          setIsLoading(false);
        }
      }
    }, DEBOUNCE_MS);

    return () => {
      window.clearTimeout(timeoutId);
      controller.abort();
    };
  }, [bbox]);

  return {
    bbox,
    stores,
    total,
    isLoading,
    error,
    setBbox(nextBbox) {
      setBboxState(nextBbox);
    },
  };
}
