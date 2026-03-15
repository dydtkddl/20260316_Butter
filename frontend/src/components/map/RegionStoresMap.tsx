"use client";

import { Map, MapMarker, useKakaoLoader } from "react-kakao-maps-sdk";
import type { Store } from "@/lib/types";

interface RegionStoresMapProps {
  center: {
    lat: number;
    lng: number;
  };
  level: number;
  stores: Store[];
}

interface MarkerStore extends Store {
  position: {
    lat: number;
    lng: number;
  };
}

const KAKAO_LIBRARIES = ["clusterer", "services"] as const;

export default function RegionStoresMap({
  center,
  level,
  stores,
}: RegionStoresMapProps) {
  const appkey = process.env.NEXT_PUBLIC_KAKAO_JS_KEY ?? "";
  const [loading, error] = useKakaoLoader({
    appkey,
    libraries: [...KAKAO_LIBRARIES],
  });

  const markerStores = stores.reduce<MarkerStore[]>((accumulator, store) => {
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
  }, []);

  if (!appkey) {
    return (
      <div className="rounded-[24px] border border-[#422e1b1a] bg-white/80 p-6 text-sm text-[#7d1f1f]">
        NEXT_PUBLIC_KAKAO_JS_KEY가 비어 있어 지역 지도를 렌더링할 수 없습니다.
      </div>
    );
  }

  return (
    <div className="relative overflow-hidden rounded-[28px] border border-[#422e1b14] bg-[#f6efe4] shadow-[0_18px_50px_rgba(25,15,4,0.12)]">
      <Map center={center} className="h-[360px] w-full md:h-[420px]" level={level}>
        {markerStores.map((store) => (
          <MapMarker
            key={store.id}
            position={store.position}
            title={store.store_name}
          />
        ))}
      </Map>

      {loading ? (
        <div className="pointer-events-none absolute inset-0 flex items-center justify-center bg-[#fff8f0]/55 backdrop-blur-[2px]">
          <span className="rounded-full bg-[#1f1408] px-4 py-2 text-sm font-medium text-[#fff8f0]">
            지역 지도 로딩 중...
          </span>
        </div>
      ) : null}

      {error ? (
        <div className="absolute bottom-4 left-4 rounded-full bg-[#fff4f4] px-4 py-2 text-sm text-[#7d1f1f] shadow-lg">
          카카오맵 SDK 로드에 실패했습니다.
        </div>
      ) : null}
    </div>
  );
}
