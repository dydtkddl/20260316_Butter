import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { AdSenseSlot } from "@/components/ads/AdSenseSlot";
import { CoupangBanner } from "@/components/ads/CoupangBanner";
import { KakaoAdfit } from "@/components/ads/KakaoAdfit";
import { RegionStoresMapEntry } from "@/components/map/RegionStoresMapEntry";
import { JsonLd } from "@/components/seo/JsonLd";
import { REGION_VIEWPORTS } from "@/lib/constants";
import { decodeRegionParam, encodeRegionPath, REGION_NAMES } from "@/lib/regions";
import { fetchAllStoresServer, fetchStoreStatsServer } from "@/lib/server-api";

export const revalidate = 86400;

interface RegionPageProps {
  params: Promise<{
    region: string;
  }>;
}

function getRegionStores(region: string, stores: Awaited<ReturnType<typeof fetchAllStoresServer>>) {
  return stores.filter((store) => store.region === region);
}

export async function generateStaticParams() {
  return REGION_NAMES.map((region) => ({ region }));
}

export async function generateMetadata({
  params,
}: RegionPageProps): Promise<Metadata> {
  const region = decodeRegionParam((await params).region);

  if (!REGION_VIEWPORTS[region]) {
    return {};
  }

  const [stats, stores] = await Promise.all([
    fetchStoreStatsServer(revalidate),
    fetchAllStoresServer(revalidate),
  ]);
  const regionStores = getRegionStores(region, stores);
  const count = stats.by_region[region] ?? regionStores.length;
  const representative = regionStores[0]?.store_name ?? "버터떡 맛집";
  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000";

  return {
    title: `${region} 버터떡 파는곳 ${count}곳`,
    description: `${region}에서 버터떡 파는곳 ${count}곳을 찾으세요. 대표 매장 ${representative}를 포함한 지역 매장 리스트와 지도를 제공합니다.`,
    openGraph: {
      title: `${region} 버터떡 파는곳 ${count}곳`,
      description: `${region} 버터떡 판매점 ${count}곳과 대표 매장 ${representative} 정보를 제공합니다.`,
      url: `${siteUrl}${encodeRegionPath(region)}`,
      type: "website",
      locale: "ko_KR",
    },
    alternates: {
      canonical: encodeRegionPath(region),
    },
    other: stats.last_updated
      ? {
          dateModified: stats.last_updated,
        }
      : undefined,
  };
}

