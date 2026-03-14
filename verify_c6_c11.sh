#!/usr/bin/env bash
# verify_c6_c11.sh — C-6 ~ C-11 원터치 검증 스크립트
# uvicorn을 백그라운드로 기동 → 7종 API 테스트 → 종료
set -euo pipefail

PASS=0
FAIL=0
TOTAL=0
SERVER_PID=""
BASE="http://localhost:8000"

cleanup() {
    if [ -n "$SERVER_PID" ] && kill -0 "$SERVER_PID" 2>/dev/null; then
        kill "$SERVER_PID" 2>/dev/null || true
        wait "$SERVER_PID" 2>/dev/null || true
    fi
}
trap cleanup EXIT

check() {
    TOTAL=$((TOTAL + 1))
    local label="$1"
    shift
    if "$@" > /dev/null 2>&1; then
        echo "  ✅ $label"
        PASS=$((PASS + 1))
    else
        echo "  ❌ $label"
        FAIL=$((FAIL + 1))
    fi
}

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  C-6 ~ C-11 원터치 검증"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# ── C-6: cache.py import 검증 ──
echo "[C-6] cache.py"
check "cache 모듈 import" python -c "
import sys; sys.path.insert(0, 'backend')
from app.utils.cache import (
    get_redis, close_redis, make_bbox_key,
    cache_get, cache_set, cache_invalidate_stores,
    STATS_KEY, BBOX_TTL, STATS_TTL, now_iso,
)
key = make_bbox_key(37.4, 126.8, 37.7, 127.2, 200)
assert key == 'stores:bbox:37.400:126.800:37.700:127.200:200', f'bad key: {key}'
assert BBOX_TTL == 300
assert STATS_TTL == 600
print(f'  key={key}')
"
echo ""

# ── C-7: errors.py import 검증 ──
echo "[C-7] errors.py"
check "errors 모듈 import" python -c "
import sys; sys.path.insert(0, 'backend')
from app.utils.errors import register_error_handlers
from fastapi import FastAPI
app = FastAPI()
register_error_handlers(app)
print('  error handlers registered')
"
echo ""

# ── C-8: crud/store.py import + 쿼리 검증 ──
echo "[C-8] crud/store.py"
check "bbox 유효성 검증" python -c "
import sys; sys.path.insert(0, 'backend')
from app.crud.store import validate_bbox, BboxValidationError

# 정상 케이스
validate_bbox(37.4, 126.8, 37.7, 127.2)

# sw > ne 실패 케이스
try:
    validate_bbox(38.0, 126.0, 37.0, 127.0)
    assert False, 'should have raised'
except BboxValidationError as e:
    assert 'sw_lat' in e.message
    print(f'  validation error caught: {e.message}')

# 범위 외 실패 케이스
try:
    validate_bbox(20.0, 126.0, 37.0, 127.0)
    assert False, 'should have raised'
except BboxValidationError as e:
    assert 'Korea bounds' in e.message
    print(f'  bounds error caught: {e.message}')
"

check "DB bbox 쿼리 실행" python -c "
import asyncio, sys
sys.path.insert(0, 'backend')
async def test():
    from app.database import async_session_factory, dispose_engine
    from app.crud.store import get_stores_by_bbox, get_store_stats, get_store_by_id
    async with async_session_factory() as db:
        # bbox 전체 한국
        result = await get_stores_by_bbox(db, sw_lat=33.0, sw_lng=124.0, ne_lat=39.0, ne_lng=132.0, limit=200)
        print(f'  bbox total={result[\"total\"]}')
        assert result['total'] == 79, f'expected 79, got {result[\"total\"]}'

        # stats
        stats = await get_store_stats(db)
        print(f'  stats total={stats[\"total_stores\"]}, active={stats[\"active_stores\"]}')
        assert stats['total_stores'] == 79

        # 단일 조회
        store = await get_store_by_id(db, store_id=1)
        assert store is not None
        print(f'  store #1 = {store[\"store_name\"]}')

        # 없는 매장
        none_store = await get_store_by_id(db, store_id=99999)
        assert none_store is None
        print('  store #99999 = None (correct)')
    await dispose_engine()
asyncio.run(test())
"
echo ""

