export const metadata = {
  title: "개인정보처리방침",
  description:
    "버터떡 파인더의 개인정보처리방침입니다. 쿠키, 분석 도구, 제3자 서비스 사용 여부를 안내합니다.",
};

export default function PrivacyPage() {
  return (
    <main className="min-h-[calc(100vh-73px)] bg-[linear-gradient(180deg,#fff8f0_0%,#f6efe4_45%,#f1dfcb_100%)] px-4 py-10 text-[#1f1408] md:px-8">
      <article className="mx-auto max-w-4xl rounded-[32px] border border-[#422e1b14] bg-white/80 p-6 shadow-[0_18px_50px_rgba(25,15,4,0.08)] md:p-8">
        <p className="text-sm font-semibold uppercase tracking-[0.22em] text-[#8f3918]">
          Privacy
        </p>
        <h1 className="mt-2 text-4xl font-semibold">개인정보처리방침</h1>

        <section className="mt-8 space-y-6 text-sm leading-8 text-[#4f3827]">
          <div>
            <h2 className="text-xl font-semibold text-[#1f1408]">1. 수집하는 개인정보</h2>
            <p className="mt-2">
              버터떡 파인더는 회원가입 기능을 제공하지 않으며, 이름·전화번호·이메일과 같은
              직접 식별 가능한 개인정보를 수집하지 않습니다.
            </p>
          </div>

          <div>
            <h2 className="text-xl font-semibold text-[#1f1408]">2. 쿠키 및 로그 정보</h2>
            <p className="mt-2">
              서비스 품질 개선과 방문 통계 분석을 위해 브라우저 쿠키, 접속 로그,
              리퍼러 정보가 처리될 수 있습니다. 이는 Google Analytics, 카카오맵 SDK,
              광고 플랫폼 연동 과정에서 사용될 수 있습니다.
            </p>
          </div>

          <div>
            <h2 className="text-xl font-semibold text-[#1f1408]">3. 제3자 서비스</h2>
            <p className="mt-2">
              본 서비스는 카카오맵 SDK, Google Analytics, Google AdSense, 카카오 애드핏,
              쿠팡 파트너스와 같은 제3자 서비스를 사용할 수 있습니다. 각 서비스는
              자체 정책에 따라 쿠키 또는 기술 정보를 처리할 수 있습니다.
            </p>
          </div>

          <div>
            <h2 className="text-xl font-semibold text-[#1f1408]">4. 보관 및 파기</h2>
            <p className="mt-2">
              서비스 운영자가 직접 수집·보관하는 개인정보는 없으며, 제3자 도구가 생성한
              통계 데이터는 해당 서비스 사업자의 정책에 따릅니다.
            </p>
          </div>

          <div>
            <h2 className="text-xl font-semibold text-[#1f1408]">5. 문의</h2>
            <p className="mt-2">
              본 방침은 서비스 구성 변경에 따라 수정될 수 있으며, 변경 시 본 페이지에
              최신 내용을 게시합니다.
            </p>
          </div>
        </section>
      </article>
    </main>
  );
}
