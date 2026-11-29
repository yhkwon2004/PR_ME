import { defineConfig } from 'vite';
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

// 배포 주소 — 링크 미리보기 이미지 · 정식 주소(canonical) · sitemap은 절대 주소여야 한다
const SITE = (process.env.SITE_URL || 'https://kwon-physical-ai.vercel.app').replace(/\/+$/, '');
const ROOT = dirname(fileURLToPath(import.meta.url));
const NAME = '권용현 Physical AI Portfolio';

const readJson = (p) => JSON.parse(readFileSync(resolve(ROOT, p), 'utf8'));
const attr = (s = '') => String(s).replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
// 설명은 미리보기에 잘리지 않을 만큼(약 150자) — 낱말 사이에서 끊는다
const clip = (s, n = 150) => {
  const t = String(s).replace(/\s+/g, ' ').trim();
  if (t.length <= n) return t;
  const cut = t.slice(0, n);
  return `${cut.slice(0, Math.max(cut.lastIndexOf(' '), n - 20))}…`;
};

// index.html의 머리말을 한 페이지 것으로 — 바꿀 태그가 없으면(틀이 바뀌면) 빌드를 멈춘다
function withMeta(html, { path, title, desc, image, type = 'website' }) {
  const url = `${SITE}${path}`;
  const img = `${SITE}${image}`;
  const swaps = [
    [/<title>[^<]*<\/title>/, `<title>${attr(title)}</title>`],
    [/(<meta name="description" content=")[^"]*/, `$1${attr(desc)}`],
    [/(<link rel="canonical" href=")[^"]*/, `$1${url}`],
    [/(<meta property="og:type" content=")[^"]*/, `$1${type}`],
    [/(<meta property="og:url" content=")[^"]*/, `$1${url}`],
    [/(<meta property="og:title" content=")[^"]*/, `$1${attr(title)}`],
    [/(<meta property="og:description" content=")[^"]*/, `$1${attr(desc)}`],
    [/(<meta property="og:image" content=")[^"]*/, `$1${img}`],
    [/(<meta name="twitter:title" content=")[^"]*/, `$1${attr(title)}`],
    [/(<meta name="twitter:description" content=")[^"]*/, `$1${attr(desc)}`],
    [/(<meta name="twitter:image" content=")[^"]*/, `$1${img}`],
  ];
  return swaps.reduce((h, [re, to]) => {
    if (!re.test(h)) throw new Error(`[page-meta] index.html에서 ${re} 를 찾지 못했습니다`);
    return h.replace(re, to);
  }, html);
}

