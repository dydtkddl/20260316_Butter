export default function Loading() {
  return (
    <main className="min-h-screen bg-[linear-gradient(180deg,#fff8f0_0%,#f6efe4_45%,#f1dfcb_100%)] px-4 py-6 md:px-8 md:py-8">
      <div className="mx-auto grid max-w-6xl gap-6">
        <section className="overflow-hidden rounded-[32px] border border-[#422e1b14] bg-white/70 p-6 shadow-[0_18px_50px_rgba(25,15,4,0.08)]">
          <div className="h-4 w-28 animate-pulse rounded-full bg-[#ead8c2]" />
          <div className="mt-4 h-10 w-3/4 animate-pulse rounded-full bg-[#f1e3d3]" />
          <div className="mt-3 h-5 w-full animate-pulse rounded-full bg-[#f4e8dc]" />
          <div className="mt-2 h-5 w-2/3 animate-pulse rounded-full bg-[#f4e8dc]" />
        </section>

        <section className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_320px]">
          <div className="h-[420px] animate-pulse rounded-[28px] border border-[#422e1b14] bg-[#ead8c2] shadow-[0_18px_50px_rgba(25,15,4,0.08)]" />
          <div className="space-y-4">
            <div className="h-[140px] animate-pulse rounded-[28px] border border-[#422e1b14] bg-white/70 shadow-[0_18px_50px_rgba(25,15,4,0.08)]" />
            <div className="h-[260px] animate-pulse rounded-[28px] border border-[#422e1b14] bg-white/70 shadow-[0_18px_50px_rgba(25,15,4,0.08)]" />
          </div>
        </section>

        <section className="grid gap-4 md:grid-cols-2">
          {Array.from({ length: 4 }).map((_, index) => (
            <div
              className="rounded-[28px] border border-[#422e1b14] bg-white/76 p-5 shadow-[0_18px_50px_rgba(25,15,4,0.08)]"
              key={`loading-card-${index}`}
            >
              <div className="h-4 w-20 animate-pulse rounded-full bg-[#ead8c2]" />
              <div className="mt-4 h-8 w-2/3 animate-pulse rounded-full bg-[#f0e0cf]" />
              <div className="mt-4 h-4 w-full animate-pulse rounded-full bg-[#f4e8dc]" />
              <div className="mt-2 h-4 w-5/6 animate-pulse rounded-full bg-[#f4e8dc]" />
              <div className="mt-6 h-10 w-32 animate-pulse rounded-full bg-[#e2bca0]" />
            </div>
          ))}
        </section>
      </div>
    </main>
  );
}
