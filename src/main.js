import '@fontsource-variable/space-grotesk';
import '@fontsource/jetbrains-mono/400.css';
import '@fontsource/jetbrains-mono/600.css';
import './styles/fonts.css';
import 'virtual:font-fallback'; // 글꼴에 빠진 글자가 있을 때만 원본 Pretendard 조각(scripts/vite-content.js)
import './styles/main.css';
import './styles/pages.css';
import './styles/premium.css';
import './styles/skills.css';
import './styles/about.css';
import './styles/perf.css';
import './styles/clarity.css';
import './styles/brief.css';
// 필름 장면의 옷(beats.css · guide.css)은 film.js와, slides.css · glossary.css는 그 화면 모듈과 함께 받는다

import { bindCardFx } from './ui/cards.js';
import { createLightbox } from './ui/lightbox.js';
import { createSite } from './pages/site.js';
import { bootAgenda, bootLinks } from './pages/boot.js';
import { onResize } from './core/schedule.js';

// 처음 묶음은 페이지(프로젝트 · 수상 · 이력서 …)를 여는 데 필요한 것만. 3D 필름(film.js + three)은 필름 주소에서,
// 또는 페이지에서 필름으로 갈 때 받는다
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
const $ = (id) => document.getElementById(id);

// 세로 태블릿: 휴대폰 배치(세로 1100px까지 같은 배치)를 화면에 맞게 키운다 — 폭 600px · 높이 860px를 기준으로 최대 1.7배.
// 휴대폰 · 가로 화면 · 데스크톱은 1(main.css의 zoom: var(--tz)). 다른 resize 처리보다 먼저 맞춘다
function fitZoom() {
  const w = innerWidth;
  const h = innerHeight;
  const tz = w >= 600 && w <= 1100 && h > w ? Math.min(1.7, Math.max(1, Math.min(w / 600, h / 860))) : 1;
  if (tz > 1.01) document.documentElement.style.setProperty('--tz', tz.toFixed(3));
  else document.documentElement.style.removeProperty('--tz');
}
fitZoom();
// 창 크기 처리는 모두 core/schedule.js의 한 줄(그림마다 한 번)로 — 이것이 맨 먼저 등록된다
onResize(fitZoom);
bindCardFx({ reducedMotion: reduced });

const lightbox = createLightbox();

// ── 3D 필름 ─────────────────────────────────────────────
let film = null;
let loading = null;
let early = false; // 필름이 준비되기 전에 시작을 눌렀다
const loadFilm = () =>
  (loading ??= import('./film.js').then(
    (m) => (film = m.createFilm({ site, lightbox, reduced, covered: site.open || site.initial.name !== 'film', early })),
    (e) => {
      loading = null;
      throw e;
    }
  ));

const site = createSite({
  lightbox,
  reducedMotion: reduced,
  onPop: () => film?.pop(), // 목차가 열려 있으면 뒤로 가기는 목차만 닫는다
  onOpen: () => (film ? film.cover() : ($('boot').hidden = true)),
  // 페이지 → 필름: 커튼이 내려와 있는 동안 기다릴 것(받기 · 3D 무대 만들기). 이미 준비돼 있으면 null.
  // 받지 못하면(연결 끊김 · 새 배포로 조각 이름이 바뀜) 필름 주소를 새로 연다
  prepareFilm: () => (film ? film.prepare() : loadFilm().then((f) => f.prepare(), () => (location.href = '/'))),
  onClose: (route) => film?.uncover(route),
});

// 필름이 아직 없을 때의 키: 크게 보기 창 · 페이지(필름이 있으면 ui/input.js가 받아 넘긴다)
addEventListener('keydown', (e) => {
  if (film || e.altKey || e.ctrlKey || e.metaKey) return;
  lightbox.key(e) || site.key(e);
});

if (site.initial.name === 'film') {
  // 부팅 화면의 순서 · 바로 보기 줄은 빌드할 때 채워 둔다(vite.config.js) — 개발 서버에서만 여기서
  if (!$('boot-agenda').children.length) {
    $('boot-agenda').innerHTML = bootAgenda();
    $('boot-links').innerHTML = bootLinks();
  }
  // 필름을 받는 사이에 누른 시작은 버리지 않는다
  $('enter-sound').addEventListener(
    'click',
    () => {
      if (film) return;
      early = true;
      $('boot-state').textContent = '준비되는 대로 시작합니다';
    },
    { once: true }
  );
  // 첫 화면(이름 · 순서)을 먼저 그리고 나서 3D를 만든다 — 3D 코드가 글꼴보다 일찍 오면 무대를 만드는 1 – 2초 동안 빈 화면이었다.
  // 받기는 이미 함께 시작했다(modulepreload). 글꼴이 늦거나 뒤에 숨은 탭이면 더 기다리지 않는다
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  const drawn = new Promise((r) => {
    if (!window.PerformanceObserver?.supportedEntryTypes?.includes('paint')) return requestAnimationFrame(() => setTimeout(r));
    new PerformanceObserver((l) => l.getEntriesByName('first-contentful-paint').length && r()).observe({ type: 'paint', buffered: true });
  });
  Promise.race([drawn, wait(800)])
    .then(loadFilm)
    .then(
      (f) => f.open(),
      () => ($('boot-state').textContent = '불러오지 못했습니다 — 새로 고침해 주세요')
    );
} else {
  $('boot').hidden = true;
  site.start(site.initial);
  // 필름으로 가려는 손짓(닫기 · 메인 링크)이 보이면 미리 받아 둔다
  const intent = (e) => {
    if (loading || !e.target.closest?.('#page [data-close], #page a[href="/"]')) return;
    import('./film.js').catch(() => {});
  };
  document.addEventListener('pointerover', intent, { passive: true });
  document.addEventListener('focusin', intent);
}
