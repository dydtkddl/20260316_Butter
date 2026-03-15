"use client";

import dynamic from "next/dynamic";

export const DynamicKakaoMap = dynamic(() => import("./KakaoMap"), {
  loading: () => (
    <div className="flex h-screen w-screen items-center justify-center bg-[linear-gradient(180deg,#fff8f0_0%,#f6efe4_45%,#f1dfcb_100%)]">
      <div className="rounded-[28px] border border-[#422e1b14] bg-white/80 px-6 py-4 text-sm font-medium text-[#5b4430] shadow-[0_18px_50px_rgba(25,15,4,0.08)]">
        지도를 준비하는 중입니다...
      </div>
    </div>
  ),
  ssr: false,
});
