"use client";

import { Map, useKakaoLoader } from "react-kakao-maps-sdk";
import { DEFAULT_CENTER, DEFAULT_LEVEL } from "@/lib/constants";

const KAKAO_LIBRARIES = ["clusterer", "services"] as const;

export default function KakaoMap() {
  const appkey = process.env.NEXT_PUBLIC_KAKAO_JS_KEY ?? "";
  const [loading, error] = useKakaoLoader({
    appkey,
    libraries: [...KAKAO_LIBRARIES],
  });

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
      />

      <div className="pointer-events-none absolute left-4 top-4 z-10 max-w-sm rounded-[24px] border border-white/35 bg-[#1f1408]/78 px-4 py-3 text-[#fff8f0] shadow-[0_18px_50px_rgba(12,7,2,0.22)] backdrop-blur md:left-6 md:top-6">
        <p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-[#ffd2b7]">
          Butter Tteok Finder
        </p>
        <h1 className="mt-1 text-xl font-semibold">카카오맵 SDK 연결 완료</h1>
        <p className="mt-1 text-sm leading-6 text-[#ffe9d7]">
          초기 중심은 서울시청이며, 다음 단계에서 bbox 마커와 매장 데이터를 연결합니다.
        </p>
      </div>

      {loading ? (
        <div className="pointer-events-none absolute inset-0 z-20 flex items-center justify-center bg-[#fff8f0]/38 backdrop-blur-[2px]">
          <div className="rounded-full bg-[#1f1408] px-4 py-2 text-sm font-medium text-[#fff8f0] shadow-lg">
            카카오맵 SDK 로딩 중...
          </div>
        </div>
      ) : null}

      {error ? (
        <div className="absolute bottom-4 left-4 z-20 max-w-sm rounded-[20px] border border-[#7d1f1f33] bg-[#fff4f4] px-4 py-3 text-sm text-[#7d1f1f] shadow-lg md:bottom-6 md:left-6">
          카카오맵 SDK 로드에 실패했습니다. 도메인 등록과 앱 키를 확인하세요.
        </div>
      ) : null}
    </section>
  );
}
