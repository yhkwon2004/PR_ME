import { defineConfig, runnerImport } from 'vite';
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { contentSplit } from './scripts/vite-content.js';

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

// 화면이 스크립트를 기다리지 않게: 페이지 본문을 HTML에 미리 써 둔다(site.js renderPage — 같은 코드로 그린 같은 글).
// 스크립트가 오면 다시 그리지 않고 동작만 붙인다(site.js mount). 검색 · 스크립트를 끈 브라우저에서도 글이 보인다
const once = (html, from, to) => {
  if (!html.includes(from)) throw new Error(`[page-meta] index.html에서 ${from.slice(0, 80)} 를 찾지 못했습니다`);
  return html.replace(from, () => to);
};
const PAGE = '<div class="page" id="page" tabindex="-1" hidden></div>';
const asPage = (html, key, body) =>
  once(
    once(once(html, '<section id="boot" ', '<section id="boot" hidden '), '<body>', '<body class="page-open">'),
    PAGE,
    `<div class="page" id="page" tabindex="-1"${key ? ` data-pre="${attr(key)}"` : ''}>${body}</div>`
  );
const preload = (html, files) =>
  once(
    html,
    '</head>',
    `${[...new Set(files)].map((f) => (f.endsWith('.woff2') ? `<link rel="preload" as="font" type="font/woff2" crossorigin href="/${f}" />` : f.endsWith('.css') ? `<link rel="preload" as="style" href="/${f}" />` : `<link rel="modulepreload" crossorigin href="/${f}" />`)).join('\n    ')}\n  </head>`
  );

// 링크 미리보기 · 검색: 주소마다(프로필 · 아카이브 · 용어집 · 프로젝트) 제목 · 설명 · 대표 이미지를 담은 HTML을 미리 쓴다.
// 앱은 어느 주소로 들어와도 같다(같은 스크립트) — 카카오톡 · 링크드인처럼 스크립트를 돌리지 않는 미리보기만 이 머리말을 읽는다.
// 함께 sitemap.xml · robots.txt를 쓴다. 미리보기 이미지는 scripts/og_cards.py가 public/og/에 만든다
function pageMeta() {
  let outDir = 'dist';
  let build = false;
  let bundle = {};
  // 그 모듈이 든 조각과 그 조각이 바로 필요로 하는 조각 · 스타일(첫 묶음에 이미 있는 것은 빼고)
  const chunkOf = (test) => Object.values(bundle).find((c) => c.type === 'chunk' && !c.isEntry && c.facadeModuleId && test(c.facadeModuleId));
  const filesOf = (test) => {
    const c = chunkOf(test);
    const entry = Object.values(bundle).find((x) => x.isEntry);
    const seen = new Set([entry?.fileName, ...(entry?.imports || [])]);
    const out = [];
    const walk = (f) => {
      if (!f || seen.has(f)) return;
      seen.add(f);
      out.push(f, ...(bundle[f]?.viteMetadata?.importedCss || []));
      bundle[f]?.imports?.forEach(walk);
    };
    walk(c?.fileName);
    return out;
  };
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
    generateBundle(_, b) {
      bundle = b;
    },
    async closeBundle() {
      if (!build) return;
      // 페이지를 그리는 코드를 빌드하는 자리에서 그대로 부른다(브라우저의 location만 흉내)
      globalThis.location ??= new URL(SITE);
      const runner = { root: ROOT, configFile: false, logLevel: 'error', plugins: [contentSplit(ROOT)] };
      const { module: pre } = await runnerImport('/src/pages/prerender.js', runner);
      const font = Object.keys(bundle).find((f) => /kyh-sans-core.*\.woff2$/.test(f));
      // 미리 받은 본문 글꼴을 스타일보다 먼저 쓸 준비까지 해 둔다 — 스타일이 글꼴을 부르면 첫 그림이 대체 글꼴로 나갔다가 바뀌며 버튼 줄이 옮겨졌다
      const file = (re) => {
        const f = Object.keys(bundle).find((x) => re.test(x));
        if (!f) throw new Error(`[page-meta] 글꼴 ${re} 를 찾지 못했습니다`);
        return f;
      };
      const first = [
        ['KYH Sans', font, '400 900'],
        ['Space Grotesk Variable', file(/space-grotesk-latin-wght-normal.*\.woff2$/), '300 700'],
        ['JetBrains Mono', file(/jetbrains-mono-latin-400-normal.*\.woff2$/), '400'],
        ['JetBrains Mono', file(/jetbrains-mono-latin-600-normal.*\.woff2$/), '600'],
      ];
      const fontNow = `<script>${JSON.stringify(first)}.forEach(([n,u,weight])=>{const f=new FontFace(n,'url(/'+u+')',{weight});document.fonts.add(f);f.load().catch(()=>document.fonts.delete(f))})</script>`;
      const base = once(preload(readFileSync(resolve(outDir, 'index.html'), 'utf8'), [font]), '</head>', `${fontNow}\n  </head>`); // 스타일시트 뒤 — 앞에 두면 작은 글꼴이 본문 글꼴과 회선을 나눠 써 본문이 늦어진다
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
      let bytes = 0;
      for (const pg of [...pages, ...slides]) {
        const file = resolve(outDir, `.${pg.path}.html`);
        mkdirSync(dirname(file), { recursive: true });
        let html = withMeta(base, pg);
        const [, id, deck] = pg.path.match(/^\/works\/([\w-]+)(\/slides)?$/) || [];
        const name = pg.path.slice(1);
        const detail = id && filesOf((m) => m.endsWith(`virtual:detail/${id}`));
        if (deck) html = preload(asPage(html, '', '<p class="page-wait">발표 슬라이드를 여는 중</p>'), [...filesOf((m) => m.endsWith('/pages/slides.js')), ...detail]);
        else if (name === 'glossary') html = preload(asPage(html, '', '<p class="page-wait">용어집을 여는 중</p>'), [...filesOf((m) => m.endsWith('/pages/glossary.js')), ...filesOf((m) => m.endsWith('/data/glossary.json'))]);
        else if (pre.pages[pg.path]) {
          const r = pre.pages[pg.path];
          bytes += r.html.length;
          html = asPage(html, r.key, r.html);
          if (id) html = preload(html, detail);
        }
        writeFileSync(file, html);
      }
      // 필름 주소(/ · /about): 부팅 화면의 순서 · 바로 보기 줄을 채우고, 3D 묶음을 첫 스크립트와 나란히 받게 한다
      const film = filesOf((m) => m.endsWith('/src/film.js'));
      for (const f of ['index.html', 'about.html']) {
        let html = readFileSync(resolve(outDir, f), 'utf8');
        html = html.replace(/(<ol class="boot-agenda"[^>]*>)(<\/ol>)/, (m, a, b) => a + pre.boot.agenda + b).replace(/(<nav class="boot-links"[^>]*>)(<\/nav>)/, (m, a, b) => a + pre.boot.links + b);
        writeFileSync(resolve(outDir, f), preload(html, f === 'index.html' ? [font, ...film] : film));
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
      this.info?.(`page meta: ${pages.length} pages + ${slides.length} slide decks + sitemap.xml · robots.txt · 미리 쓴 본문 ${Math.round(bytes / 1024)} KB`);
    },
  };
}

export default defineConfig({
  plugins: [contentSplit(ROOT), pageMeta()],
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
