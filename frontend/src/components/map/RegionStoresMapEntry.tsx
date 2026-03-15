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
  ssr: false,
});

export function RegionStoresMapEntry(props: RegionStoresMapEntryProps) {
  return <DynamicRegionStoresMap {...props} />;
}
