# CLAUDE.md — 버터떡 파인더 v1.4

## 현재 상태

- 마지막 완료 단계: `INFRA-3` ✅
- Phase A: ✅ 완료
- Phase B: ✅ 완료
- Phase C: ✅ 완료
- Phase D: ✅ 완료
- 전체 진행률: `100%`

## 현재 아키텍처

- Frontend: Next.js 15 App Router, TypeScript, Tailwind CSS 4, Kakao Maps
- Backend: FastAPI, SQLAlchemy Async, Redis 캐시
- Data: PostgreSQL 16 + PostGIS 3.4
- Crawler: httpx 기반 수집기 + APScheduler
- Infra: Docker Compose, Nginx reverse proxy, GitHub Actions CI

## 배포 기준

- 개발: `docker compose up -d`로 PostgreSQL/Redis만 실행
- 앱 실행:
  - backend: `uvicorn app.main:app --port 8001`
  - frontend: `cd frontend && pnpm dev`
- 프로덕션: `docker compose -f docker-compose.prod.yml up -d --build`
- Nginx 라우팅:
  - `/` → Next.js
  - `/api/*` → FastAPI
  - `/ads.txt` → Nginx static
  - `/robots.txt`, `/llms.txt` → Next.js

## 최종 검증 상태

- `frontend`: `pnpm build` 성공
- Docker 이미지: backend / frontend / crawler 개별 `docker build` 성공
- Compose: `docker compose -f docker-compose.prod.yml build` 성공
- Compose runtime: `http://localhost` 200, `/api/v1/stores/stats` = `79`, `/stores/서울특별시` 200, `/robots.txt`, `/llms.txt`, `/ads.txt`, `/privacy`, `/terms`, `/about` 200

## 참고 파일

- 루트 배포 문서: [`README.md`](/mnt/d/20260314_버터떡맵/README.md)
- 프로덕션 Compose: [`docker-compose.prod.yml`](/mnt/d/20260314_버터떡맵/docker-compose.prod.yml)
- Nginx 설정: [`infra/nginx/conf.d/default.conf`](/mnt/d/20260314_버터떡맵/infra/nginx/conf.d/default.conf)
- 환경변수 템플릿: [`.env.example`](/mnt/d/20260314_버터떡맵/.env.example)
