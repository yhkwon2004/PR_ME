// 수상 기록과 상장 — awards.json은 상장 이미지를 직접 읽어 대회명·등급·수여자를 옮기고 프로젝트와 맞춘 결과다.
// 상장 원본: yhkwon2004/portfoli의 수상 기록(날짜별 상장 스캔).
import raw from './awards.json';
import { byId } from './projects.js';

const src = (f) => (f.startsWith('/') ? f : `/${f}`);
const thumb = (f) => src(f).replace(/\.webp$/, '.thumb.webp');
const variant = (f, v) => src(f).replace(/\.webp$/, `.${v}.webp`);

// 1 대상 · 2 최우수상 · 금상 · 3 우수상 · 4 장려상 · 5 그 밖의 수상(순위·입선 등)
export function tierOf(text = '') {
  if (/대상/.test(text)) return 1;
  if (/최우수|금상/.test(text)) return 2;
  if (/우수상/.test(text)) return 3;
  if (/장려/.test(text)) return 4;
  return 5;
}
export const TIER_LABEL = ['', '대상', '최우수상', '우수상', '장려상', '수상'];
// 등급별로 셀 때의 이름 — 2등급에는 최우수상과 금상이 함께 있다
export const TIER_GROUP = ['', '대상', '최우수 · 금상', '우수상', '장려상', '수상'];
export const TIER_KEY = ['', 'grand', 'gold', 'silver', 'bronze', 'merit'];

export const AWARDS = raw
  .map((a) => {
    const project = a.project ? byId(a.project) || null : null;
    const photo = a.photo && project ? project.images.find((im) => im.file === a.photo) || null : null;
    return {
      ...a,
      year: a.date.slice(0, 4),
      tier: tierOf(a.grade),
      // 상장 크기별 파일: sm 240 · thumb 480 · md 720 · 원본 1132(라이트박스)
      certs: (a.certs || []).map((f) => ({ src: src(f), sm: variant(f, 'sm'), thumb: thumb(f), md: variant(f, 'md'), w: 1132, h: 1600 })),
      project,
      photo,
    };
  })
  .sort((a, b) => b.date.localeCompare(a.date) || a.tier - b.tier);

export const awardsOf = (id) => AWARDS.filter((a) => a.project?.id === id);

// 카드 배지: 프로젝트 수상 문구 중 가장 높은 등급
export function bestOf(p) {
  if (!p.awards.length) return null;
  const tier = Math.min(...p.awards.map(tierOf));
  return { tier, label: TIER_LABEL[tier], key: TIER_KEY[tier], count: p.awards.length };
}

// 필름 속 수상 릴: 대표 상장만 — 대상(1등급)을 받은 프로젝트의 상장(없으면 시상 사진), 최신 순.
// 나머지 수상은 수상 아카이브(/awards)에서 모두 본다.
// 같은 날 같은 프로젝트가 받은 같은 등급의 상(예: 도지사상 + 기관장상)은 한 카드에 상장을 겹친다.
export const AWARD_REEL = (() => {
  const merged = new Map();
  AWARDS.filter((a) => a.project && a.tier === 1).forEach((a) => {
    const k = `${a.project.id}|${a.date}|${a.tier}`;
    const m = merged.get(k);
    if (!m) merged.set(k, { ...a, certs: [...a.certs] });
    else {
      m.certs.push(...a.certs);
      m.issuer = [m.issuer, a.issuer].filter(Boolean).join(' · ');
    }
  });
  return [...merged.values()].sort((a, b) => a.tier - b.tier || b.date.localeCompare(a.date));
})();
