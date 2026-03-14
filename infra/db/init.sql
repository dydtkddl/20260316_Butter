-- ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
-- 버터떡 파인더 v1.0 — 데이터베이스 초기화 스크립트
-- 실행 환경: postgis/postgis:16-3.4 Docker 이미지
-- 최초 컨테이너 생성 시 1회 자동 실행됨
-- ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

-- ============================================================
-- 1. 확장 모듈 활성화
-- ============================================================

-- PostGIS: 공간 데이터 타입(GEOMETRY) 및 공간 함수(ST_Within 등) 제공
CREATE EXTENSION IF NOT EXISTS postgis;

-- pg_trgm: trigram 기반 유사 문자열 검색 (매장명 LIKE/유사도 검색)
CREATE EXTENSION IF NOT EXISTS pg_trgm;


-- ============================================================
-- 2. ENUM 타입 정의
-- ============================================================

-- 데이터 수집 출처 플랫폼 식별용
-- 새 플랫폼 추가 시: ALTER TYPE source_platform_enum ADD VALUE 'new_platform';
CREATE TYPE source_platform_enum AS ENUM (
    'kakao_local',      -- 카카오 로컬 키워드 검색 API
    'naver_local',      -- 네이버 지역 검색 API
    'naver_blog',       -- 네이버 블로그 검색 → Scrapy 파싱
    'instagram',        -- 인스타그램 해시태그 (보조, v1.0 선택)
    'manual',           -- 수동 입력
    'other'             -- 기타
);


-- ============================================================
-- 3. stores 테이블 생성
-- ============================================================

CREATE TABLE stores (
    -- PK: BIGSERIAL — 순차 정수, UUID 대비 인덱스 효율적, 단일 DB 환경에 적합
    id              BIGSERIAL       PRIMARY KEY,

    -- 기본 정보
    store_name      VARCHAR(200)    NOT NULL,
    address         VARCHAR(500),                           -- 지번 주소
    road_address    VARCHAR(500),                           -- 도로명 주소
    phone           VARCHAR(20),
    category        VARCHAR(100)    NOT NULL DEFAULT '디저트',
    description     TEXT,

    -- 좌표: DECIMAL(10,7) → 소수점 7자리 ≈ 1.1cm 정밀도
    -- FLOAT 대신 DECIMAL 사용: 부동소수점 오차 방지
    latitude        DECIMAL(10, 7),
    longitude       DECIMAL(10, 7),

    -- PostGIS 공간 컬럼: SRID 4326 = WGS84 (GPS 표준 좌표계)
    -- 트리거에 의해 latitude/longitude로부터 자동 갱신됨
    location        GEOMETRY(Point, 4326),

    -- 수집 출처 정보
    source_url      VARCHAR(2048),                          -- 수집 원본 URL
    source_platform source_platform_enum NOT NULL,          -- 수집 플랫폼
    data_source     VARCHAR(50)     NOT NULL DEFAULT 'api_collector',

    -- 외부 서비스 고유 ID (중복 방지 키)
    kakao_place_id  VARCHAR(50),
    naver_place_id  VARCHAR(50),

    -- 상태 플래그
    is_active       BOOLEAN         NOT NULL DEFAULT true,  -- false면 서비스에서 미노출
    is_verified     BOOLEAN         NOT NULL DEFAULT false, -- 수동 검증 완료 여부

    -- SEO 지역 페이지용 시/도 분류
    region          VARCHAR(50),

    -- 타임스탬프 (모두 timezone-aware)
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    last_crawled_at TIMESTAMPTZ     NOT NULL DEFAULT NOW(),

    -- 유니크 제약: 각각 NULL 허용 (PostgreSQL에서 UNIQUE는 NULL끼리 중복 허용)
    CONSTRAINT uq_stores_source_url     UNIQUE (source_url),
    CONSTRAINT uq_stores_kakao_place_id UNIQUE (kakao_place_id),
    CONSTRAINT uq_stores_naver_place_id UNIQUE (naver_place_id)
);

-- 컬럼 설명 코멘트
COMMENT ON TABLE  stores                    IS '버터떡 판매 매장 정보 테이블';
COMMENT ON COLUMN stores.id                 IS 'PK, auto-increment (BIGSERIAL)';
COMMENT ON COLUMN stores.latitude           IS 'WGS84 위도, DECIMAL(10,7) ≈ 1.1cm 정밀도';
COMMENT ON COLUMN stores.longitude          IS 'WGS84 경도, DECIMAL(10,7) ≈ 1.1cm 정밀도';
COMMENT ON COLUMN stores.location           IS 'PostGIS Point, 트리거로 lat/lng에서 자동 생성. ST_MakePoint(lng, lat) 순서 주의';
COMMENT ON COLUMN stores.source_url         IS '데이터 수집 원본 URL, UNIQUE 제약으로 중복 방지';
COMMENT ON COLUMN stores.kakao_place_id     IS '카카오 로컬 API place ID, UNIQUE 제약';
COMMENT ON COLUMN stores.naver_place_id     IS '네이버 지역 검색 place ID, UNIQUE 제약';
COMMENT ON COLUMN stores.region             IS '시/도 단위 지역명 (예: 서울특별시), SEO 지역 페이지 필터링용';
COMMENT ON COLUMN stores.is_active          IS 'false면 서비스 쿼리에서 제외 (좌표 누락 등)';
COMMENT ON COLUMN stores.data_source        IS '수집 파이프라인 식별자 (api_collector, scrapy_crawler 등)';


