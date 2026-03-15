"use client";

import dynamic from "next/dynamic";
import type { Store } from "@/lib/types";

interface RegionStoresMapEntryProps {
  center: {
    lat: number;
    lng: number;
  };
  level: number;
  stores: Store[];
}

const DynamicRegionStoresMap = dynamic(() => import("./RegionStoresMap"), {
  loading: () => (
    <div className="h-[360px] animate-pulse rounded-[28px] border border-[#422e1b14] bg-[#ead8c2] shadow-[0_18px_50px_rgba(25,15,4,0.08)] md:h-[420px]" />
  ),
  ssr: false,
});

export function RegionStoresMapEntry(props: RegionStoresMapEntryProps) {
  return <DynamicRegionStoresMap {...props} />;
}
