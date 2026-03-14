CLAUDE.md — 버터떡 파인더 v1.0 개발 컨텍스트

현재 진행 상황

- 마지막 완료 단계: [A-1] ✅
- 현재 수행할 단계: [A-2]
- 전체 진행률: 1/27

절대 규칙

1. 현재 단계만 수행. 다음 단계 파일 미리 만들지 말 것
2. 파일 생성 후 반드시 검증 명령어 제시
3. 검증 실패 시 수정. "통과"라고 할 때까지 다음 단계 금지
4. 엔터프라이즈급: 타입힌트 100%, docstring, 에러핸들링, 하드코딩 금지
5. 설계서 코드 맹목적 복붙 금지
6. 매 파일 작성 후 한 줄 요약
7. 기존 파일 수정 시 이유 먼저 설명

룩업 테이블
A-1 ✅ 프로젝트 루트, git init, .gitignore
A-2 ⬜ .env 작성
A-3 ⬜ infra/db/init.sql
A-4 ⬜ docker-compose.yml (postgres + redis)
A-5 ⬜ DB 검증
B-1 ⬜ crawler/ 디렉토리 구조
B-2 ⬜ crawler/requirements.txt + venv
B-3 ⬜ crawler/config/keywords.yaml
B-4 ⬜ crawler/collectors/base.py
B-5 ⬜ crawler/collectors/kakao_collector.py
B-6 ⬜ crawler/collectors/naver_collector.py
B-7 ⬜ crawler/pipeline/cleaner.py
B-8 ⬜ crawler/pipeline/geocoder.py
B-9 ⬜ crawler/pipeline/db_writer.py
B-10 ⬜ crawler/main.py → DB 100건+
B-11 ⬜ 데이터 품질 검증
C-1 ⬜ backend/ 디렉토리 구조
C-2 ⬜ backend/requirements.txt + venv
C-3 ⬜ backend/app/config.py
C-4 ⬜ backend/app/database.py
C-5 ⬜ backend/app/schemas/store.py
C-6 ⬜ backend/app/utils/cache.py
C-7 ⬜ backend/app/utils/errors.py
C-8 ⬜ backend/app/crud/store.py
C-9 ⬜ backend/app/routers/stores.py
C-10 ⬜ backend/app/main.py
C-11 ⬜ API 통합 테스트 7종

기술스택

- Backend: FastAPI + PostgreSQL/PostGIS + Redis
- Crawler: httpx(async) + Scrapy(보조)
- Map: Kakao Map JS SDK + REST Geocoding
- Container: Docker Compose
- Frontend: Next.js (나중에)

핵심 주의사항

- ST_MakePoint(longitude, latitude) — 경도 먼저!
- ST_MakeEnvelope(sw_lng, sw_lat, ne_lng, ne_lat, 4326)
- Kakao API: x=경도, y=위도
- Naver API: KATECH→WGS84 변환 필요 (pyproj)
- /api/v1/stores/stats 라우트를 /{store_id} 위에 등록

2. 단계 완료할 때마다 CLAUDE.md 업데이트

매 단계를 통과할 때마다 이렇게 말하면 됩니다:

"A-2 통과. CLAUDE.md의 A-2를 ✅로 바꾸고 현재 단계를 A-3으로 업데이트해."

3. 컨텍스트가 압축된 게 느껴지면

이렇게 말하세요:

"CLAUDE.md 읽고 현재 상황 파악해. 지금 어디까지 했고 다음에 뭐 해야 하는지 말해봐."

Claude Code는 파일 시스템을 읽을 수 있으므로, CLAUDE.md에 적힌 내용을 기반으로 맥락을 복구합니다.

4. 복잡한 결정 사항은 ADR로 남기기

기술적으로 중요한 결정이 있었으면 짧게 기록해두면 좋습니다:

결정 로그

- A-3: stores 테이블 PK를 BIGSERIAL로 선택 (UUID 대비 인덱스 효율)
- B-5: 카카오 API 응답에서 x=경도, y=위도 확인 완료
- B-6: pyproj EPSG:5178→4326 변환 정상 동작 확인

DESIGN_REFERENCE.md — 버터떡 파인더 v1.0 확정 설계 레퍼런스

이 문서는 Claude Code가 컨텍스트를 잃었을 때 읽어야 할 전체 설계 기준서입니다.
모든 기술 선택, DB 스키마, API 명세, 파일 구조, 수집 로직, 수익화 전략이 확정 상태로 기록되어 있습니다.
이 문서의 내용과 충돌하는 코드를 작성하지 마십시오.

1. 프로젝트 개요

1-1. 기본 정보

- 프로젝트명: 버터떡 파인더 (Butter Tteok Finder)
- 버전: v1.0 MVP
- 목적: 전국의 버터떡 판매 매장 정보를 API/크롤링으로 수집하여 카카오맵 위에 시각화하는 웹 서비스
- 트렌드 맥락: 2026년 3월 기준 SNS에서 급부상 중인 디저트. 유행 수명 약 1개월. 빠른 런칭이 중요하지만 코드 품질과 설계 깊이를 타협하지 않는다.
- 개발자: 풀스택 시니어 1인 (Linux, Python, TypeScript, Docker 능숙). Claude Code와 페어 프로그래밍으로 순차 구현.