-- ============================================================
-- 4. 인덱스 생성 (6개)
-- ============================================================

-- 4-1. GiST 공간 인덱스: bbox 쿼리(ST_Within + ST_MakeEnvelope)의 핵심 성능 인덱스
CREATE INDEX idx_stores_location_gist
    ON stores USING GIST (location);

-- 4-2. 복합 공간+활성 파셜 인덱스: 서비스 쿼리 최적화
--      "is_active=true인 매장 중 bbox 내" → 가장 빈번한 쿼리 패턴
CREATE INDEX idx_stores_active_location
    ON stores USING GIST (location)
    WHERE is_active = true;

-- 4-3. 활성 매장 파셜 인덱스: is_active 필터링 가속
CREATE INDEX idx_stores_active
    ON stores (is_active)
    WHERE is_active = true;

-- 4-4. Trigram GIN 인덱스: 매장명 부분 문자열 검색 (ILIKE '%키워드%')
CREATE INDEX idx_stores_name_trgm
    ON stores USING GIN (store_name gin_trgm_ops);

-- 4-5. region 파셜 인덱스: SEO 지역 페이지 (/stores/[region]) 필터링
CREATE INDEX idx_stores_region
    ON stores (region)
    WHERE is_active = true;

-- 4-6. last_crawled_at 인덱스: 오래된 데이터 재수집 대상 조회
CREATE INDEX idx_stores_last_crawled
    ON stores (last_crawled_at);


-- ============================================================
-- 5. 함수 정의
-- ============================================================

-- 5-1. location 자동 갱신 함수
--      latitude/longitude가 설정되면 PostGIS Point로 변환
--      ⚠️ ST_MakePoint(longitude, latitude) — 경도가 먼저!
CREATE OR REPLACE FUNCTION fn_update_location_from_coords()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.latitude IS NOT NULL AND NEW.longitude IS NOT NULL THEN
        NEW.location := ST_SetSRID(
            ST_MakePoint(NEW.longitude, NEW.latitude),
            4326
        );
    ELSE
        NEW.location := NULL;
    END IF;
    RETURN NEW;
END;

$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION fn_update_location_from_coords()
    IS 'lat/lng → PostGIS Point 자동 변환. ST_MakePoint(lng, lat) 순서.';


-- 5-2. updated_at 자동 갱신 함수
CREATE OR REPLACE FUNCTION fn_update_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at := NOW();
    RETURN NEW;
END;

$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION fn_update_timestamp()
    IS 'UPDATE 시 updated_at 컬럼을 현재 시각으로 자동 갱신';


-- ============================================================
-- 6. 트리거 생성 (3개)
-- ============================================================

-- 6-1. INSERT 시 location 자동 생성
CREATE TRIGGER trg_stores_location_insert
    BEFORE INSERT ON stores
    FOR EACH ROW
    EXECUTE FUNCTION fn_update_location_from_coords();

-- 6-2. UPDATE 시 lat/lng 변경되면 location 자동 갱신
--      WHEN 절: lat 또는 lng가 실제로 변경된 경우에만 실행 (불필요한 트리거 방지)
CREATE TRIGGER trg_stores_location_update
    BEFORE UPDATE ON stores
    FOR EACH ROW
    WHEN (
        OLD.latitude  IS DISTINCT FROM NEW.latitude
        OR OLD.longitude IS DISTINCT FROM NEW.longitude
    )
    EXECUTE FUNCTION fn_update_location_from_coords();

-- 6-3. UPDATE 시 updated_at 자동 갱신
CREATE TRIGGER trg_stores_updated_at
    BEFORE UPDATE ON stores
    FOR EACH ROW
    EXECUTE FUNCTION fn_update_timestamp();


-- ============================================================
-- 7. 초기화 완료 확인용 로그
-- ============================================================
DO $$
BEGIN
    RAISE NOTICE '━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━';
    RAISE NOTICE '버터떡 파인더 DB 초기화 완료';
    RAISE NOTICE '  테이블: stores';
    RAISE NOTICE '  인덱스: 6개';
    RAISE NOTICE '  트리거: 3개';
    RAISE NOTICE '  함수:   2개';
    RAISE NOTICE '━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━';
END;

$$;
