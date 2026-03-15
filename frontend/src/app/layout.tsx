import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Butter Tteok Finder",
  description: "버터떡 매장을 지도 위에서 찾는 Next.js 프론트엔드",
};

type RootLayoutProps = Readonly<{
  children: React.ReactNode;
}>;

export default function RootLayout({ children }: RootLayoutProps) {
  return (
    <html lang="ko">
      <body>{children}</body>
    </html>
  );
}
