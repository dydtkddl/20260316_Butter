"use client";

import { useEffect } from "react";
import { usePathname } from "next/navigation";
import Script from "next/script";

declare global {
  interface Window {
    dataLayer: unknown[];
    gtag?: (
      command: "js" | "config" | "event",
      targetId: string | Date,
      config?: Record<string, string>,
    ) => void;
  }
}

function resolveTrafficChannel(referrer: string): string {
  const normalized = referrer.toLowerCase();

  if (
    normalized.includes("chatgpt") ||
    normalized.includes("perplexity") ||
    normalized.includes("claude")
  ) {
    return "AI Search";
  }

  return "Direct / Other";
}

export function GoogleAnalytics() {
  const measurementId = process.env.NEXT_PUBLIC_GA_MEASUREMENT_ID?.trim();
  const pathname = usePathname();

  useEffect(() => {
    if (!measurementId || !window.gtag) {
      return;
    }

    const referrer = document.referrer;
    const trafficChannel = resolveTrafficChannel(referrer);
    const pagePath = pathname;

    window.gtag("event", "page_view", {
      page_path: pagePath,
      page_referrer: referrer,
      traffic_channel: trafficChannel,
    });

    if (trafficChannel === "AI Search") {
      window.gtag("event", "ai_search_referral", {
        page_path: pagePath,
        page_referrer: referrer,
        traffic_channel: trafficChannel,
      });
    }
  }, [measurementId, pathname]);

  if (!measurementId) {
    return null;
  }

  return (
    <>
      <Script
        async
        src={`https://www.googletagmanager.com/gtag/js?id=${measurementId}`}
        strategy="afterInteractive"
      />
      <Script id="ga-init" strategy="afterInteractive">
        {`
          window.dataLayer = window.dataLayer || [];
          function gtag(){window.dataLayer.push(arguments);}
          window.gtag = gtag;
          gtag('js', new Date());
          gtag('config', '${measurementId}', { send_page_view: false });
        `}
      </Script>
    </>
  );
}
