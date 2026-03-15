"use client";

import { useEffect, useState } from "react";
import { fetchStoreStats } from "@/lib/api";
import type { StatsResponse } from "@/lib/types";

interface StatsPanelProps {
  onStatsLoad?: (stats: StatsResponse) => void;
}

function formatDate(value: string | null): string {
  if (!value) {
    return "업데이트 정보 없음";
  }

  return new Intl.DateTimeFormat("ko-KR", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

export function StatsPanel({ onStatsLoad }: StatsPanelProps) {
  const [stats, setStats] = useState<StatsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();

    async function loadStats() {
      try {
        const nextStats = await fetchStoreStats({ signal: controller.signal });
        setStats(nextStats);
        setError(null);
        onStatsLoad?.(nextStats);
      } catch (statsError: unknown) {
        if (controller.signal.aborted) {
          return;
        }

        if (statsError instanceof Error) {
          setError(statsError.message);
        } else {
          setError("통계 데이터를 불러오지 못했습니다.");
        }
      }
    }

    void loadStats();

    return () => controller.abort();
  }, [onStatsLoad]);

  if (error) {
    return (
      <aside className="w-full rounded-[24px] border border-[#7d1f1f26] bg-[#fff4f4]/96 p-4 text-sm text-[#7d1f1f] shadow-[0_20px_45px_rgba(40,12,12,0.16)] backdrop-blur">
        {error}
      </aside>
    );
  }

  if (!stats) {
    return (
      <aside className="w-full rounded-[24px] border border-white/35 bg-[#1f1408]/78 p-4 text-sm text-[#fff2e3] shadow-[0_20px_45px_rgba(20,10,2,0.22)] backdrop-blur">
        통계 패널 로딩 중...
      </aside>
    );
  }

  const regionCount = Object.keys(stats.by_region).length;
  const sourceRows = Object.entries(stats.by_source);

  return (
    <aside className="w-full rounded-[24px] border border-white/35 bg-[#1f1408]/80 p-4 text-[#fff7ef] shadow-[0_20px_45px_rgba(20,10,2,0.22)] backdrop-blur">
      <p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-[#ffd2b7]">
        Butter Tteok Finder
      </p>
      <h2 className="mt-1 text-xl font-semibold">전국 버터떡 매장 현황</h2>

      <div className="mt-4 grid grid-cols-3 gap-2">
        <div className="rounded-[18px] bg-white/7 p-3">
          <p className="text-[11px] uppercase tracking-[0.18em] text-[#ffbe93]">전체</p>
          <p className="mt-1 text-lg font-semibold">{stats.total_stores}</p>
        </div>
        <div className="rounded-[18px] bg-white/7 p-3">
          <p className="text-[11px] uppercase tracking-[0.18em] text-[#ffbe93]">활성</p>
          <p className="mt-1 text-lg font-semibold">{stats.active_stores}</p>
        </div>
        <div className="rounded-[18px] bg-white/7 p-3">
          <p className="text-[11px] uppercase tracking-[0.18em] text-[#ffbe93]">지역</p>
          <p className="mt-1 text-lg font-semibold">{regionCount}</p>
        </div>
      </div>

      <div className="mt-4 space-y-2 text-sm text-[#f3dfcf]">
        {sourceRows.map(([source, count]) => (
          <div
            className="flex items-center justify-between rounded-[16px] bg-white/7 px-3 py-2"
            key={source}
          >
            <span>{source}</span>
            <span className="font-semibold text-white">{count}</span>
          </div>
        ))}
      </div>

      <p className="mt-4 text-xs leading-5 text-[#ffd8c0]">
        마지막 갱신: {formatDate(stats.last_updated)}
      </p>
    </aside>
  );
}
