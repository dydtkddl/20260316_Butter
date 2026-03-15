export interface Store {
  id: number;
  store_name: string;
  address: string | null;
  road_address: string | null;
  latitude: string | null;
  longitude: string | null;
  phone: string | null;
  category: string | null;
  source_platform: string;
  region: string | null;
}

export interface StoreDetail extends Store {
  description: string | null;
  source_url: string | null;
  kakao_place_id: string | null;
  naver_place_id: string | null;
  is_active: boolean;
  is_verified: boolean;
  created_at: string;
  updated_at: string;
  last_crawled_at: string;
}

export interface StoresListResponse {
  status: "success";
  count: number;
  total: number;
  data: Store[];
  cached_at: string | null;
}

export interface StatsResponse {
  total_stores: number;
  active_stores: number;
  by_region: Record<string, number>;
  by_source: Record<string, number>;
  last_updated: string | null;
}

export interface ErrorResponse {
  status: "error";
  code: number;
  message: string;
  detail: unknown | null;
}

export interface BboxParams {
  sw_lat: number;
  sw_lng: number;
  ne_lat: number;
  ne_lng: number;
  limit?: number;
  offset?: number;
  keyword?: string;
}