1-2. MVP 핵심 목표

1. 인스타그램, 네이버 블로그, 카카오 로컬 등에서 버터떡 판매처 데이터를 수집한다.
2. 수집된 매장을 카카오맵 위에 마커로 표시하고, 기본 매장 정보(이름, 주소, 좌표, 출처 URL)를 인포윈도우로 제공한다.
3. 수집 → 정제 → 지오코딩 → DB 적재 파이프라인을 자동화하여 매일 데이터를 갱신한다.

1-3. 장기 비전

- v2.0: 매장 점주가 직접 재고·메뉴를 관리하는 기능 추가
- 유행 종료 시: "디저트 파인더"로 피벗 가능 (키워드만 교체, 코드 구조 재활용)
- 이 문서에서는 v1.0 MVP에만 집중

1-4. 수익화 전략 (3단 로켓)
| 순서 | 수단 | 설정 소요 | Day 1 수익 |
|------|------|----------|-----------|
| 1단 | 쿠팡 파트너스 | 가입 즉시 | ✅ 가능 |
| 2단 | 카카오 애드핏 | 1~7일 심사 | △ 조건부 |
| 3단 | Google AdSense | 2일~4주 심사 | ❌ 대기 |

2. 확정 기술 스택

| 영역         | 확정 선택                                         | 핵심 선택 이유                                                                  |
| ------------ | ------------------------------------------------- | ------------------------------------------------------------------------------- |
| 프론트엔드   | Next.js 15+ (App Router)                          | react-kakao-maps-sdk 공식 지원, ISR로 SEO+데이터 갱신 양립                      |
| 백엔드       | FastAPI (Python 3.12+)                            | 크롤러와 언어 통일, async-native + asyncpg, Pydantic v2 자동 검증, 자동 Swagger |
| 데이터베이스 | PostgreSQL 16 + PostGIS 3.4                       | GiST 인덱스 bbox 쿼리 최적화, 풍부한 공간 함수, ACID + 유니크 제약              |
| 데이터 수집  | httpx(async) 주력 + Scrapy+scrapy-playwright 보조 | API 수집 80%는 httpx로 경량 처리, HTML 크롤링은 Scrapy 파이프라인               |
| 지도 API     | Kakao Map JS SDK + REST Geocoding                 | 한국 주소 최고 정확도, WGS84 직접 반환, 일 30만건 무료                          |
| 스케줄러     | APScheduler                                       | 단일 프로세스 내 코드 기반 스케줄, Docker 친화                                  |
| 캐시         | Redis 7                                           | bbox 쿼리 결과 + 지오코딩 결과 캐싱                                             |
| 컨테이너     | Docker Compose                                    | 6개 서비스 일괄 관리, 환경 재현성                                               |

탈락 기술 및 사유 (변경 금지)

- Nuxt.js: 카카오맵 Vue 래퍼 성숙도 부족
- SvelteKit: 카카오맵 래퍼 전무, 한국어 레퍼런스 희소
- NestJS: 크롤러(Python)와 언어 분리, TypeORM spatial 미성숙
- Django REST Framework: v1.0 MVP에 과도한 오버헤드, 동기 기반
- MySQL: 공간 함수 PostGIS 대비 제한적
- MongoDB: 관계형 데이터에 부적합, bbox 쿼리 성능 열위
- Celery Beat: 1인 MVP에 과도한 분산 태스크 큐
- Naver Map API: KATECH 좌표계 변환 부담, React 래퍼 미성숙
- Google Maps: 한국 지도 데이터 제한, 유료

3. 디렉토리 구조 (확정)
   butter-tteok-finder/
   ├── backend/
   │ ├── app/
   │ │ ├── init.py
   │ │ ├── main.py # FastAPI 앱 진입점
   │ │ ├── config.py # pydantic-settings 기반 설정
   │ │ ├── database.py # SQLAlchemy async 엔진/세션
   │ │ ├── routers/
   │ │ │ ├── init.py
   │ │ │ └── stores.py # /api/v1/stores 엔드포인트
   │ │ ├── schemas/
   │ │ │ ├── init.py
   │ │ │ └── store.py # Pydantic 요청/응답 모델
   │ │ ├── crud/
   │ │ │ ├── init.py
   │ │ │ └── store.py # DB 쿼리 로직
   │ │ └── utils/
   │ │ ├── init.py
   │ │ ├── cache.py # Redis 캐시 유틸
   │ │ └── errors.py # 글로벌 에러 핸들러
   │ ├── requirements.txt
   │ └── Dockerfile
   ├── crawler/
   │ ├── collectors/
   │ │ ├── init.py
   │ │ ├── base.py # StoreItem 모델 + BaseCollector ABC
   │ │ ├── kakao_collector.py # 카카오 로컬 API 수집기
   │ │ └── naver_collector.py # 네이버 검색 API 수집기
   │ ├── pipeline/
   │ │ ├── init.py
   │ │ ├── cleaner.py # 데이터 정제
   │ │ ├── geocoder.py # 지오코딩 + Redis 캐시
   │ │ └── db_writer.py # DB UPSERT
   │ ├── config/
   │ │ └── keywords.yaml # 수집 키워드 + 지역 목록
   │ ├── main.py # 수집 실행 진입점
   │ ├── scheduler.py # APScheduler 스케줄러
   │ ├── requirements.txt
   │ └── Dockerfile
   ├── frontend/ # (나중에 개발)
   ├── infra/
   │ ├── db/
   │ │ └── init.sql # DDL + 인덱스 + 트리거
   │ └── nginx/
   │ └── conf.d/
   │ └── default.conf
   ├── docker-compose.yml
   ├── .env
   ├── .env.example
   ├── .gitignore
   ├── CLAUDE.md # Claude Code 운영 상태 추적
   ├── DESIGN_REFERENCE.md # 이 문서
   └── README.md
