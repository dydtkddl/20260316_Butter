export const metadata = {
  title: "이용약관",
  description:
    "버터떡 파인더 이용약관입니다. 서비스 목적, 면책 조항, 저작권 정책을 안내합니다.",
};

export default function TermsPage() {
  return (
    <main className="min-h-[calc(100vh-73px)] bg-[linear-gradient(180deg,#fff8f0_0%,#f6efe4_45%,#f1dfcb_100%)] px-4 py-10 text-[#1f1408] md:px-8">
      <article className="mx-auto max-w-4xl rounded-[32px] border border-[#422e1b14] bg-white/80 p-6 shadow-[0_18px_50px_rgba(25,15,4,0.08)] md:p-8">
        <p className="text-sm font-semibold uppercase tracking-[0.22em] text-[#8f3918]">
          Terms
        </p>
        <h1 className="mt-2 text-4xl font-semibold">이용약관</h1>

        <section className="mt-8 space-y-6 text-sm leading-8 text-[#4f3827]">
          <div>
            <h2 className="text-xl font-semibold text-[#1f1408]">1. 서비스 목적</h2>
            <p className="mt-2">
              버터떡 파인더는 전국 버터떡 판매 매장 정보를 지도와 지역 페이지 형태로
              제공하는 정보성 서비스입니다.
            </p>
          </div>

          <div>
            <h2 className="text-xl font-semibold text-[#1f1408]">2. 정보 제공 범위</h2>
            <p className="mt-2">
              매장 정보는 공개 데이터와 검색 API 결과를 기반으로 정리되며, 영업 상태,
              재고, 메뉴 구성의 실시간 정확성을 보증하지 않습니다.
            </p>
          </div>

          <div>
            <h2 className="text-xl font-semibold text-[#1f1408]">3. 면책 조항</h2>
            <p className="mt-2">
              서비스 이용자가 본 서비스를 참고하여 방문한 매장의 영업 종료, 휴무,
              메뉴 변경 등으로 인한 손해에 대해 운영자는 책임을 지지 않습니다.
            </p>
          </div>

          <div>
            <h2 className="text-xl font-semibold text-[#1f1408]">4. 저작권</h2>
            <p className="mt-2">
              본 서비스의 레이아웃, 편집된 데이터, 문구, 이미지 자산은 별도 표시가 없는 한
              서비스 운영자에게 귀속됩니다. 외부 플랫폼 원본 정보의 권리는 각 제공자에게 있습니다.
            </p>
          </div>

          <div>
            <h2 className="text-xl font-semibold text-[#1f1408]">5. 약관 변경</h2>
            <p className="mt-2">
              본 약관은 서비스 정책 변경 시 수정될 수 있으며, 수정된 내용은 본 페이지를 통해 고지됩니다.
            </p>
          </div>
        </section>
      </article>
    </main>
  );
}
