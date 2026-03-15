"use client";

import dynamic from "next/dynamic";

export const DynamicKakaoMap = dynamic(() => import("./KakaoMap"), {
  ssr: false,
});
