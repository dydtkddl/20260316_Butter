# 버터떡 파인더 v1.0

전국 버터떡 판매점을 카카오맵과 지역별 SEO 페이지로 제공하는 서비스입니다. 현재 14개 지역, 79개 매장 데이터를 기준으로 운영되며 FastAPI API, Next.js App Router 프론트엔드, PostgreSQL/PostGIS, Redis, Docker Compose 배포 구성을 포함합니다.

![스크린샷 플레이스홀더](./frontend/public/butterttok-card.png)

## 기술 스택

- Frontend: Next.js 15, React 19, TypeScript, Tailwind CSS 4, react-kakao-maps-sdk
- Backend: FastAPI, SQLAlchemy Async, Pydantic Settings, Redis
- Data: PostgreSQL 16 + PostGIS 3.4, Redis 7
- Crawler: Python 3.12, httpx, APScheduler
- Infra: Docker Compose, Nginx, GitHub Actions

## 로컬 개발 환경

1. `.env.example`를 `.env`로 복사하고 실제 값으로 채웁니다.
2. 인프라를 올립니다.

```bash
docker compose up -d
```

3. 백엔드를 실행합니다.

```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8001
```

4. 프론트엔드를 실행합니다.

```bash
cd frontend
corepack enable
pnpm install
pnpm dev
```

5. 브라우저에서 `http://localhost:3000`을 엽니다.

## 프로덕션 배포

전체 6서비스는 [`docker-compose.prod.yml`](/mnt/d/20260314_버터떡맵/docker-compose.prod.yml) 기준으로 기동합니다.

```bash
cp .env.example .env
docker compose -f docker-compose.prod.yml build
docker compose -f docker-compose.prod.yml up -d
```

기본 라우팅은 Nginx가 담당합니다.

- `/` → Next.js 15
- `/api/*` → FastAPI
- `/robots.txt`, `/llms.txt` → Next.js 정적/동적 파일
- `/ads.txt` → Nginx 정적 파일

## API 엔드포인트

- `GET /health` : FastAPI 헬스체크
- `GET /api/v1/stores` : bbox 기준 매장 목록 조회
- `GET /api/v1/stores/stats` : 전체/활성 매장 통계
- `GET /api/v1/stores/{store_id}` : 단일 매장 상세 조회

## 프로젝트 구조

- [`backend`](/mnt/d/20260314_버터떡맵/backend) : FastAPI API
- [`crawler`](/mnt/d/20260314_버터떡맵/crawler) : 수집기 및 스케줄러
- [`frontend`](/mnt/d/20260314_버터떡맵/frontend) : Next.js 프론트엔드
- [`infra`](/mnt/d/20260314_버터떡맵/infra) : DB 초기화, Nginx 설정, 정적 배포 파일

## 운영 메모

- 지역 페이지는 ISR 24시간 주기로 재생성됩니다.
- Docker 빌드 시 프론트는 snapshot 데이터를 사용해 SEO 페이지를 정적으로 생성하고, 런타임에서는 실제 API를 우선 조회합니다.
- SSL과 certbot은 도메인 구매 후 `infra/nginx/ssl`과 별도 인증서 자동화로 확장 가능합니다.

## 라이선스

내부 프로젝트 기준. 공개 배포 전 라이선스 정책을 별도로 확정하세요.
