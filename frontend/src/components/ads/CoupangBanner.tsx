interface CoupangBannerProps {
  className?: string;
}

export function CoupangBanner({ className }: CoupangBannerProps) {
  const partnerId = process.env.NEXT_PUBLIC_COUPANG_PARTNER_ID?.trim();

  if (!partnerId) {
    return null;
  }

  return (
    <section
      className={`rounded-[28px] border border-[#d9c4b0] bg-[#fff8f0] p-5 text-[#1f1408] shadow-[0_18px_45px_rgba(25,15,4,0.08)] ${className ?? ""}`.trim()}
    >
      <p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-[#8f3918]">
        Coupang Partners
      </p>
      <h2 className="mt-2 text-xl font-semibold">버터떡과 함께 둘러볼 추천 상품</h2>
      <p className="mt-3 text-sm leading-7 text-[#5b4430]">
        파트너 ID가 연결되면 쿠팡 파트너스 배너가 이 위치에 표시됩니다. 현재는
        수익화 슬롯 배치와 법적 고지 문구만 준비된 상태입니다.
      </p>
      <a
        className="mt-5 inline-flex rounded-full bg-[#b8562f] px-4 py-2 text-sm font-semibold text-[#fff8f0]"
        href={`https://partners.coupang.com/#affiliate/ws/link-to-any-page?partner_id=${encodeURIComponent(partnerId)}`}
        rel="noreferrer"
        target="_blank"
      >
        쿠팡 파트너스 설정 열기
      </a>
      <p className="mt-4 text-xs leading-6 text-[#7a5b45]">
        이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.
      </p>
    </section>
  );
}
