# v2 crawler

This workspace now contains the first runnable v2 crawler slice.

Implemented:
- expanded keyword and region config
- `KakaoCollector`
- `NaverCollector`
- `BlogCollector`
- cleaner / geocoder / db writer
- JSON crawl log output
- Discord webhook notifier

Current constraint:
- runtime contract is intentionally aligned with v1
- entity resolution and schema changes are not in this slice yet

Local smoke:

```bash
cd v2/crawler
python -m compileall .
python -c "from main import run_collection; print('import ok')"
```
