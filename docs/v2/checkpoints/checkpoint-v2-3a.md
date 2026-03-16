# checkpoint-v2-3a

## 완료 범위

- `v2/backend`에 v1 스타일 raw SQL API 구조를 추가했다.
- bbox/stats/detail API를 v2 스키마 기준으로 확장했다.
- `search`, `region`, `detail v2`, `stats 확장(avg_confidence/stale_count)` 엔드포인트를 추가했다.
- `store_sources`와 `nearby_count`를 포함하는 상세 응답 모델을 추가했다.
- pytest 기반 API 스모크 테스트를 구축했다.

## 수정 파일

- [main.py](/mnt/d/20260314_버터떡맵/v2/backend/app/main.py)
- [store.py](/mnt/d/20260314_버터떡맵/v2/backend/app/crud/store.py)
- [stores.py](/mnt/d/20260314_버터떡맵/v2/backend/app/routers/stores.py)
- [store.py](/mnt/d/20260314_버터떡맵/v2/backend/app/schemas/store.py)
- [cache.py](/mnt/d/20260314_버터떡맵/v2/backend/app/utils/cache.py)
- [requirements.txt](/mnt/d/20260314_버터떡맵/v2/backend/requirements.txt)
- [pytest.ini](/mnt/d/20260314_버터떡맵/v2/backend/pytest.ini)
- [conftest.py](/mnt/d/20260314_버터떡맵/v2/backend/tests/conftest.py)
- [test_stores_api.py](/mnt/d/20260314_버터떡맵/v2/backend/tests/test_stores_api.py)

## 검증

- `python -m compileall v2/backend` 통과
- `uvicorn app.main:app --port 8101` 스모크 성공:
  - `/health`
  - `/api/v1/stores/stats`
  - `/api/v1/stores/search`
  - `/api/v1/stores/region/서울특별시`
  - `/api/v1/stores/1`
  - `/api/v1/stores?bbox...`
- `cd v2/backend && pytest -q` 통과
  - `8 passed`

## 현재 한계

- `search?q=버터떡`는 v1 원본 데이터에 alias/menu keyword가 아직 없어서 빈 결과일 수 있다.
- entity resolution과 confidence 재계산은 아직 미구현이다.
- frontend v2는 아직 이 API를 소비하지 않는다.

## 다음 단계

- `v2-2b`: entity resolution 및 `store_sources` write path 연결
- `v2-4a`: v2 frontend에서 search/detail/region API 소비 시작
