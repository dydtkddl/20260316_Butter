# CLAUDE.md — 버터떡 파인더 v2

> 이 문서는 v2 개발 기간 동안 LLM 에이전트가 참조하는 SSOT다.
> 최종 갱신: 2026-03-16

## 1. 프로젝트 정체성

전국 버터떡(황유녠가오/黄油年糕) 판매점을 자동 수집·검증하여 지도 탐색과 지역 SEO 페이지로 제공하는 1인 운영 서비스다. 트렌드 디저트 특성상 출시 속도가 중요하다.

### 1.1 v1 현황

| 항목 | 값 |
|---|---|
| 매장 수 | 79 |
| 커버 지역 | 14/17 시도 |
| 수집 소스 | kakao_local 70, naver_local 9 |
| 백엔드 | FastAPI + PostGIS, port 8001 |
| 프론트 | Next.js 15 + Kakao Maps |
| 배포 | docker-compose.prod.yml, 6서비스 |
| 상태 | Phase A-D 완료, 동작하지만 데이터 얕음 |

### 1.2 v2 목표

1. 매장 수 79 → 300+까지 현실적으로 확대
2. 수집 소스 2종 → 4종 수준으로 확장
3. entity resolution과 confidence score 도입
4. 개별 매장 상세 페이지와 검색 UI 추가
5. AI 검색 친화 구조 강화
6. 테스트, 품질 로그, 운영 알림 체계 추가
7. 광고 실제 연동과 CLS 관리

## 2. 아키텍처 원칙

1. v1은 보존하고 확장만 한다.
2. `docs/v2/` 문서를 먼저 갱신한 뒤 구현한다.
3. 공식 API 우선, 비공식 API는 문서화된 판단 없이는 도입하지 않는다.
4. 각 단계는 독립적으로 배포 가능해야 한다.
5. Python은 타입 힌트와 에러 처리, TypeScript는 strict를 유지한다.
6. 구현 전 [사전검토.md](/mnt/d/20260314_버터떡맵/docs/v2/사전검토.md)의 실제 계약 제약을 먼저 확인한다.

## 3. v2 확정 스택

| 레이어 | 기술 |
|---|---|
| DB | PostgreSQL 16 + PostGIS 3.4 |
| Cache | Redis 7 |
| Backend | FastAPI + SQLAlchemy 2 async |
| Crawler | Python 3.12 + httpx + Playwright |
| Frontend | Next.js 15 + React 19 + TypeScript |
| CI/CD | GitHub Actions |
| 배포 | Docker Compose |

## 4. 데이터 품질 원칙

### 수집

- 공식 API 수집은 유지한다.
- 지역 그리드를 세분화해 coverage를 넓힌다.
- 네이버 블로그 검색 API를 신규 수집원으로 도입한다.
- Playwright는 블로그 본문 등 공개 HTML 파싱 보조에 한정한다.

### entity resolution

- 동일 매장 판단은 좌표 근접, 이름 유사도, 전화번호, place id를 함께 본다.
- `store_sources`를 도입해 출처를 다중 기록한다.
- `confidence_score`를 도입한다.

### freshness

- 장기간 미검증 매장은 `is_stale`로 표기한다.
- recrawl 루프를 둔다.
- 장기간 사라진 매장은 비활성화 후보로 관리한다.

## 5. 크롤링 법적/정책 가드레일

허용:

- 카카오 로컬 API
- 카카오 지오코딩 API
- 네이버 검색 API
- 네이버 블로그 검색 API
- 공개 블로그 HTML 접근

조건부:

- 비공식 엔드포인트는 `ADR` 문서화 후 판단

금지:

- 로그인 필요 데이터
- CAPTCHA 우회
- 개인정보 수집
- 장기 우회형 anti-bot 전략

## 6. 프론트 / SEO / 수익화 기준

### SEO

- 지역 페이지 17개 확대
- 개별 매장 상세 페이지 신설
- FAQ 페이지 추가
- `llms.txt` 고도화

### UI/UX

- 모바일 리스트/지도 토글
- 검색창과 결과 탐색 강화
- 빈 상태 + 매장 제보 CTA

### 수익화

- AdSense, AdFit, Coupang을 실제 슬롯으로 연동
- CLS 방지용 광고 placeholder 규칙 유지

## 7. 운영 / 테스트 기준

- backend: pytest
- frontend: Vitest
- e2e: Playwright
- 크롤러 실행 결과를 JSON lines로 남긴다.
- 수집량이 20% 이상 급감하면 경고한다.
- 실패 시 Discord 또는 Slack 알림을 보낸다.

## 8. 환경 변수 추가분

```env
NAVER_BLOG_CLIENT_ID=
NAVER_BLOG_CLIENT_SECRET=
BLOG_CRAWL_RATE_LIMIT=1.0
CONFIDENCE_THRESHOLD=0.3
DISCORD_WEBHOOK_URL=
```

## 9. 절대 규칙

1. v1 코드를 삭제하지 마라.
2. 하드코딩 금지.
3. 비공식 API는 `ADR` 없이 커밋하지 마라.
4. DB 마이그레이션은 Alembic으로 관리하되, 시작은 ORM autogenerate가 아니라 수동 baseline migration 전제로 한다.
5. client component는 최소화한다.
6. 단계 완료 후 `docs/v2/checkpoints/`에 결과를 남긴다.
7. bbox 좌표 순서는 기존 규칙을 유지한다.
8. 기존 collector / DBWriter / Geocoder 계약을 먼저 읽고, 그 계약을 깨는 변경은 별도 단계로 분리한다.

## 10. 단계 요약

| 단계 | 핵심 |
|---|---|
| v2-1 | 데이터 파이프라인 강화 |
| v2-2 | 스키마 확장 + entity resolution |
| v2-3 | API 확장 |
| v2-4 | 프론트 확장 |
| v2-5 | SEO 강화 |
| v2-6 | 수익화 실제 연동 |
| v2-7 | 테스트 + 운영 안정화 |
| v2-8 | 프로덕션 배포 + 모니터링 |

## 11. 우선 참고 문서

1. [v1-진단-리포트.md](/mnt/d/20260314_버터떡맵/docs/v2/v1-진단-리포트.md)
2. [사전검토.md](/mnt/d/20260314_버터떡맵/docs/v2/사전검토.md)
3. [리서치-가드레일.md](/mnt/d/20260314_버터떡맵/docs/v2/리서치-가드레일.md)
4. [우선순위-로드맵.md](/mnt/d/20260314_버터떡맵/docs/v2/우선순위-로드맵.md)
5. [상세계획.md](/mnt/d/20260314_버터떡맵/docs/v2/상세계획.md)
