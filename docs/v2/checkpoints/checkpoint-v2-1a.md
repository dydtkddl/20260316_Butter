# checkpoint-v2-1a

## 완료 범위

- `v2/crawler`의 기본 계약을 v1과 같은 형태로 정렬했다.
- expanded config를 읽되, collector 런타임 계약은 유지하도록 구현했다.
- `KakaoCollector`, `NaverCollector`, `BlogCollector`를 v2 워크스페이스에 배치했다.
- `cleaner`, `geocoder`, `db_writer`, `notifier`, `main`을 연결했다.
- JSON crawl log 출력과 Discord webhook notifier 경로를 추가했다.

## 수정 파일

- [base.py](/mnt/d/20260314_버터떡맵/v2/crawler/collectors/base.py)
- [kakao_collector.py](/mnt/d/20260314_버터떡맵/v2/crawler/collectors/kakao_collector.py)
- [naver_collector.py](/mnt/d/20260314_버터떡맵/v2/crawler/collectors/naver_collector.py)
- [blog_collector.py](/mnt/d/20260314_버터떡맵/v2/crawler/collectors/blog_collector.py)
- [keywords.yaml](/mnt/d/20260314_버터떡맵/v2/crawler/config/keywords.yaml)
- [cleaner.py](/mnt/d/20260314_버터떡맵/v2/crawler/pipeline/cleaner.py)
- [geocoder.py](/mnt/d/20260314_버터떡맵/v2/crawler/pipeline/geocoder.py)
- [db_writer.py](/mnt/d/20260314_버터떡맵/v2/crawler/pipeline/db_writer.py)
- [notifier.py](/mnt/d/20260314_버터떡맵/v2/crawler/utils/notifier.py)
- [main.py](/mnt/d/20260314_버터떡맵/v2/crawler/main.py)
- [requirements.txt](/mnt/d/20260314_버터떡맵/v2/crawler/requirements.txt)

## 검증

- `python -m compileall v2/crawler` 통과
- import smoke 통과:
  - collector / pipeline / notifier / main import 성공
- config smoke 통과:
  - `version=2.0`
  - keyword count `18`
  - blog query count `10`
  - flattened region count `43`
- cleaner smoke 통과:
  - 공백 정리
  - region 추출
  - relevance 판정

## 미해결

- 실제 crawl run은 아직 안 돌렸다.
- v2 전용 `.env`와 포트/DB 분리는 아직 crawler 런타임에 완전 연결하지 않았다.
- entity resolution, Alembic, backend API 확장은 아직 시작 전이다.
- blog HTML 추출 정규식은 실전 데이터 기준으로 추가 튜닝이 필요하다.

## 다음 단계

- v2-1b: 실제 crawl dry-run과 로그 검증
- v2-2a: Alembic baseline 설계
- v2-3: backend additive API 확장 준비
