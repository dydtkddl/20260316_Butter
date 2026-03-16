# ButterTtok Finder v2 Workspace

This directory is an isolated workspace for v2 implementation.
v1 code under repository root (`backend/`, `crawler/`, `frontend/`, `infra/`) stays untouched.

## Current status

`v2/crawler`는 dry-run 검증을 마쳤고, `v2/backend`는 v2 DB 기준 API 스모크와 pytest를 통과했다.
아직 `v2/frontend`와 `v2/infra`는 본격 구현 전 단계이며, 전체 스택 runnable 상태는 아니다.

## Structure

- `backend/`: v2 API and migrations
- `crawler/`: v2 collectors and pipelines
- `frontend/`: v2 web app
- `infra/`: v2 deployment assets
- `scripts/`: v2 utility scripts
- `tests/`: integration/e2e test entrypoint
- `docs/`: v2 local implementation notes

## Bootstrapping policy

1. Start from docs in `/docs/v2`.
2. Implement in this `v2/` workspace first.
3. Keep ports isolated from v1 to avoid collisions.
4. Use `butterttok_v2` and `redis://.../1` for v2 validation.