4. 데이터베이스 스키마 (확정)

4-1. stores 테이블sql
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE TYPE source_platform_enum AS ENUM (
'kakao_local', 'naver_local', 'naver_blog',
'instagram', 'manual', 'other'
);

CREATE TABLE stores (
id BIGSERIAL PRIMARY KEY,
store_name VARCHAR(200) NOT NULL,
address VARCHAR(500),
road_address VARCHAR(500),
latitude DECIMAL(10, 7),
longitude DECIMAL(10, 7),
location GEOMETRY(Point, 4326),
phone VARCHAR(20),
category VARCHAR(100) DEFAULT '디저트',
description TEXT,
source_url VARCHAR(2048) UNIQUE,
source_platform source_platform_enum NOT NULL,
kakao_place_id VARCHAR(50) UNIQUE,
naver_place_id VARCHAR(50) UNIQUE,
data_source VARCHAR(50) NOT NULL DEFAULT 'api_collector',
is_active BOOLEAN NOT NULL DEFAULT true,
is_verified BOOLEAN NOT NULL DEFAULT false,
region VARCHAR(50),
created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
last_crawled_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
4-2. PK 선택 근거
BIGSERIAL (auto-increment). UUID는 128비트로 인덱스가 크고 정렬 성능이 떨어지며, 단일 DB 환경에서 분산 ID 생성 장점 불필요.

4-3. 컬럼 정밀도

- latitude/longitude: DECIMAL(10,7) — 소수점 7자리 ≈ 1.1cm 정밀도
- location: GEOMETRY(Point, 4326) — SRID 4326 = WGS84

4-4. 인덱스 전략 (6개)

| 인덱스명                   | 타입             | 대상                          | 용도                  |
| -------------------------- | ---------------- | ----------------------------- | --------------------- |
| idx_stores_location_gist   | GiST             | location                      | bbox 공간 쿼리        |
| idx_stores_active          | B-tree (partial) | is_active WHERE true          | 서비스 쿼리 필터      |
| idx_stores_name_trgm       | GIN (trigram)    | store_name                    | 매장명 검색 ILIKE     |
| idx_stores_region          | B-tree (partial) | region WHERE is_active=true   | 지역 페이지 필터      |
| idx_stores_active_location | GiST (partial)   | location WHERE is_active=true | 서비스 bbox+활성 복합 |
| idx_stores_last_crawled    | B-tree           | last_crawled_at               | 재수집 대상 조회      |

4-5. 트리거 (3개)

1. trg_stores_location_insert: INSERT 시 lat/lng → location 자동 생성
2. trg_stores_location_update: UPDATE 시 lat/lng 변경되면 location 갱신
3. trg_stores_updated_at: UPDATE 시 updated_at 자동 갱신

4-6. 좌표 순서 (절대 주의)

- ST_MakePoint(longitude, latitude) — 경도 먼저, 위도 나중
- ST_MakeEnvelope(sw_lng, sw_lat, ne_lng, ne_lat, 4326) — (xmin, ymin, xmax, ymax)
- 카카오 API: x = 경도(longitude), y = 위도(latitude)
- 네이버 API: mapx/mapy = KATECH 좌표 → pyproj로 WGS84 변환 필요

4-7. UPSERT 전략

- kakao_place_id 존재 시: ON CONFLICT (kakao_place_id) DO UPDATE
- kakao_place_id 없고 source_url 존재 시: ON CONFLICT (source_url) DO UPDATE
- 둘 다 없으면: 로그 경고 후 스킵
- COALESCE(EXCLUDED.col, stores.col): 새 데이터가 NULL이면 기존 값 유지
- `WHERE stores.updated_at sw_lat |
  | ne_lng | float | ✅ | — | 124.0 ~ 132.0, > sw_lng |
  | limit | int | ❌ | 200 | 1 ~ 500 |
  | offset | int | ❌ | 0 | ≥ 0 |
  | keyword | string | ❌ | — | max 100자 |

5-3. Redis 캐싱 전략

- bbox 캐시 키: stores:bbox:{sw_lat:.3f}:{sw_lng:.3f}:{ne_lat:.3f}:{ne_lng:.3f}:{limit}
- bbox TTL: 300초 (5분)
- stats 캐시 키: stores:stats
- stats TTL: 600초 (10분)
- 지오코딩 캐시 키: geocode:{md5(address)}
- 지오코딩 TTL: 30일
- 무효화: 크롤러 UPSERT 완료 시 stores:\* 패턴 키 삭제

5-4. 응답 형식json
{
"status": "success" | "error",
"count": 2,
"total": 157,
"data": [...],
"cached_at": "ISO8601"
}
에러 시:json
{
"status": "error",
"code": 400 | 404 | 500,
"message": "설명",
"detail": {} | null
} 6. 데이터 수집 파이프라인 (확정)

6-1. 수집 소스 및 우선순위

| 소스                   | 방식                          | 우선순위          | 좌표 제공        | 비고                                     |
| ---------------------- | ----------------------------- | ----------------- | ---------------- | ---------------------------------------- |
| 카카오 로컬 API        | httpx REST                    | 1순위 (주력)      | WGS84 직접       | 일 30만건 무료, 페이지당 15건, 최대 45건 |
| 네이버 지역 검색 API   | httpx REST                    | 2순위             | KATECH→변환 필요 | 일 25,000건, Client ID/Secret            |
| 네이버 블로그 검색 API | httpx REST → Scrapy 본문 파싱 | 3순위 (보조)      | 없음→지오코딩    | 주소 추출 후 Kakao Geocoding             |
| Instagram              | scrapy-playwright             | 4순위 (v1.0 선택) | 없음             | 법적 리스크, v1.0에서는 낮은 우선순위    |

6-2. 수집 파이프라인 흐름
APScheduler (03:00, 15:00 KST)
→ 키워드 5개 × 지역 17개 조합
→ 카카오 API 호출 (httpx async, Semaphore(10))
→ 네이버 API 호출
→ StoreItem Pydantic 모델로 파싱
→ cleaner: HTML 제거, 주소 정규화, 전화번호 정리
→ dedup: kakao_place_id > naver_place_id > source_url > 매장명+주소
→ geocoder: 좌표 없으면 Kakao REST Geocoding (Redis 캐시)
→ db_writer: asyncpg UPSERT
→ Redis 캐시 무효화
6-3. 에러 핸들링 정책

- API 429 (할당량 초과): 지수 백오프 1s→2s→4s, 3회 후 다음 사이클로 미룸
- 네트워크 실패: 3회 재시도 후 로그, 기존 DB 데이터 유지
- 지오코딩 실패: lat/lng=NULL, is_active=false, 다음 사이클 재시도
- DB 연결 실패: 컨테이너 재시작, 다음 실행에서 재수집 (멱등)

6-4. 키워드 설정 (keywords.yaml)

- 키워드: "버터떡", "버터떡 맛집", "상하이 버터떡", "버터떡 파는곳", "버터떡 카페"
- 지역: 17개 시/도 (서울~제주), 각각 중심 좌표 포함
- 검색 반경: 20,000m (20km)

7. 시스템 아키텍처 (확정)
   사용자 브라우저
   │ HTTPS
   ▼
   Nginx (리버스 프록시)
   ├── / → Next.js :3000
   ├── /api/\* → FastAPI :8000
   └── 정적 파일 (ads.txt, robots.txt, llms.txt)

FastAPI ↔ Redis (캐시) ↔ PostgreSQL+PostGIS (데이터)
↑
Crawler 컨테이너 (APScheduler → httpx/Scrapy → 정제 → DB)
↓
외부 API: Kakao Local, Kakao Geocoding, Naver Search
서비스 요청 흐름
지도 이동 → bbox 계산 → debounce 300ms
→ GET /api/v1/stores?sw_lat=..&ne_lng=..
→ FastAPI: Redis 캐시 확인
→ 미스: ST_Within(location, ST_MakeEnvelope(...)) 쿼리
→ JSON 응답 + Redis 캐시 저장 (TTL 300s)
→ 프론트엔드 마커 렌더링 8. 환경변수 목록 (확정)

| 변수명                        | 용도            | 예시                                 |
| ----------------------------- | --------------- | ------------------------------------ |
| POSTGRES_DB                   | DB명            | butterttok                           |
| POSTGRES_USER                 | DB 사용자       | butterttok                           |
| POSTGRES_PASSWORD             | DB 비밀번호     | (변경 필수)                          |
| POSTGRES_HOST                 | DB 호스트       | postgres (docker) / localhost (로컬) |
| POSTGRES_PORT                 | DB 포트         | 5432                                 |
| REDIS_HOST                    | Redis 호스트    | redis / localhost                    |
| REDIS_PORT                    | Redis 포트      | 6379                                 |
| REDIS_DB                      | Redis DB 번호   | 0                                    |
| DATABASE_URL                  | SQLAlchemy URL  | postgresql+asyncpg://...             |
| REDIS_URL                     | Redis URL       | redis://redis:6379/0                 |
| KAKAO_REST_API_KEY            | 카카오 REST API | (발급 필요)                          |
| KAKAO_JS_KEY                  | 카카오 JS SDK   | (발급 필요)                          |
| NAVER_CLIENT_ID               | 네이버 API      | (발급 필요)                          |
| NAVER_CLIENT_SECRET           | 네이버 API      | (발급 필요)                          |
| BACKEND_HOST                  | FastAPI 바인드  | 0.0.0.0                              |
| BACKEND_PORT                  | FastAPI 포트    | 8000                                 |
| NEXT_PUBLIC_API_URL           | 프론트→백엔드   | https://butterttok.kr                |
| NEXT_PUBLIC_KAKAO_JS_KEY      | 프론트 카카오맵 | (동일)                               |
| COUPANG_PARTNER_ID            | 쿠팡 파트너스   | (발급 필요)                          |
| ADSENSE_PUBLISHER_ID          | 애드센스        | ca-pub-XXX (승인 후)                 |
| KAKAO_ADFIT_UNIT_ID           | 애드핏          | (승인 후)                            |
| NEXT_PUBLIC_GA_MEASUREMENT_ID | GA4             | G-XXXXXXXXXX                         |
| DOMAIN                        | 배포 도메인     | butterttok.kr                        |
| CERTBOT_EMAIL                 | Let's Encrypt   | (이메일)                             |

9. 개발 순서 (확정 — 순차, 병렬 없음)

Phase A: 인프라
A-1 → A-2 → A-3 → A-4 → A-5

Phase B: 크롤러
B-1 → B-2 → B-3 → B-4 → B-5 → B-6 → B-7 → B-8 → B-9 → B-10 → B-11

Phase C: 백엔드 API
C-1 → C-2 → C-3 → C-4 → C-5 → C-6 → C-7 → C-8 → C-9 → C-10 → C-11

Phase D: 프론트엔드 (나중에)
D-1 ~ D-N (이 문서에서는 정의하지 않음)

10. SEO & GEO 최적화 (확정)

10-1. SEO 전략

- Next.js ISR 24시간 재생성 지역 페이지 (/stores/[region])
- Schema.org JSON-LD: WebSite, LocalBusiness, ItemList, FAQPage
- Core Web Vitals 목표: TTFB<200ms, LCP<1.5s, INP<200ms, CLS<0.1
- Sitemap.xml 자동 생성 (메인 + 17개 지역 + about/privacy/terms)
- 정량적 문구: "전국 버터떡 판매점 157곳" (stats API 연동)

10-2. GEO (AI 검색 최적화) 전략

- robots.txt: AI 검색봇(ChatGPT-User, Claude-Web, PerplexityBot) Allow, 학습봇(GPTBot, CCBot) Disallow
- llms.txt: 사이트 요약, API 정보 포함
- dateModified 메타 포함으로 정보 신선도 증명
- GA4 커스텀 채널 "AI Search"로 AI 검색 유입 추적

11. 수익화 상세 (확정)

11-1. 쿠팡 파트너스

- 수수료: 구매 금액의 ~3%
- 쿠키: 24시간
- 정산: 구매확정 익월 25일 확인, 다다음월 15일 지급
- 최소 지급: 10,000원
- 배치: 인포윈도우 내부, 지역 페이지 하단
- 필수 고지: "쿠팡 파트너스 활동의 일환..." 문구

11-2. Google AdSense

- 모델: CPM (2024년 전환)
- 한국 RPM: $25 (약 2,600~6,500원/1000PV)
- 승인 조건: HTTPS, 고유 콘텐츠 10~15페이지, /privacy 필수, /about 권장
- 승인 기간: 2일4주 (한국 평균 2주)
- 광고 배치: ATF 리더보드, 인콘텐츠, 사이드바. 지도 위 오버레이 금지.
- CLS 방지: 광고 영역 minHeight 지정

11-3. 카카오 애드핏

- 조건: 30일+ 운영, 20+ 게시글, 일 PV 500+
- 승인: 1~7일

11-4. 수익 시뮬레이션
| 시나리오 | 일 PV | 월 합계 |
|---------|-------|--------|
| 보수적 | 300500 | 8,000원 |
| 중간 | 3,0005,000 | 130,000원 |
| 낙관 | 10,00030,000 | 800,000원 |
| 대성공 | 50,000+ | ~1,500,000원+ |

12. 비기술적 체크리스트 (확정)

12-1. 런칭 전 필수

- [ ] 도메인 구매 (butterttok.kr 권장) + DNS A 레코드
- [ ] 카카오 Developers 앱 생성 → REST/JS 키 + localhost & 도메인 등록
- [ ] 네이버 개발자센터 앱 생성 → 검색 API Client ID/Secret
- [ ] 쿠팡 파트너스 가입 → 버터떡 관련 상품 링크 3~5개 생성
- [ ] Google AdSense 신청 (도메인+콘텐츠 준비 후)
- [ ] GA4 속성 생성 → 측정 ID 확보
- [ ] Google Search Console → 도메인 등록 + 사이트맵 제출
- [ ] 네이버 서치어드바이저 등록

12-2. 법적 필수 페이지

- /privacy: 개인정보처리방침 (개보법 제30조)
- /terms: 이용약관
- /about: 서비스 소개

12-3. Exit 전략

- 유행 종료 후 2주 평균 PV 기준:
  - 500+ PV → 디저트 파인더로 확장
  - 100~500 PV → 방치 운영 (서버비 < 수익이면)
  - <100 PV → 종료 (코드는 Git에 보존)

13. 핵심 주의사항 요약 (개발 중 수시 참조)

1. 좌표 순서: ST_MakePoint(longitude, latitude) — 경도가 먼저
1. 카카오 API: x=경도, y=위도 — 직관의 반대
1. 네이버 좌표: KATECH(EPSG:5178) → WGS84(EPSG:4326) 변환 필수
1. 라우터 순서: /stats를 /{store_id} 위에 등록
1. Docker 이미지: postgis/postgis:16-3.4 사용 (일반 postgres 이미지 아님)
1. init.sql: 볼륨 최초 생성 시에만 실행. 변경 시 볼륨 삭제 필요
1. Next.js 환경변수: NEXT*PUBLIC*\*는 빌드 시 주입. 런타임 변경 불가
1. react-kakao-maps-sdk: SSR 불가, dynamic import로 클라이언트만 렌더링
1. 카카오맵 SDK: autoload=false 필수 (래퍼가 내부적으로 load 호출)
1. AdSense 고지: 쿠팡 파트너스 고지 문구 법적 의무
1. 정오표 — 기존 설계 대비 수정사항 (반드시 이 문서를 우선 적용)

14-1. [중요] 네이버 지역 검색 API 좌표계 변경

기존 설계서 내용 (잘못됨):
네이버 API의 mapx/mapy는 KATECH 좌표계이므로 pyproj로 EPSG:5178→EPSG:4326 변환이 필요하다.

정정:
네이버 개발자센터 공지(2023-07-28, 적용일 2023-08-25)에 따라, 네이버 지역 검색 API의 mapx/mapy는 이미 WGS84 좌표계로 변경되었습니다.

- 변경 전: mapx: 309947 (KATECH 정수)
- 변경 후: mapx: 1269873882 (WGS84 × 10^7 정수)
- 출처: https://developers.naver.com/notice/article/12567

실제 변환 로직:python
네이버 mapx/mapy → WGS84 float 변환
mapx = 1269873882 → longitude = 126.9873882
mapy = 375666103 → latitude = 37.5666103

latitude = float(mapy) / 10_000_000
longitude = float(mapx) / 10_000_000
결론: pyproj 라이브러리는 네이버 좌표 변환 용도로는 불필요합니다. crawler/requirements.txt에서 제거해도 됩니다. 단, 다른 용도로 필요할 수 있으므로 선택사항으로 남겨둡니다.

14-2. 카카오 키워드 검색 API size 파라미터

기존 설계서에서 "페이지당 15건"이라고 했으나, 정확한 공식 스펙은:

- size: 1~15 (기본값 15)
- page: 1~45 (기본값 1)
- pageable_count 최대: 45
- 따라서 size=15 × page=3 = 45건이 단일 검색어+좌표 조합의 최대

이 제한을 우회하려면 동일 키워드를 다른 좌표(지역 중심점)로 나눠 검색해야 합니다. 이것이 keywords.yaml에 17개 지역을 정의한 이유입니다.

15. 외부 API 상세 스펙 (개발 중 수시 참조)

15-1. 카카오 로컬 — 키워드 검색

| 항목           | 값                                                                                                                               |
| -------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| URL            | GET https://dapi.kakao.com/v2/local/search/keyword.json                                                                          |
| 인증           | Authorization: KakaoAK {REST_API_KEY}                                                                                            |
| 필수 파라미터  | query (검색어)                                                                                                                   |
| 선택 파라미터  | x(경도), y(위도), radius(미터, 020000), rect(좌표4개), page(145), size(1~15), sort(accuracy/distance), category_group_code       |
| pageable_count | 최대 45                                                                                                                          |
| 일 할당량      | 300,000건 (무료)                                                                                                                 |
| QPS 제한       | 초당 10회                                                                                                                        |
| 응답 핵심 필드 | id(place_id), place_name, address_name, road_address_name, x(경도 string), y(위도 string), phone, category_group_name, place_url |
| 좌표 주의      | x = 경도(longitude), y = 위도(latitude). 필드명과 직관이 반대.                                                                   |
| 응답 타입      | x, y는 문자열(String). float 변환 필요.                                                                                          |

15-2. 카카오 로컬 — 주소 → 좌표 (Geocoding)

| 항목           | 값                                                                |
| -------------- | ----------------------------------------------------------------- |
| URL            | GET https://dapi.kakao.com/v2/local/search/address.json           |
| 인증           | Authorization: KakaoAK {REST_API_KEY}                             |
| 필수 파라미터  | query (주소)                                                      |
| 선택 파라미터  | analyze_type(similar/exact), page(145), size(130)                 |
| 응답 핵심 필드 | address_name, x(경도), y(위도), address(상세), road_address(상세) |
| 용도           | 블로그 크롤링에서 주소만 얻었을 때 좌표 변환                      |

15-3. 네이버 검색 — 지역 검색

| 항목           | 값                                                                                                 |
| -------------- | -------------------------------------------------------------------------------------------------- |
| URL            | GET https://openapi.naver.com/v1/search/local.json                                                 |
| 인증           | X-Naver-Client-Id, X-Naver-Client-Secret 헤더                                                      |
| 필수 파라미터  | query (검색어)                                                                                     |
| 선택 파라미터  | display(15, 기본5), start(11000), sort(random/comment)                                             |
| 일 할당량      | 25,000건 (무료)                                                                                    |
| 응답 핵심 필드 | title(HTML 태그 포함, ` 제거 필요), address, roadAddress, mapx(정수), mapy(정수), link, telephone` |
| 좌표 변환      | latitude = mapy / 10_000_000, longitude = mapx / 10_000_000 (WGS84, 2023-08 변경)                  |
| title 주의     | 버터떡 맛집 형태로 반환. 반드시 HTML 태그 제거 필요                                                |

15-4. 네이버 검색 — 블로그 검색

| 항목           | 값                                                                     |
| -------------- | ---------------------------------------------------------------------- |
| URL            | GET https://openapi.naver.com/v1/search/blog.json                      |
| 인증           | 동일 (Client-Id/Secret)                                                |
| 필수 파라미터  | query                                                                  |
| 선택 파라미터  | display(1100, 기본10), start(11000), sort(sim/date)                    |
| 응답 핵심 필드 | title, link, description, bloggername, postdate                        |
| 용도           | v1.0에서는 보조 소스. link를 Scrapy로 방문하여 본문에서 매장 주소 추출 |

16. 데이터 정제 규칙 상세

16-1. 매장명 정제
입력: "소소떡집 (연남점)"
1단계 — HTML 태그 제거: "소소떡집 (연남점)"
2단계 — HTML 엔티티 디코딩: &amp; → &, &lt; →
3단계 — 연속 공백 → 단일 공백
4단계 — 앞뒤 공백 제거 (strip)
결과: "소소떡집 (연남점)"
16-2. 전화번호 정제
입력: "02) 1234-5678", "+82-2-1234-5678", "010.1234.5678"
1단계 — 숫자와 하이픈만 유지: re.sub(r"", "", phone)
2단계 — 길이 검증: 8자리 미만이면 None (유효하지 않음)
결과: "02-1234-5678" 또는 None
16-3. 주소에서 region 추출python
REGION_LIST = [
"서울특별시", "부산광역시", "대구광역시", "인천광역시",
"광주광역시", "대전광역시", "울산광역시", "세종특별자치시",
"경기도", "강원특별자치도", "충청북도", "충청남도",
"전북특별자치도", "전라남도", "경상북도", "경상남도",
"제주특별자치도",
]
축약형 매핑 (네이버 API 등에서 축약형 사용)
REGION_ALIASES = {
"서울": "서울특별시", "부산": "부산광역시", "대구": "대구광역시",
"인천": "인천광역시", "광주": "광주광역시", "대전": "대전광역시",
"울산": "울산광역시", "세종": "세종특별자치시", "경기": "경기도",
"강원": "강원특별자치도", "충북": "충청북도", "충남": "충청남도",
"전북": "전북특별자치도", "전남": "전라남도", "경북": "경상북도",
"경남": "경상남도", "제주": "제주특별자치도",
}
16-4. 중복 제거 우선순위 (확정)
1순위: kakao_place_id 동일 → 동일 매장 (가장 신뢰)
2순위: naver_place_id 동일 → 동일 매장
3순위: source_url 동일 → 동일 매장
4순위: store_name + road_address 동일 → 동일 매장 (정확 일치만, 퍼지 매칭은 v1.1)
→ DB 레벨: UNIQUE 제약 (kakao_place_id, naver_place_id, source_url)
→ 앱 레벨: 4순위는 INSERT 전에 Python에서 체크 17. Docker Compose 서비스 구성 상세

17-1. 개발 단계별 서비스 기동 전략

| 개발 단계  | docker-compose로 기동하는 서비스                               | 로컬에서 직접 실행하는 것                 |
| ---------- | -------------------------------------------------------------- | ----------------------------------------- |
| A (인프라) | postgres, redis                                                | 없음                                      |
| B (크롤러) | postgres, redis                                                | crawler (python main.py)                  |
| C (백엔드) | postgres, redis                                                | backend (uvicorn --reload)                |
| D (프론트) | postgres, redis                                                | backend (uvicorn), frontend (npm run dev) |
| 배포       | 전체 (postgres, redis, fastapi, next, nginx, crawler, certbot) | 없음                                      |

근거: 개발 중에는 코드를 수정하면서 바로 테스트해야 하므로, DB/Redis만 Docker로 띄우고 앱은 로컬 venv에서 실행하는 것이 효율적입니다. 핫 리로드가 가능합니다.

17-2. 포트 매핑 (개발 환경)

| 서비스              | 컨테이너 포트 | 호스트 매핑 포트 |
| ------------------- | ------------- | ---------------- |
| PostgreSQL          | 5432          | 5432             |
| Redis               | 6379          | 6379             |
| FastAPI (로컬 실행) | —             | 8000             |
| Next.js (로컬 실행) | —             | 3000             |

17-3. 볼륨 전략

| 볼륨명          | 마운트 대상                                                   | 용도               |
| --------------- | ------------------------------------------------------------- | ------------------ |
| postgres_data   | /var/lib/postgresql/data                                      | DB 데이터 영속화   |
| redis_data      | /data                                                         | Redis RDB 스냅샷   |
| (바인드 마운트) | ./infra/db/init.sql → /docker-entrypoint-initdb.d/01-init.sql | DB 초기화 스크립트 |

18. 에러 코드 & 메시지 체계

18-1. API 에러 응답 표준

| HTTP 코드 | 발생 조건                      | message 예시                                               |
| --------- | ------------------------------ | ---------------------------------------------------------- |
| 400       | bbox 좌표 범위 오류 (sw > ne)  | "Invalid bounding box: sw_lat must be less than ne_lat"    |
| 400       | limit 범위 초과 (>500)         | "limit must be between 1 and 500"                          |
| 400       | 좌표 범위 벗어남 (한국 외)     | "Coordinates out of Korea bounds (lat: 3339, lng: 124132)" |
| 404       | 존재하지 않는 store_id         | "Store not found"                                          |
| 500       | DB 연결 실패, 예상치 못한 에러 | "Internal server error. Please try again later."           |

18-2. 크롤러 에러 처리 정책

| 에러 유형                  | 재시도 | 최대 횟수 | 백오프            | 실패 시                       |
| -------------------------- | ------ | --------- | ----------------- | ----------------------------- |
| HTTP 429 (Rate Limit)      | ✅     | 3         | 지수 (1s, 2s, 4s) | 해당 API를 다음 사이클로 미룸 |
| HTTP 5xx (서버 에러)       | ✅     | 3         | 지수              | 로그 기록, 다음 사이클        |
| HTTP 4xx (클라이언트 에러) | ❌     | —         | —                 | 로그 기록, 해당 요청 스킵     |
| ConnectionError            | ✅     | 3         | 지수              | 전체 수집 중단은 하지 않음    |
| Timeout                    | ✅     | 3         | 지수              | 해당 요청 스킵                |
| 지오코딩 실패              | ❌     | —         | —                 | lat/lng=NULL, is_active=false |
| DB 쓰기 실패               | ✅     | 2         | 1s                | 로그 기록, 해당 레코드 스킵   |

19. 성능 목표 & 모니터링 지표

19-1. 백엔드 성능 목표

| 지표                            | 목표                       | 측정 방법 |
| ------------------------------- | -------------------------- | --------- |
| bbox 쿼리 응답 시간 (캐시 히트) | 0, data 배열 비어있지 않음 |

curl -s "http://localhost:8000/api/v1/stores?sw_lat=37.4&sw_lng=126.8&ne_lat=37.7&ne_lng=127.2&limit=10"

3. 통계 → total_stores > 0
   curl -s http://localhost:8000/api/v1/stores/stats

4. 단일 매장 → store_name 존재
   curl -s http://localhost:8000/api/v1/stores/1

5. 잘못된 bbox → 400 에러
   curl -s "http://localhost:8000/api/v1/stores?sw_lat=38&sw_lng=126&ne_lat=37&ne_lng=127"

6. 없는 매장 → 404 에러
   curl -s http://localhost:8000/api/v1/stores/99999

7. Swagger UI → 브라우저에서 http://localhost:8000/docs 접속
8. 향후 확장 고려 (v1.0에서 구현하지 않지만 설계에 반영된 것들)

22-1. stores 테이블의 확장 여지

- is_verified: v2.0에서 점주 인증 시 true로 전환
- description: v2.0에서 점주가 직접 작성
- category: 현재 '디저트' 기본값이지만, 디저트 파인더 확장 시 다양화
- region: 시/도 단위이지만, 시/군/구 단위 세분화 가능 (별도 테이블 또는 컬럼 추가)

22-2. API 확장 여지

- POST /api/v1/stores: 점주 매장 등록 (v2.0)
- PUT /api/v1/stores/{id}: 매장 정보 수정 (v2.0)
- GET /api/v1/stores/search?q=: 전문 검색 (trigram 인덱스 활용)
- WebSocket: 실시간 매장 업데이트 알림 (v3.0)

22-3. 인프라 확장 여지

- Redis Cluster: 트래픽 증가 시
- Read Replica: DB 읽기 부하 분산
- CDN: 정적 자산 캐시
- Kubernetes: 멀티 서버 확장 시 (v1.0에서는 과도)
