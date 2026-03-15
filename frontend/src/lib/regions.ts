import { REGION_VIEWPORTS } from "@/lib/constants";

export const REGION_NAMES = Object.keys(REGION_VIEWPORTS);

export function decodeRegionParam(region: string): string {
  try {
    return decodeURIComponent(region);
  } catch {
    return region;
  }
}

export function encodeRegionPath(region: string): string {
  return `/stores/${encodeURIComponent(region)}`;
}
