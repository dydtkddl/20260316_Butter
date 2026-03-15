import Image from "next/image";
import Link from "next/link";
import { DynamicKakaoMap } from "@/components/map";
import { JsonLd } from "@/components/seo/JsonLd";
import { encodeRegionPath } from "@/lib/regions";
import { fetchStoreStatsServer } from "@/lib/server-api";

export default async function Home() {
  const stats = await fetchStoreStatsServer(3600);
  const topRegions = Object.entries(stats.by_region)
    .sort(([, left], [, right]) => right - left)
    .slice(0, 4);
  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000";

  const jsonLd = [
    {
      "@context": "https://schema.org",
      "@type": "WebSite",
      name: "버터떡 파인더",
      url: siteUrl,
      description:
        "전국 버터떡 판매 매장을 카카오맵과 지역 페이지로 탐색할 수 있는 서비스",
    },
    {
      "@context": "https://schema.org",
      "@type": "ItemList",
      name: "버터떡 지역 목록",
      itemListElement: topRegions.map(([region, count], index) => ({
        "@type": "ListItem",
        position: index + 1,
        name: `${region} 버터떡 파는곳 ${count}곳`,
        url: `${siteUrl}${encodeRegionPath(region)}`,
      })),
    },
  ];

  return (
    <main className="relative h-screen w-screen overflow-hidden">
      <JsonLd data={jsonLd} />
      <DynamicKakaoMap />

      <section className="absolute bottom-24 left-4 z-20 w-[min(360px,calc(100vw-2rem))] rounded-[26px] border border-white/35 bg-white/86 p-4 text-[#1f1408] shadow-[0_18px_45px_rgba(25,15,4,0.16)] backdrop-blur md:bottom-6 md:left-6">
        <p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-[#8f3918]">
          Explore Regions
        </p>
        <h2 className="mt-1 text-xl font-semibold">지역 페이지로 바로 이동</h2>
        <p className="mt-2 text-sm leading-6 text-[#5b4430]">
          14개 지역, 총 {stats.total_stores}곳의 버터떡 판매점을 지역 페이지와 정적 콘텐츠로 제공합니다.
        </p>

        <div className="mt-4 overflow-hidden rounded-[22px] border border-[#422e1b12] bg-[#f4e3d2]">
          <Image
            alt="버터떡 파인더 대표 비주얼"
            className="h-auto w-full"
            height={720}
            priority
            sizes="(max-width: 768px) calc(100vw - 2rem), 360px"
            src="/butterttok-card.png"
            width={1280}
          />
        </div>

        <div className="mt-4 flex flex-wrap gap-2">
          <Link
            className="rounded-full bg-[#b8562f] px-4 py-2 text-sm font-semibold text-[#fff8f0]"
            href="/stores"
          >
            전체 지역 보기
          </Link>
          {topRegions.map(([region, count]) => (
            <Link
              className="rounded-full border border-[#422e1b1f] bg-[#fff8f0] px-4 py-2 text-sm font-medium text-[#3b2614]"
              href={encodeRegionPath(region)}
              key={region}
            >
              {region} {count}
            </Link>
          ))}
        </div>
      </section>
    </main>
  );
}
