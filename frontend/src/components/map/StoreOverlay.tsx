"use client";

import { CustomOverlayMap } from "react-kakao-maps-sdk";
import type { Store } from "@/lib/types";

interface MarkerStore extends Store {
  position: {
    lat: number;
    lng: number;
  };
}

interface StoreOverlayProps {
  store: MarkerStore;
  onClose: () => void;
}

export function StoreOverlay({ store, onClose }: StoreOverlayProps) {
  const address = store.road_address || store.address || "주소 정보 없음";
  const phone = store.phone || "전화번호 없음";
  const category = store.category || "미분류";
  const kakaoLink = `https://map.kakao.com/link/map/${encodeURIComponent(
    store.store_name,
  )},${store.position.lat},${store.position.lng}`;

  return (
    <CustomOverlayMap position={store.position} yAnchor={1.18} zIndex={30}>
      <section className="w-[260px] rounded-[22px] border border-white/10 bg-[#111111]/95 p-4 text-[#fff7ef] shadow-[0_24px_60px_rgba(0,0,0,0.28)] backdrop-blur">
        <div className="flex items-start justify-between gap-3">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-[#ffbe93]">
              {store.source_platform}
            </p>
            <h2 className="mt-1 text-lg font-semibold leading-6">{store.store_name}</h2>
          </div>

          <button
            aria-label="닫기"
            className="rounded-full border border-white/10 px-2 py-1 text-xs text-[#ffd7b9] transition hover:border-white/30 hover:text-white"
            onClick={onClose}
            type="button"
          >
            X
          </button>
        </div>

        <dl className="mt-3 space-y-2 text-sm leading-6 text-[#f5dcc7]">
          <div>
            <dt className="text-[11px] uppercase tracking-[0.2em] text-[#ffbe93]">Address</dt>
            <dd>{address}</dd>
          </div>
          <div>
            <dt className="text-[11px] uppercase tracking-[0.2em] text-[#ffbe93]">Phone</dt>
            <dd>{phone}</dd>
          </div>
          <div>
            <dt className="text-[11px] uppercase tracking-[0.2em] text-[#ffbe93]">Category</dt>
            <dd>
              {category}
              {store.region ? ` · ${store.region}` : ""}
            </dd>
          </div>
        </dl>

        <a
          className="mt-4 inline-flex rounded-full bg-[#ff8d5b] px-4 py-2 text-sm font-semibold text-[#1d0d02] transition hover:bg-[#ffa779]"
          href={kakaoLink}
          rel="noreferrer"
          target="_blank"
        >
          카카오맵에서 보기
        </a>
      </section>
    </CustomOverlayMap>
  );
}