export default async function RegionPage({ params }: RegionPageProps) {
  const region = decodeRegionParam((await params).region);
  const viewport = REGION_VIEWPORTS[region];

  if (!viewport) {
    notFound();
  }

  const [stats, stores] = await Promise.all([
    fetchStoreStatsServer(revalidate),
    fetchAllStoresServer(revalidate),
  ]);
  const regionStores = getRegionStores(region, stores);
  const count = stats.by_region[region] ?? regionStores.length;
  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000";
  const jsonLd = [
    {
      "@context": "https://schema.org",
      "@type": "ItemList",
      name: `${region} 버터떡 판매점`,
      itemListElement: regionStores.map((store, index) => ({
        "@type": "ListItem",
        position: index + 1,
        name: store.store_name,
        url: `${siteUrl}${encodeRegionPath(region)}#store-${store.id}`,
      })),
    },
    {
      "@context": "https://schema.org",
      "@type": "FAQPage",
      mainEntity: [
        {
          "@type": "Question",
          name: `${region}에서 버터떡 파는 곳은 어디인가요?`,
          acceptedAnswer: {
            "@type": "Answer",
            text: `${region} 지역 페이지에서 버터떡 판매점 ${count}곳의 지도와 카드 목록을 확인할 수 있습니다.`,
          },
        },
        {
          "@type": "Question",
          name: `${region} 매장 정보는 얼마나 자주 업데이트되나요?`,
          acceptedAnswer: {
            "@type": "Answer",
            text: "지역 페이지는 24시간 ISR 주기로 재생성되며, 백엔드 통계는 매일 갱신된 데이터를 반영합니다.",
          },
        },
      ],
    },
    ...regionStores.map((store) => ({
      "@context": "https://schema.org",
      "@type": "LocalBusiness",
      name: store.store_name,
      address: store.road_address ?? store.address ?? undefined,
      telephone: store.phone ?? undefined,
      geo:
        store.latitude && store.longitude
          ? {
              "@type": "GeoCoordinates",
              latitude: Number.parseFloat(store.latitude),
              longitude: Number.parseFloat(store.longitude),
            }
          : undefined,
      servesCuisine: "버터떡",
      url: `${siteUrl}${encodeRegionPath(region)}#store-${store.id}`,
    })),
  ];

  return (
    <main className="min-h-screen bg-[linear-gradient(180deg,#fff8f0_0%,#f6efe4_45%,#f1dfcb_100%)] px-4 py-8 text-[#1f1408] md:px-8 md:py-10">
      <JsonLd data={jsonLd} />
      <div className="mx-auto max-w-6xl">
        <div className="flex flex-wrap items-center gap-3 text-sm font-medium text-[#8f3918]">
          <Link href="/" className="rounded-full bg-white/80 px-4 py-2 shadow-sm">
            홈
          </Link>
          <Link href="/stores" className="rounded-full bg-white/80 px-4 py-2 shadow-sm">
            지역 목록
          </Link>
        </div>

        <header className="mt-6 rounded-[32px] border border-[#422e1b14] bg-white/74 p-6 shadow-[0_18px_50px_rgba(25,15,4,0.08)] md:p-8">
          <p className="text-sm font-semibold uppercase tracking-[0.22em] text-[#8f3918]">
            {region}
          </p>
          <h1 className="mt-2 text-4xl font-semibold md:text-5xl">
            {region} 버터떡 파는곳 {count}곳
          </h1>
          <p className="mt-4 max-w-3xl text-base leading-8 text-[#5b4430]">
            {region}에서 확인된 버터떡 판매 매장을 지도와 카드 리스트로 정리했습니다.
            카카오 로컬/네이버 지역 검색 기반 데이터이며, 페이지는 24시간 주기로 재생성됩니다.
          </p>
        </header>

        <AdSenseSlot
          className="mt-6"
          minHeight={120}
          slotId="region-atf"
          title="ATF 리더보드"
        />

        <div className="mt-8 grid gap-8 xl:grid-cols-[minmax(0,1fr)_320px]">
          <section>
            <RegionStoresMapEntry center={viewport} level={viewport.level} stores={regionStores} />
          </section>

          <aside className="space-y-4">
            <AdSenseSlot minHeight={280} slotId="region-sidebar" title="사이드바 광고" />
            <KakaoAdfit />
          </aside>
        </div>

        <section className="mt-8 grid gap-4 md:grid-cols-2">
          {regionStores.map((store) => {
            const address = store.road_address ?? store.address ?? "주소 정보 없음";
            const lat = Number.parseFloat(store.latitude ?? "");
            const lng = Number.parseFloat(store.longitude ?? "");
            const hasCoords = !Number.isNaN(lat) && !Number.isNaN(lng);
            const kakaoLink = hasCoords
              ? `https://map.kakao.com/link/map/${encodeURIComponent(store.store_name)},${lat},${lng}`
              : `https://map.kakao.com/link/search/${encodeURIComponent(store.store_name)}`;

            return (
              <article
                id={`store-${store.id}`}
                className="rounded-[28px] border border-[#422e1b14] bg-white/78 p-5 shadow-[0_18px_50px_rgba(25,15,4,0.08)]"
                key={store.id}
              >
                <p className="text-sm font-semibold uppercase tracking-[0.18em] text-[#8f3918]">
                  {store.category ?? "미분류"}
                </p>
                <h2 className="mt-2 text-2xl font-semibold">{store.store_name}</h2>
                <p className="mt-3 text-sm leading-7 text-[#5b4430]">{address}</p>
                <div className="mt-4 flex flex-wrap items-center gap-3 text-sm text-[#5b4430]">
                  <span className="rounded-full bg-[#f1e0cf] px-3 py-1">{store.source_platform}</span>
                  {store.phone ? (
                    <span className="rounded-full bg-[#f1e0cf] px-3 py-1">{store.phone}</span>
                  ) : null}
                </div>
                <a
                  className="mt-6 inline-flex rounded-full bg-[#b8562f] px-4 py-2 text-sm font-semibold text-[#fff8f0]"
                  href={kakaoLink}
                  rel="noreferrer"
                  target="_blank"
                >
                  카카오맵 링크
                </a>
              </article>
            );
          })}
        </section>

        <AdSenseSlot
          className="mt-8"
          minHeight={220}
          slotId="region-inline"
          title="인콘텐츠 광고"
        />

        <section className="mt-10 rounded-[28px] border border-[#422e1b14] bg-[#1f1408]/80 p-6 text-[#fff7ef] shadow-[0_18px_50px_rgba(25,15,4,0.14)]">
          <p className="text-sm font-semibold uppercase tracking-[0.22em] text-[#ffd2b7]">
            Nearby Regions
          </p>
          <div className="mt-4 flex flex-wrap gap-3">
            {REGION_NAMES.filter((name) => name !== region).map((name) => (
              <Link
                className="rounded-full border border-white/14 bg-white/8 px-4 py-2 text-sm text-[#fff1e2] transition hover:border-white/30 hover:bg-white/12"
                href={encodeRegionPath(name)}
                key={name}
              >
                {name}
              </Link>
            ))}
          </div>
        </section>

        <CoupangBanner className="mt-8" />
      </div>
    </main>
  );
}
