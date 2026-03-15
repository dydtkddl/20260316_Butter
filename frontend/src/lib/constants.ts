export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.trim() || "http://localhost:8001/api/v1";

export const DEFAULT_CENTER = {
  lat: 37.5665,
  lng: 126.978,
} as const;

export const DEFAULT_LEVEL = 8;
export const DEBOUNCE_MS = 300;
export const FETCH_LIMIT = 500;

export const KOREA_BOUNDS = {
  south: 33.0,
  west: 124.0,
  north: 39.0,
  east: 132.0,
} as const;

export const REGION_VIEWPORTS: Record<
  string,
  { lat: number; lng: number; level: number }
> = {
  서울특별시: { lat: 37.5665, lng: 126.978, level: 8 },
  인천광역시: { lat: 37.4563, lng: 126.7052, level: 8 },
  부산광역시: { lat: 35.1796, lng: 129.0756, level: 8 },
  대전광역시: { lat: 36.3504, lng: 127.3845, level: 8 },
  제주특별자치도: { lat: 33.4996, lng: 126.5312, level: 9 },
  충청북도: { lat: 36.6357, lng: 127.4917, level: 9 },
  대구광역시: { lat: 35.8714, lng: 128.6014, level: 8 },
  광주광역시: { lat: 35.1595, lng: 126.8526, level: 8 },
  전북특별자치도: { lat: 35.8242, lng: 127.148, level: 9 },
  경기도: { lat: 37.4138, lng: 127.5183, level: 9 },
  강원특별자치도: { lat: 37.8228, lng: 128.1555, level: 9 },
  충청남도: { lat: 36.6588, lng: 126.6728, level: 9 },
  울산광역시: { lat: 35.5384, lng: 129.3114, level: 8 },
  전라남도: { lat: 34.8679, lng: 126.991, level: 9 },
};