// 링크 미리보기 · 검색: 주소마다(프로필 · 아카이브 · 용어집 · 프로젝트) 제목 · 설명 · 대표 이미지를 담은 HTML을 미리 쓴다.
// 앱은 어느 주소로 들어와도 같다(같은 스크립트) — 카카오톡 · 링크드인처럼 스크립트를 돌리지 않는 미리보기만 이 머리말을 읽는다.
// 함께 sitemap.xml · robots.txt를 쓴다. 미리보기 이미지는 scripts/og_cards.py가 public/og/에 만든다
function pageMeta() {
  let outDir = 'dist';
  let build = false;
  return {
    name: 'portfolio-page-meta',
    configResolved(c) {
      outDir = resolve(c.root, c.build.outDir);
      build = c.command === 'build';
    },
    transformIndexHtml: { order: 'pre', handler: (html) => html.replaceAll('%SITE%', SITE) },
    // 용어집 색인(glossary-index.json — 탭의 수 · 기술 노트 끝의 용어 칩)이 본문(glossary.json)과 맞는지 — 용어를 고친 뒤
    // node scripts/glossary.mjs를 잊으면 알린다(빌드는 계속)
    buildStart() {
      if (!build || !existsSync(resolve(ROOT, 'src/data/glossary.json'))) return;
      const g = readJson('src/data/glossary.json');
      const ix = readJson('src/data/glossary-index.json');
      const stale =
        ix.count !== g.length ||
        g.some((e) => !(e.id in ix.labels)) ||
        g.some((e) => e.uses.some((u) => !(ix.projects[u.project] || []).includes(e.id))) ||
        Object.values(ix.projects).flat().some((id) => !g.some((e) => e.id === id));
      if (stale) this.warn('src/data/glossary-index.json이 glossary.json과 맞지 않습니다 — node scripts/glossary.mjs 를 실행하세요');
    },
    closeBundle() {
      if (!build) return;
      const base = readFileSync(resolve(outDir, 'index.html'), 'utf8');
      const projects = readJson('src/data/projects.json').filter((p) => !p.hidden); // 숨긴 기록은 주소 · 미리보기도 만들지 않는다
      const awards = readJson('src/data/awards.json');
      const press = readJson('src/data/press.json');
      const briefs = existsSync(resolve(ROOT, 'src/data/briefs.json')) ? readJson('src/data/briefs.json') : {};
      const skills = (readFileSync(resolve(ROOT, 'src/data/skills.js'), 'utf8').match(/^\s*\{ d: '/gm) || []).length;
      const glossary = existsSync(resolve(ROOT, 'src/data/glossary.json')) ? readJson('src/data/glossary.json') : [];
      const grand = awards.filter((a) => a.grade.includes('대상')).length;
      const og = (name) => (existsSync(resolve(ROOT, 'public/og', `${name}.jpg`)) ? `/og/${name}.jpg` : '/og.jpg');
      const pages = [
        {
          path: '/about',
          title: `프로필 — ${NAME}`,
          desc: `Physical AI Developer — AI·소프트웨어·하드웨어를 연결해 현장 문제를 푸는 개발자. 프로젝트 ${projects.length} · 수상 ${awards.length} · 보도 ${press.length} — 소개 · 학력 · 기술 스택을 이력서처럼, 영화처럼 한 화면씩.`,
          image: og('about'),
          type: 'profile',
        },
        {
          path: '/resume',
          title: `이력서 — ${NAME}`,
          desc: `한 장으로 보는 이력서 — 학력 · 숫자 · 핵심 역량 · 연도별 이력 · 대표 프로젝트 · 수상 ${awards.length}건 · 자격증 · 보도 · 기술 · 연락처. PDF로 저장할 수 있습니다.`,
          image: og('about'),
        },
        {
          path: '/works',
          title: `프로젝트 ${projects.length} — ${NAME}`,
          desc: `드론 · 모빌리티 · 로봇 · AI · 임베디드 · 창업 — 권용현이 만든 프로젝트 ${projects.length}개를 분야별로 모아 봅니다.`,
          image: og('works'),
        },
        {
          path: '/awards',
          title: `수상 ${awards.length} — ${NAME}`,
          desc: `수상 ${awards.length}건(대상 ${grand}) — 연도별 수상 기록과 상장, 대회 · 등급 · 수여 기관.`,
          image: og('awards'),
        },
        {
          path: '/skills',
          title: `스킬 ${skills} — ${NAME}`,
          desc: `기술 ${skills}개 — 숙련도 점수 대신, 그 기술을 쓴 프로젝트와 수상으로 근거를 셉니다.`,
          image: og('skills'),
        },
        ...(glossary.length
          ? [
              {
                path: '/glossary',
                title: `용어집 ${glossary.length} — ${NAME}`,
                desc: `프로젝트 기록에 나오는 전공 용어 ${glossary.length}개 — 원리부터 번호 붙은 수식 ${glossary.reduce((n, e) => n + e.formulas.length, 0)}개 · 계산 예시 · 이 포트폴리오에서 쓰인 곳 · 참고 문헌까지(AI · 로봇 · 시스템).`,
                image: og('glossary'),
              },
            ]
          : []),
        ...projects.map((p) => ({
          path: `/works/${p.id}`,
          title: `${p.title} — ${NAME}`,
          desc: clip([p.oneLiner, p.summary].filter(Boolean).join(' — ')),
          image: og(p.id),
          type: 'article',
        })),
      ];
      // 프로젝트 발표 슬라이드(/works/<id>/slides) — 미리보기 카드만(sitemap에는 넣지 않는다: 같은 내용의 다른 보기)
      const slides = projects.map((p) => {
        const b = briefs[p.id] || {};
        return {
          path: `/works/${p.id}/slides`,
          title: `${p.title} — 발표 슬라이드 — ${NAME}`,
          desc: clip(['발표 슬라이드', b.headline || p.oneLiner, b.problem].filter(Boolean).join(' — ')),
          image: og(p.id),
          type: 'article',
        };
      });
      // /about → about.html · /works/<id> → works/<id>.html · /works/<id>/slides → works/<id>/slides.html
      // (vercel.json cleanUrls가 확장자 없는 주소로 내어 준다)
      for (const pg of [...pages, ...slides]) {
        const file = resolve(outDir, `.${pg.path}.html`);
        mkdirSync(dirname(file), { recursive: true });
        writeFileSync(file, withMeta(base, pg));
      }
      const day = new Date().toISOString().slice(0, 10);
      const urls = ['/', ...pages.map((p) => p.path)];
      writeFileSync(
        resolve(outDir, 'sitemap.xml'),
        `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls
          .map((u) => `  <url><loc>${SITE}${u}</loc><lastmod>${day}</lastmod></url>`)
          .join('\n')}\n</urlset>\n`
      );
      writeFileSync(resolve(outDir, 'robots.txt'), `User-agent: *\nAllow: /\n\nSitemap: ${SITE}/sitemap.xml\n`);
      this.info?.(`page meta: ${pages.length} pages + ${slides.length} slide decks + sitemap.xml · robots.txt`);
    },
  };
}

export default defineConfig({
  plugins: [pageMeta()],
  build: {
    target: 'es2020',
    chunkSizeWarningLimit: 1200,
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes('node_modules/three')) return 'three';
          if (id.includes('node_modules/gsap')) return 'gsap';
        },
      },
    },
  },
});
