import { fetchStoreStatsServer } from "@/lib/server-api";

export const revalidate = 3600;

export const metadata = {
  title: "서비스 소개",
  description:
    "버터떡 파인더의 데이터 수집 방식과 갱신 주기, 현재 매장 수를 소개합니다.",
};

function formatDate(value: string | null): string {
  if (!value) {
    return "업데이트 정보 없음";
  }

  return new Intl.DateTimeFormat("ko-KR", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

export default async function AboutPage() {
  const stats = await fetchStoreStatsServer(revalidate);
  const regionCount = Object.keys(stats.by_region).length;

  return (
    <main className="min-h-[calc(100vh-73px)] bg-[linear-gradient(180deg,#fff8f0_0%,#f6efe4_45%,#f1dfcb_100%)] px-4 py-10 text-[#1f1408] md:px-8">
      <article className="mx-auto max-w-5xl rounded-[32px] border border-[#422e1b14] bg-white/80 p-6 shadow-[0_18px_50px_rgba(25,15,4,0.08)] md:p-8">
        <p className="text-sm font-semibold uppercase tracking-[0.22em] text-[#8f3918]">
          About
        </p>
        <h1 className="mt-2 text-4xl font-semibold">버터떡 파인더 소개</h1>
        <p className="mt-4 max-w-3xl text-base leading-8 text-[#5b4430]">
          전국 {stats.total_stores}곳의 버터떡 판매점을 지역별 페이지와 카카오맵으로
          정리하는 서비스입니다. 현재 {regionCount}개 지역 데이터를 커버하고 있습니다.
        </p>

        <div className="mt-8 grid gap-4 md:grid-cols-3">
          <div className="rounded-[24px] bg-[#f4e4d4] p-5">
            <p className="text-sm font-semibold uppercase tracking-[0.18em] text-[#8f3918]">
              Stores
            </p>
            <p className="mt-2 text-3xl font-semibold">{stats.total_stores}</p>
          </div>
          <div className="rounded-[24px] bg-[#f4e4d4] p-5">
            <p className="text-sm font-semibold uppercase tracking-[0.18em] text-[#8f3918]">
              Regions
            </p>
            <p className="mt-2 text-3xl font-semibold">{regionCount}</p>
          </div>
          <div className="rounded-[24px] bg-[#f4e4d4] p-5">
            <p className="text-sm font-semibold uppercase tracking-[0.18em] text-[#8f3918]">
              Last Updated
            </p>
            <p className="mt-2 text-sm font-semibold leading-7">{formatDate(stats.last_updated)}</p>
          </div>
        </div>

        <section className="mt-10 grid gap-6 md:grid-cols-2">
          <div className="rounded-[28px] border border-[#422e1b14] bg-[#fff8f0] p-6">
            <h2 className="text-2xl font-semibold">데이터 수집 방식</h2>
            <p className="mt-3 text-sm leading-8 text-[#4f3827]">
              카카오 로컬 API와 네이버 지역 검색 데이터를 바탕으로 버터떡 판매점 후보를 수집하고,
              정제 및 중복 제거를 거쳐 지역별 매장 정보로 제공합니다.
            </p>
          </div>
          <div className="rounded-[28px] border border-[#422e1b14] bg-[#fff8f0] p-6">
            <h2 className="text-2xl font-semibold">갱신 주기</h2>
            <p className="mt-3 text-sm leading-8 text-[#4f3827]">
              백엔드 데이터는 매일 2회 자동 갱신을 목표로 운영되며, 프론트엔드 지역 페이지는 ISR로
              24시간마다 다시 생성되어 최신 목록을 반영합니다.
            </p>
          </div>
        </section>
      </article>
    </main>
  );
}
