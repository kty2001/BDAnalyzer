// Cloudflare Pages Functions 미들웨어: 사이트 전체 요청에 대해 HTTP Basic Auth를 강제한다.
// _redirects/robots.txt는 "검색 노출"과 "특정 메타 파일 접근"만 막을 뿐, 사이트 자체는
// URL만 알면 누구나 볼 수 있는 상태였다. 원본 PDF 기반 콘텐츠를 다루는 개인용 도구라
// 링크가 새어나가도 비밀번호 없이는 아무것도 못 보게 실제 접근 자체를 막아둔다.
//
// 배포 후 Cloudflare Pages 프로젝트 설정 > Settings > Environment variables 에서
// SITE_USER / SITE_PASSWORD 를 Secret으로 등록해야 동작한다 (등록 전엔 통과시킴).

export async function onRequest(context) {
  const { request, env, next } = context;

  const expectedUser = env.SITE_USER;
  const expectedPass = env.SITE_PASSWORD;

  // 아직 환경변수를 설정하지 않았다면(예: 로컬 프리뷰) 인증을 건너뛴다.
  if (!expectedUser || !expectedPass) {
    return next();
  }

  const authHeader = request.headers.get("Authorization") || "";
  const [scheme, encoded] = authHeader.split(" ");

  if (scheme === "Basic" && encoded) {
    let decoded = "";
    try {
      decoded = atob(encoded);
    } catch {
      decoded = "";
    }
    const sepIndex = decoded.indexOf(":");
    const user = sepIndex >= 0 ? decoded.slice(0, sepIndex) : "";
    const pass = sepIndex >= 0 ? decoded.slice(sepIndex + 1) : "";

    if (user === expectedUser && pass === expectedPass) {
      return next();
    }
  }

  return new Response("이 사이트는 비공개입니다. 접근하려면 인증이 필요합니다.", {
    status: 401,
    headers: {
      "WWW-Authenticate": 'Basic realm="BDAnalyzer", charset="UTF-8"',
      "Content-Type": "text/plain; charset=UTF-8",
    },
  });
}
