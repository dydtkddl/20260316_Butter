const checkpoints = [
  "Next.js 15 + App Router",
  "TypeScript strict mode",
  "Tailwind CSS",
  "FastAPI 연동 준비",
];

export default function Home() {
  return (
    <main className="shell">
      <section className="hero">
        <p className="eyebrow">Butter Tteok Finder</p>
        <h1>버터떡 맵 프론트엔드 코어를 초기화했습니다.</h1>
        <p className="lede">
          D-0 프로토타입을 Next.js 앱으로 이전하기 위한 기반을 준비했고,
          다음 단계에서 API 클라이언트와 카카오맵 통합을 이어서 구현합니다.
        </p>
        <div className="actions">
          <a
            className="button primary"
            href="/D-0.debug.html"
            target="_blank"
            rel="noreferrer"
          >
            D-0 프로토타입 보기
          </a>
          <a
            className="button secondary"
            href="http://localhost:8001/docs"
            target="_blank"
            rel="noreferrer"
          >
            FastAPI Swagger
          </a>
        </div>
      </section>

      <section className="panel">
        <p className="panel-label">Bootstrap</p>
        <ul className="checklist">
          {checkpoints.map((checkpoint) => (
            <li key={checkpoint}>{checkpoint}</li>
          ))}
        </ul>
      </section>
    </main>
  );
}
