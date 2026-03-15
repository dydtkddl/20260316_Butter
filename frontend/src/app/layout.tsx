import type { Metadata } from "next";
import { Noto_Sans_KR } from "next/font/google";
import { GoogleAnalytics } from "@/components/analytics/GoogleAnalytics";
import { SiteFooter } from "@/components/layout/SiteFooter";
import "./globals.css";

const siteUrl = process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000";
const notoSansKr = Noto_Sans_KR({
  display: "swap",
  preload: true,
  subsets: ["latin"],
  variable: "--font-sans",
  weight: ["400", "500", "600", "700", "800"],
});

export const metadata: Metadata = {
  metadataBase: new URL(siteUrl),
  title: {
    default: "버터떡 파인더 — 전국 버터떡 판매점 지도",
    template: "%s | 버터떡 파인더",
  },
  description:
    "전국 버터떡 판매 매장을 카카오맵에서 찾아보세요. 서울, 부산, 대전 등 14개 지역 79곳 이상의 버터떡 맛집 정보를 제공합니다.",
  keywords: [
    "버터떡",
    "버터떡 맛집",
    "상하이 버터떡",
    "버터떡 파는곳",
    "황요녠가오",
    "버터가오가오",
  ],
  openGraph: {
    title: "버터떡 파인더 — 전국 버터떡 판매점 지도",
    description:
      "전국 14개 지역의 버터떡 판매점 79곳 이상을 지역 페이지와 카카오맵으로 제공합니다.",
    siteName: "버터떡 파인더",
    type: "website",
    locale: "ko_KR",
    url: siteUrl,
  },
  robots: {
    index: true,
    follow: true,
  },
  formatDetection: {
    address: false,
    email: false,
    telephone: false,
  },
};

type RootLayoutProps = Readonly<{
  children: React.ReactNode;
}>;

export default function RootLayout({ children }: RootLayoutProps) {
  return (
    <html lang="ko">
      <body className={notoSansKr.variable}>
        <GoogleAnalytics />
        <div className="flex min-h-screen flex-col">
          <div className="flex-1">{children}</div>
          <SiteFooter />
        </div>
      </body>
    </html>
  );
}
