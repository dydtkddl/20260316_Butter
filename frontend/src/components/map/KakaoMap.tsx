"use client";

import { useEffect, useState } from "react";
import { Map, MapMarker, MarkerClusterer, useKakaoLoader } from "react-kakao-maps-sdk";
import { useStores } from "@/hooks/useStores";
import { DEFAULT_CENTER, DEFAULT_LEVEL, FETCH_LIMIT } from "@/lib/constants";
import type { Store } from "@/lib/types";
import { StoreOverlay } from "@/components/map/StoreOverlay";

const KAKAO_LIBRARIES = ["clusterer", "services"] as const;
type MarkerStore = Store & { position: { lat: number; lng: number } };

export default function KakaoMap() {
  const appkey = process.env.NEXT_PUBLIC_KAKAO_JS_KEY ?? "";
  const [loading, error] = useKakaoLoader({
    appkey,
    libraries: [...KAKAO_LIBRARIES],
  });
  const { bbox, stores, total, isLoading, error: storesError, setBbox } = useStores();
  const [selectedStore, setSelectedStore] = useState<MarkerStore | null>(null);

  const markerStores = stores.reduce<MarkerStore[]>(
    (accumulator, store) => {
      const lat = Number.parseFloat(store.latitude ?? "");
      const lng = Number.parseFloat(store.longitude ?? "");

      if (Number.isNaN(lat) || Number.isNaN(lng)) {
        return accumulator;
      }

      accumulator.push({
        ...store,
        position: { lat, lng },
      });

      return accumulator;
    },
    [],
  );

  useEffect(() => {
    if (!selectedStore) {
      return;
    }

    const stillVisible = markerStores.some((store) => store.id === selectedStore.id);

    if (!stillVisible) {
      setSelectedStore(null);
    }
  }, [markerStores, selectedStore]);

  const syncBounds = (map: kakao.maps.Map) => {
    const bounds = map.getBounds();
    const southWest = bounds.getSouthWest();
    const northEast = bounds.getNorthEast();

    setBbox({
      sw_lat: southWest.getLat(),
      sw_lng: southWest.getLng(),
      ne_lat: northEast.getLat(),
      ne_lng: northEast.getLng(),
      limit: FETCH_LIMIT,
    });
  };

  if (!appkey) {
    return (
      <section className="flex min-h-screen items-center justify-center bg-[#f6efe4] px-6 text-center text-[#1f1408]">
        <div className="max-w-md rounded-[28px] border border-[#422e1b24] bg-white/70 p-8 shadow-[0_24px_80px_rgba(56,31,8,0.14)] backdrop-blur">
          <p className="text-sm font-semibold uppercase tracking-[0.22em] text-[#8f3918]">
            Kakao SDK
          </p>
          <h1 className="mt-3 text-3xl font-semibold">NEXT_PUBLIC_KAKAO_JS_KEY가 비어 있습니다.</h1>
          <p className="mt-3 text-sm leading-7 text-[#5b4430]">
            루트 `.env`의 `KAKAO_JS_KEY`를 `frontend/.env.local`에 복사한 뒤
            앱을 다시 시작해야 지도를 렌더링할 수 있습니다.
          </p>
        </div>
      </section>
    );
  }

  return (
    <section className="relative h-screen w-screen overflow-hidden bg-[#f6efe4]">
      <Map
        center={DEFAULT_CENTER}
        className="h-full w-full"
        level={DEFAULT_LEVEL}
        onBoundsChanged={syncBounds}
        onClick={() => setSelectedStore(null)}
        onCreate={syncBounds}
      >
        <MarkerClusterer
          averageCenter
          minLevel={5}
          styles={[
            {
              width: "44px",
              height: "44px",
              background: "rgba(184, 86, 47, 0.92)",
              border: "1px solid rgba(255, 255, 255, 0.52)",
              borderRadius: "999px",
              color: "#fffaf3",
              fontSize: "14px",
              fontWeight: "700",
              lineHeight: "44px",
              textAlign: "center",
            },
          ]}
        >
          {markerStores.map((store) => (
            <MapMarker
              key={store.id}
              clickable
              onClick={() => setSelectedStore(store)}
              position={store.position}
              title={store.store_name}
            />
          ))}
        </MarkerClusterer>

        {selectedStore ? (
          <StoreOverlay
            onClose={() => setSelectedStore(null)}
            store={selectedStore}
          />
        ) : null}
      </Map>

      <div className="pointer-events-none absolute left-4 top-4 z-10 max-w-sm rounded-[24px] border border-white/35 bg-[#1f1408]/78 px-4 py-3 text-[#fff8f0] shadow-[0_18px_50px_rgba(12,7,2,0.22)] backdrop-blur md:left-6 md:top-6">
        <p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-[#ffd2b7]">
          Butter Tteok Finder
        </p>
        <h1 className="mt-1 text-xl font-semibold">서울시청 기준 bbox 마커 로드</h1>
        <p className="mt-1 text-sm leading-6 text-[#ffe9d7]">
          현재 뷰포트에서 {markerStores.length}개 마커를 렌더링했고, 조건에 맞는 매장은 총 {total}개입니다.
        </p>
        {bbox ? (
          <p className="mt-2 text-xs leading-5 text-[#ffd8c0]">
            SW {bbox.sw_lat.toFixed(3)}, {bbox.sw_lng.toFixed(3)} / NE{" "}
            {bbox.ne_lat.toFixed(3)}, {bbox.ne_lng.toFixed(3)}
          </p>
        ) : null}
      </div>

      {loading ? (
        <div className="pointer-events-none absolute inset-0 z-20 flex items-center justify-center bg-[#fff8f0]/38 backdrop-blur-[2px]">
          <div className="rounded-full bg-[#1f1408] px-4 py-2 text-sm font-medium text-[#fff8f0] shadow-lg">
            카카오맵 SDK 로딩 중...
          </div>
        </div>
      ) : null}

      {isLoading ? (
        <div className="pointer-events-none absolute right-4 top-4 z-20 rounded-full bg-[#fff8f0]/90 px-4 py-2 text-sm font-medium text-[#1f1408] shadow-lg backdrop-blur md:right-6 md:top-6">
          bbox 기준 매장 조회 중...
        </div>
      ) : null}

      {error ? (
        <div className="absolute bottom-4 left-4 z-20 max-w-sm rounded-[20px] border border-[#7d1f1f33] bg-[#fff4f4] px-4 py-3 text-sm text-[#7d1f1f] shadow-lg md:bottom-6 md:left-6">
          카카오맵 SDK 로드에 실패했습니다. 도메인 등록과 앱 키를 확인하세요.
        </div>
      ) : null}

      {storesError ? (
        <div className="absolute bottom-4 right-4 z-20 max-w-sm rounded-[20px] border border-[#7d1f1f33] bg-[#fff4f4] px-4 py-3 text-sm text-[#7d1f1f] shadow-lg md:bottom-6 md:right-6">
          {storesError}
        </div>
      ) : null}
    </section>
  );
}