# ── C-9 + C-10: 서버 기동 → API 테스트 ──
echo "[C-9/C-10/C-11] FastAPI 서버 기동 + API 7종 테스트"

cd backend
uvicorn app.main:app --host 127.0.0.1 --port 8000 --log-level warning &
SERVER_PID=$!
cd ..

# 서버 준비 대기 (최대 10초)
echo "  서버 기동 대기중..."
for i in $(seq 1 20); do
    if curl -s "$BASE/health" > /dev/null 2>&1; then
        echo "  서버 준비 완료 (${i}00ms)"
        break
    fi
    sleep 0.5
done

# 테스트 1: 헬스체크
check "GET /health → status=ok" bash -c "
curl -sf '$BASE/health' | python -c \"
import sys, json
d = json.load(sys.stdin)
assert d['status'] == 'ok', f'health: {d}'
\"
"

# 테스트 2: bbox 쿼리 (서울)
check "GET /api/v1/stores?bbox(서울) → count>0, data 비어있지 않음" bash -c "
curl -sf '$BASE/api/v1/stores?sw_lat=37.4&sw_lng=126.8&ne_lat=37.7&ne_lng=127.2&limit=10' | python -c \"
import sys, json
d = json.load(sys.stdin)
assert d['status'] == 'success', f'status: {d[\"status\"]}'
assert d['count'] > 0, f'count: {d[\"count\"]}'
assert len(d['data']) > 0, 'data empty'
print(f'  count={d[\"count\"]}, total={d[\"total\"]}')
\"
"

# 테스트 3: stats
check "GET /api/v1/stores/stats → total_stores=79" bash -c "
curl -sf '$BASE/api/v1/stores/stats' | python -c \"
import sys, json
d = json.load(sys.stdin)
assert d['total_stores'] == 79, f'total: {d[\"total_stores\"]}'
assert d['active_stores'] == 79
assert len(d['by_region']) > 0
assert len(d['by_source']) > 0
print(f'  total={d[\"total_stores\"]}, regions={len(d[\"by_region\"])}, sources={len(d[\"by_source\"])}')
\"
"

# 테스트 4: 단일 매장
check "GET /api/v1/stores/1 → store_name 존재" bash -c "
curl -sf '$BASE/api/v1/stores/1' | python -c \"
import sys, json
d = json.load(sys.stdin)
assert 'store_name' in d, 'no store_name'
assert 'is_active' in d, 'no is_active'
assert 'created_at' in d, 'no created_at'
print(f'  store_name={d[\"store_name\"]}')
\"
"

# 테스트 5: 잘못된 bbox (sw > ne)
check "GET /api/v1/stores?sw_lat=38&ne_lat=37 → 400 에러" bash -c "
HTTP_CODE=\$(curl -s -o /dev/null -w '%{http_code}' '$BASE/api/v1/stores?sw_lat=38&sw_lng=126&ne_lat=37&ne_lng=127')
[ \"\$HTTP_CODE\" = '400' ] || [ \"\$HTTP_CODE\" = '422' ]
"

# 테스트 6: 없는 매장
check "GET /api/v1/stores/99999 → 404 에러" bash -c "
HTTP_CODE=\$(curl -s -o /dev/null -w '%{http_code}' '$BASE/api/v1/stores/99999')
[ \"\$HTTP_CODE\" = '404' ]
"

# 테스트 7: Swagger UI
check "GET /docs → 200 HTML" bash -c "
HTTP_CODE=\$(curl -s -o /dev/null -w '%{http_code}' '$BASE/docs')
[ \"\$HTTP_CODE\" = '200' ]
"

echo ""

# ── 최종 결과 ──
GRAND_TOTAL=$((TOTAL))
GRAND_PASS=$((PASS))
GRAND_FAIL=$((FAIL))

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  C-6~C-11 결과: ${GRAND_PASS}/${GRAND_TOTAL} 통과, ${GRAND_FAIL} 실패"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

if [ "$GRAND_FAIL" -gt 0 ]; then
    echo "⚠️  실패한 항목을 수정 후 다시 실행하세요."
    exit 1
else
    echo "🎉 C-6 ~ C-11 전체 검증 통과! Phase C 완료!"
    echo "   다음: CLAUDE.md 업데이트 → Phase D(프론트엔드) 진입"
    exit 0
fi

