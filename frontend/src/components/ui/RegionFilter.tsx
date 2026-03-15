"use client";

interface RegionFilterProps {
  counts: Record<string, number>;
  selectedRegion: string | null;
  onSelectRegion: (region: string) => void;
}

export function RegionFilter({
  counts,
  selectedRegion,
  onSelectRegion,
}: RegionFilterProps) {
  const regions = Object.entries(counts).sort(([, left], [, right]) => right - left);

  if (!regions.length) {
    return null;
  }

  return (
    <aside className="rounded-t-[28px] border border-[#422e1b1f] bg-[#fff8f0]/96 p-4 shadow-[0_-18px_40px_rgba(25,15,4,0.12)] backdrop-blur md:rounded-[24px] md:border-white/30 md:bg-white/82 md:shadow-[0_18px_40px_rgba(25,15,4,0.14)]">
      <div className="mb-3 flex items-center justify-between">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-[#8f3918]">
            Regions
          </p>
          <h2 className="text-lg font-semibold text-[#1f1408]">지역 필터</h2>
        </div>
        <span className="rounded-full bg-[#f0dac6] px-3 py-1 text-xs font-semibold text-[#8f3918]">
          {regions.length}개
        </span>
      </div>

      <div className="flex gap-2 overflow-x-auto pb-1 md:max-h-[420px] md:flex-col md:overflow-y-auto md:overflow-x-hidden">
        {regions.map(([region, count]) => {
          const isActive = selectedRegion === region;

          return (
            <button
              className={`shrink-0 rounded-full border px-4 py-2 text-sm font-medium transition md:flex md:w-full md:items-center md:justify-between md:rounded-[18px] ${
                isActive
                  ? "border-[#b8562f] bg-[#b8562f] text-[#fff8f0]"
                  : "border-[#422e1b1a] bg-white/82 text-[#3b2614] hover:border-[#b8562f66] hover:bg-[#fff0e4]"
              }`}
              key={region}
              onClick={() => onSelectRegion(region)}
              type="button"
            >
              <span>{region}</span>
              <span className="ml-2 md:ml-4">{count}</span>
            </button>
          );
        })}
      </div>
    </aside>
  );
}
