"use client";

import { useEffect } from "react";

declare global {
  interface Window {
    adsbygoogle?: unknown[];
  }
}

interface AdSenseSlotProps {
  className?: string;
  format?: "auto" | "horizontal" | "rectangle";
  minHeight?: number;
  slotId: string;
  title: string;
}

export function AdSenseSlot({
  className,
  format = "auto",
  minHeight = 180,
  slotId,
  title,
}: AdSenseSlotProps) {
  const publisherId = process.env.NEXT_PUBLIC_ADSENSE_PUBLISHER_ID?.trim();

  useEffect(() => {
    if (!publisherId) {
      return;
    }

    window.adsbygoogle = window.adsbygoogle ?? [];
    window.adsbygoogle.push({});
  }, [publisherId]);

  if (!publisherId) {
    return (
      <section
        className={`rounded-[24px] border border-dashed border-[#b8b0a6] bg-[#e7e2dc] p-4 text-[#5d5650] ${className ?? ""}`.trim()}
        style={{ minHeight }}
      >
        <p className="text-xs font-semibold uppercase tracking-[0.22em] text-[#7c736b]">
          Google AdSense Placeholder
        </p>
        <p className="mt-3 text-sm">
          광고 영역: {title}
        </p>
      </section>
    );
  }

  return (
    <section className={className} style={{ minHeight }}>
      <ins
        className="adsbygoogle"
        data-ad-client={publisherId}
        data-ad-format={format}
        data-ad-slot={slotId}
        style={{ display: "block", minHeight }}
      />
    </section>
  );
}
