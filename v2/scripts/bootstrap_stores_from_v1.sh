#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
V2_ENV="${ROOT_DIR}/v2/.env"

if [[ ! -f "${V2_ENV}" ]]; then
  echo "v2/.env not found" >&2
  exit 1
fi

set -a
source "${V2_ENV}"
set +a

SRC_DB_URL="postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@${POSTGRES_HOST}:${POSTGRES_PORT}/butterttok"
DST_DB_URL="postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@${POSTGRES_HOST}:${POSTGRES_PORT}/${POSTGRES_DB}"

echo "Bootstrapping stores from v1 -> v2"

psql "${DST_DB_URL}" -c "TRUNCATE TABLE store_sources RESTART IDENTITY CASCADE;" >/dev/null 2>&1 || true
psql "${DST_DB_URL}" -c "TRUNCATE TABLE stores RESTART IDENTITY CASCADE;"

psql "${DST_DB_URL}" <<'SQL'
CREATE OR REPLACE FUNCTION public.fn_update_location_from_coords()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.latitude IS NOT NULL AND NEW.longitude IS NOT NULL THEN
        NEW.location := public.ST_SetSRID(
            public.ST_MakePoint(
                NEW.longitude::double precision,
                NEW.latitude::double precision
            ),
            4326
        );
    ELSE
        NEW.location := NULL;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
SQL

psql "${DST_DB_URL}" -c "ALTER TABLE stores DISABLE TRIGGER trg_stores_location_insert;"
psql "${DST_DB_URL}" -c "ALTER TABLE stores DISABLE TRIGGER trg_stores_location_update;"

pg_dump \
  --data-only \
  --column-inserts \
  --table=stores \
  "${SRC_DB_URL}" | psql "${DST_DB_URL}"

psql "${DST_DB_URL}" <<'SQL'
UPDATE stores
SET location = CASE
    WHEN latitude IS NOT NULL AND longitude IS NOT NULL THEN
        public.ST_SetSRID(
            public.ST_MakePoint(
                longitude::double precision,
                latitude::double precision
            ),
            4326
        )
    ELSE NULL
END;

ALTER TABLE stores ENABLE TRIGGER trg_stores_location_insert;
ALTER TABLE stores ENABLE TRIGGER trg_stores_location_update;

INSERT INTO store_sources (
    store_id,
    source_platform,
    source_url,
    source_place_id,
    raw_name,
    raw_address,
    is_primary
)
SELECT
    id,
    source_platform::text,
    source_url,
    COALESCE(kakao_place_id, naver_place_id),
    store_name,
    COALESCE(road_address, address),
    true
FROM stores;
SQL

psql "${DST_DB_URL}" -c "SELECT setval('stores_id_seq', COALESCE((SELECT MAX(id) FROM stores), 1), true);"
psql "${DST_DB_URL}" -c "SELECT setval('store_sources_id_seq', COALESCE((SELECT MAX(id) FROM store_sources), 1), true);"
psql "${DST_DB_URL}" -c "SELECT count(*) AS v2_store_count FROM stores;"
psql "${DST_DB_URL}" -c "SELECT count(*) AS v2_store_source_count FROM store_sources;"
