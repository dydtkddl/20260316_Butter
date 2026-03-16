# checkpoint-v2-0

## 완료 범위

- v1 실제 코드와 DB를 다시 스캔했다.
- v2 문서 초안과 실제 구현 계약의 차이를 정리했다.
- v2 착수 전 반드시 지켜야 할 구현 제약을 문서화했다.

## 수정 파일

- [사전검토.md](/mnt/d/20260314_버터떡맵/docs/v2/사전검토.md)
- [CLAUDE.md](/mnt/d/20260314_버터떡맵/docs/v2/CLAUDE.md)
- [상세계획.md](/mnt/d/20260314_버터떡맵/docs/v2/상세계획.md)
- [README.md](/mnt/d/20260314_버터떡맵/docs/v2/README.md)

## 검증

- `backend/app/database.py` 확인: ORM metadata 없음
- `crawler/collectors/base.py` 확인: `AsyncGenerator[StoreItem, None]` 계약
- `crawler/pipeline/db_writer.py` 확인: `DBWriter.write(item) -> bool`
- `crawler/pipeline/geocoder.py` 확인: `Geocoder` 인스턴스 패턴
- DB 확인: `stores=79`, `active=79`, `regions=14`

## 미해결

- `v2/` 워크스페이스에는 초안 코드가 일부 섞여 있음
- Alembic baseline은 아직 없음
- `keywords.yaml` 새 포맷은 기존 collector와 직접 호환되지 않음

## 다음 단계

- `v2-1`을 기존 크롤러 계약을 유지하는 범위에서 먼저 구현한다.
