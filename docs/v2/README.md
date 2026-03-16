# 버터떡 파인더 v2 문서 인덱스

v2 설계와 실행을 위한 문서 세트다.  
v1 구현은 그대로 보존하고, 이 디렉토리의 문서를 기준으로 v2를 설계·구현한다.

## 문서 구성

- [CLAUDE.md](/mnt/d/20260314_버터떡맵/docs/v2/CLAUDE.md)
  - v2 기간 동안 LLM 에이전트가 따라야 할 SSOT
- [상세계획.md](/mnt/d/20260314_버터떡맵/docs/v2/상세계획.md)
  - 단계별 실행계획
- [사전검토.md](/mnt/d/20260314_버터떡맵/docs/v2/사전검토.md)
  - 실제 v1 스캔 후 정리한 구현 제약과 보정사항
- [v1-진단-리포트.md](/mnt/d/20260314_버터떡맵/docs/v2/v1-진단-리포트.md)
  - 현재 v1 상태, 약점, 위험, 기술부채
- [리서치-가드레일.md](/mnt/d/20260314_버터떡맵/docs/v2/리서치-가드레일.md)
  - 2026 기준 조사 포인트, 법적/정책 가드레일
- [우선순위-로드맵.md](/mnt/d/20260314_버터떡맵/docs/v2/우선순위-로드맵.md)
  - 4주 실행 우선순위와 병렬 전략
- [checkpoints/README.md](/mnt/d/20260314_버터떡맵/docs/v2/checkpoints/README.md)
  - 단계별 진행 기록 규칙
- [checkpoints/checkpoint-v2-1b.md](/mnt/d/20260314_버터떡맵/docs/v2/checkpoints/checkpoint-v2-1b.md)
  - v2 crawler dry-run + v2 DB 부트스트랩 결과
- [checkpoints/checkpoint-v2-3a.md](/mnt/d/20260314_버터떡맵/docs/v2/checkpoints/checkpoint-v2-3a.md)
  - v2 backend API 확장 및 테스트 결과

## 권장 읽기 순서

1. `v1-진단-리포트.md`
2. `사전검토.md`
3. `리서치-가드레일.md`
4. `우선순위-로드맵.md`
5. `CLAUDE.md`
6. `상세계획.md`

## 운영 원칙

- v1 코드는 삭제하지 않는다.
- v2는 문서 먼저, 구현은 단계별로 진행한다.
- 각 단계 완료 후 `docs/v2/checkpoints/`에 결과를 남긴다.
