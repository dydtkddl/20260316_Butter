import Link from "next/link";

export function SiteFooter() {
  return (
    <footer className="border-t border-[#422e1b12] bg-[#fff8f0]/92 px-4 py-4 text-sm text-[#5b4430] backdrop-blur">
      <div className="mx-auto flex max-w-6xl flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <p>버터떡 파인더 · 전국 버터떡 판매점 정보 아카이브</p>
        <nav className="flex flex-wrap items-center gap-3 text-[#8f3918]">
          <Link href="/">홈</Link>
          <Link href="/stores">지역 목록</Link>
          <Link href="/about">소개</Link>
          <Link href="/privacy">개인정보처리방침</Link>
          <Link href="/terms">이용약관</Link>
        </nav>
      </div>
    </footer>
  );
}
