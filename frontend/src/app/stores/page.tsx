import Link from "next/link";
import { encodeRegionPath } from "@/lib/regions";
import { fetchStoreStatsServer } from "@/lib/server-api";

export const revalidate = 86400;

export default async function StoresIndexPage() {
  const stats = await fetchStoreStatsServer(revalidate);
  const regions = Object.entries(stats.by_region).sort(([, left], [, right]) => right - left);

  return (
    <main className="min-h-screen bg-[linear-gradient(180deg,#fff8f0_0%,#f6efe4_45%,#f1dfcb_100%)] px-4 py-10 text-[#1f1408] md:px-8">
      <div className="mx-auto max-w-6xl">
        <p className="text-sm font-semibold uppercase tracking-[0.22em] text-[#8f3918]">
          Regions
        </p>
        <h1 className="mt-2 text-4xl font-semibold md:text-5xl">
          지역별 버터떡 판매점 찾기
        </h1>
        <p className="mt-4 max-w-3xl text-base leading-8 text-[#5b4430]">
          전국 {stats.total_stores}곳의 버터떡 판매점을 14개 지역 단위로 정리했습니다.
          원하는 지역을 선택하면 ISR로 생성된 지역 전용 페이지와 매장 리스트를 볼 수 있습니다.
        </p>

        <div className="mt-8 grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {regions.map(([region, count]) => (
            <Link
              className="rounded-[28px] border border-[#422e1b14] bg-white/76 p-6 shadow-[0_18px_50px_rgba(25,15,4,0.08)] transition hover:-translate-y-0.5 hover:border-[#b8562f55] hover:shadow-[0_24px_60px_rgba(25,15,4,0.14)]"
              href={encodeRegionPath(region)}
              key={region}
            >
              <p className="text-sm font-semibold uppercase tracking-[0.18em] text-[#8f3918]">
                Region
              </p>
              <h2 className="mt-2 text-2xl font-semibold">{region}</h2>
              <p className="mt-3 text-sm leading-7 text-[#5b4430]">
                버터떡 파는곳 {count}곳을 지역 지도와 카드 목록으로 확인합니다.
              </p>
              <span className="mt-6 inline-flex rounded-full bg-[#b8562f] px-4 py-2 text-sm font-semibold text-[#fff8f0]">
                {region} 페이지 보기
              </span>
            </Link>
          ))}
        </div>
      </div>
    </main>
  );
}
