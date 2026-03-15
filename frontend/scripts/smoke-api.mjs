const API_BASE = process.env.API_BASE ?? "http://localhost:8001/api/v1";

async function readJson(path) {
  const response = await fetch(`${API_BASE}${path}`);

  if (!response.ok) {
    const body = await response.text();
    throw new Error(`${response.status} ${response.statusText}: ${body}`);
  }

  return response.json();
}

async function main() {
  const stats = await readJson("/stores/stats");
  const stores = await readJson(
    "/stores?sw_lat=37.4500000&sw_lng=126.8500000&ne_lat=37.7000000&ne_lng=127.1500000&limit=3",
  );
  const store = await readJson("/stores/1");

  console.log(
    JSON.stringify(
      {
        totalStores: stats.total_stores,
        bboxCount: stores.count,
        firstStore: stores.data[0]?.store_name ?? null,
        storeDetail: store.store_name,
      },
      null,
      2,
    ),
  );
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
