"use client";

import Script from "next/script";

interface KakaoAdfitProps {
  className?: string;
}

export function KakaoAdfit({ className }: KakaoAdfitProps) {
  const unitId = process.env.NEXT_PUBLIC_KAKAO_ADFIT_UNIT_ID?.trim();

  if (!unitId) {
    return null;
  }

  return (
    <section
      className={`rounded-[24px] border border-[#422e1b14] bg-white/80 p-4 shadow-[0_18px_40px_rgba(25,15,4,0.08)] ${className ?? ""}`.trim()}
    >
      <p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-[#8f3918]">
        Kakao AdFit
      </p>
      <div
        className="kakao_ad_area mt-3"
        data-ad-height="250"
        data-ad-unit={unitId}
        data-ad-width="320"
      />
      <Script
        async
        src="https://t1.daumcdn.net/kas/static/ba.min.js"
        strategy="afterInteractive"
      />
    </section>
  );
}
