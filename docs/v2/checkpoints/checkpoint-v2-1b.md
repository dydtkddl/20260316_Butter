# checkpoint-v2-1b

## 완료 범위

- `v2/.env`를 v2 전용 DB/Redis 기준으로 분리했다.
- `v2/crawler` dry-run을 실제 외부 API 호출 기준으로 1회 실행했다.
- collector별 상한 옵션을 추가해 blog 수집 과다 호출을 막았다.
- v2 DB 부트스트랩 스크립트를 만들고, v1 `stores` 79건을 v2 DB로 이관했다.
- `store_sources` 초기 시드를 생성해 v1 데이터를 v2 상세 API에서 바로 참조할 수 있게 했다.

## 수정 파일

- [main.py](/mnt/d/20260314_버터떡맵/v2/crawler/main.py)
- [bootstrap_stores_from_v1.sh](/mnt/d/20260314_버터떡맵/v2/scripts/bootstrap_stores_from_v1.sh)
- [crawl_20260316T022150Z.json](/mnt/d/20260314_버터떡맵/v2/crawler/logs/crawl_20260316T022150Z.json)

## 검증

- `python main.py` dry-run 성공
- dry-run 로그:
  - `total_collected=17`
  - `total_written=17`
  - `by_collector={Kakao:8, Naver:8, Blog:1}`
- `bash v2/scripts/bootstrap_stores_from_v1.sh` 성공
- v2 DB 확인:
  - `stores=79`
  - `store_sources=79`
  - `regions=14`

## 주요 이슈와 해결

- `pg_dump` restore 시 `search_path=''` 때문에 PostGIS 함수가 트리거 내부에서 해석되지 않았다.
- 부트스트랩 스크립트에서 PostGIS 함수를 `public.`으로 한정하고, 대량 적재 중 location 트리거를 비활성화한 뒤 backfill하는 방식으로 해결했다.

## 다음 단계

- `v2-2a`: Alembic baseline과 v2 컬럼 확장 유지 확인
- `v2-3a`: backend additive API 확장
