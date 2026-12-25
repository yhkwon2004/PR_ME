import gsap from 'gsap';
import { projects, byId, CATEGORIES, categoryOf, FEATURED, ALIAS, detailReady, loadDetail } from '../data/projects.js';
import { profile, PILLARS } from '../content.js';
import { ORGS, WALL, ORG_INDEX, orgsOf, awardOrgs } from '../data/orgs.js';
import { AWARDS, awardsOf, bestOf, TIER_GROUP, TIER_KEY } from '../data/awards.js';
import { HISTORY, HISTORY_YEARS, historyItem } from '../data/history.js';
import { PRESS, STORIES, OUTLETS, storiesOf } from '../data/press.js';
import { DOMAIN_SKILLS, SKILLS, CERTS, SKILL_COUNT } from '../data/skills.js';
import { algoBox, eqsHtml, codePanel, runPanel, numbered, algoNote } from '../ui/algo.js';
import { demoHtml, bindDemos } from '../ui/demo.js';
import { bindToc } from '../ui/toc.js';
import { algosOf } from '../data/algos.js';
import { GLOSSARY_COUNT, termsOf, glossaryReady, glossaryData, loadGlossary } from '../data/glossary.js';
import { onResize } from '../core/schedule.js';
import { overlaySettled } from '../ui/overlay.js';
// 발표 슬라이드(slides.js + slides.css)는 그 주소에 들어설 때 받는다 — 필름 첫 화면의 짐을 늘리지 않게(apply가 기다린다)
let slidesMod = null;
const loadSlides = () => (slidesMod ? Promise.resolve(slidesMod) : import('./slides.js').then((m) => (slidesMod = m)));
// 용어집(/glossary): 화면 모듈(glossary.js · glossary.css)과 본문 데이터(glossary.json)는 그 주소에 들어설 때만 받는다
let glMod = null;
const loadGlossaryPage = () => (glMod ? Promise.resolve(glMod) : import('./glossary.js').then((m) => (glMod = m)));
const warmGlossary = () => Promise.all([loadGlossaryPage(), loadGlossary()]);

export const esc = (s = '') => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
export const pad = (n) => String(n).padStart(2, '0');
// 가운뎃점 · 줄표가 줄 맨 앞에 서지 않게: 앞 낱말과 붙는 공백(NBSP)으로 묶는다 — 줄은 점 · 줄표 뒤에서만 바뀐다.
// 띄어 쓰지 않은 점('앞·뒷면')도 점 앞에서는 줄이 바뀌지 않게 이음표(WORD JOINER)를 둔다
// 하이픈으로 이은 영문 낱말(End-to-End · IDEA-GO-ROUND)도 하이픈 뒤에서 줄이 바뀌지 않게 이음표를 둔다
export const sep = (s = '') =>
  esc(s)
    .replace(/(\S)·/g, '$1&#8288;·')
    .replace(/([A-Za-z0-9])-(?=[A-Za-z0-9])/g, '$1-&#8288;')
    .replace(/ ([·—–→]) /g, '&nbsp;$1 ');
// 기술 노트 글(상세 TECH NOTES · 슬라이드 기술 노트 장)만: sep()에 더해 닫는 괄호 · %와 뒤따르는 조사('빠름(+1)으로' · '97.3%였습니다')를
// 떼지 않고(이음표), 수의 범위(18–40)와 수 · 단위(52 s · 500 mL)도 한 덩어리로 — 그림 설명처럼 다른 장과 함께 쓰는 글에는 쓰지 않는다
export const tsep = (s = '') =>
  sep(s)
    .replace(/([)%])(?=[가-힣])/g, '$1&#8288;')
    .replace(/(\d)–(\d)/g, '$1–&#8288;$2')
    .replace(/(\d) (mL|ms|s|m|g|px|KB|Hz)(?![A-Za-z])/g, '$1&nbsp;$2');
// 하이픈으로 이은 영문 낱말(End-to-End · IDEA-GO-ROUND · Do-Dream)을 한 덩어리(.nw)로 — 이미 esc()한 본문 글에만(속성 값에는 쓰지 않는다)
export const hy = (h = '') => h.replace(/[A-Za-z0-9]+(?:-[A-Za-z0-9]+)+/g, '<span class="nw">$&</span>');
// 한 줄 소개 끝의 '… 스마트팜 + 앱': '+ 앱'이 마지막 줄에 홀로 서지 않게 앞 낱말과 묶는다 — 짧은 끝 낱말('… 업사이클 상자')도 앞 낱말과
export const tieEnd = (s = '') =>
  esc(s)
    .replace(/ \+ (\S+)$/, '&nbsp;+&nbsp;$1')
    .replace(/ (\S{1,6})$/, '&nbsp;$1');
// 말로 하는 긴 글(기승전결의 막 한 줄 · 발표 노트 · 맺음말): 한 글자 낱말('네 다리로'의 '네', '학습 중 난')은 뒤 낱말과 묶어
// 줄 끝에 홀로 남지 않게 — 끝 낱말은 tieEnd처럼 앞 낱말과
const tieWords = (s = '') => tieEnd(s).replace(/(^|\s)([가-힣])\s(?=\S)/g, '$1$2&nbsp;').replace(/(&nbsp;[가-힣])\s(?=\S)/g, '$1&nbsp;');
// 팀 구성 글(참여 인원): '개발 4(…)' · '한별 외 2명'은 한 덩어리로(줄이 그 사이에서 바뀌지 않게), 내 이름은 밝게(.me) — 누가 참여했는지 한눈에
export const teamHtml = (t = '') =>
  sep(t)
    .replace(/([가-힣A-Za-z]+) (\d+)(?=\()/g, '$1&nbsp;$2')
    .replace(/ 외 (\d+명)/g, '&nbsp;외&nbsp;$1')
    .replace(new RegExp(profile.name, 'g'), `<b class="me">${profile.name}</b>`);
// 필름 덱의 작은 이름표(분류 · 매체 · 수여 기관): 한국어가 든 것만 .is-ko — 본문 글꼴로(clarity.css). 영문 꼬리표는 고정폭 그대로
export const koCls = (s = '') => (/[가-힣]/.test(s) ? ' is-ko' : '');
// 대문자 낱말 둘로 된 이름(INFU RETRO)은 그 사이에서 줄이 바뀌지 않게
export const caps = (h = '') => h.replace(/\b([A-Z]{2,}) ([A-Z]{2,})\b/g, '$1&nbsp;$2');
// 페이지 머리줄: 영문 꼬리표는 고정폭(넓은 자간), 한국어는 본문 글꼴로(clarity.css) — 넓은 자간 고정폭 한국어는 글자가 낱낱이 흩어져 보인다
export const kicker = (text) => {
  const [en, ...ko] = String(text).split(' — ');
  return `<p class="pg-kicker">${esc(en)}${ko.length ? `&nbsp;— <span class="pk-ko">${sep(ko.join(' — '))}</span>` : ''}</p>`;
};
// 주소의 # — 잘못 인코딩된 #(%ZZ 같은)는 그대로 쓴다(덱 · 페이지가 멈추지 않게). 첫 글자(# · /)는 떼고 푼다
const hashOf = (h) => {
  try {
    return decodeURIComponent(h.slice(1));
  } catch {
    return h.slice(1);
  }
};
const isExternal = (url) => /^https?:\/\//.test(url) || url.startsWith('mailto:');

// 한 줄 알림(복사 · 공유 결과) — 화면 아래 가운데에 잠깐
let flashEl = null;
let flashT = 0;
export function flash(text) {
  if (!flashEl) {
    flashEl = document.createElement('p');
    flashEl.className = 'pg-flash';
    flashEl.setAttribute('role', 'status');
    document.body.appendChild(flashEl);
  }
  flashEl.textContent = text;
  flashEl.classList.add('is-on');
  clearTimeout(flashT);
  flashT = setTimeout(() => flashEl.classList.remove('is-on'), 2400);
}
export async function copyText(v) {
  try {
    await navigator.clipboard.writeText(v);
    return true;
  } catch {
    // 권한이 없거나 보안 연결이 아니면 예전 방식으로
  }
  const ta = document.createElement('textarea');
  ta.value = v;
  ta.setAttribute('readonly', '');
  ta.style.cssText = 'position:fixed;top:0;left:0;opacity:0';
  document.body.appendChild(ta);
  ta.select();
  let ok = false;
  try {
    ok = document.execCommand('copy');
  } catch {
    ok = false;
  }
  ta.remove();
  return ok;
}
// 링크 공유: 휴대폰은 기기의 공유 창(카카오톡 · 메시지 등), 그 밖에는 주소를 복사한다
async function shareLink({ title, text, url }) {
  if (navigator.share && matchMedia('(pointer: coarse)').matches) {
    try {
      await navigator.share({ title, text, url });
      return;
    } catch (e) {
      if (e?.name === 'AbortError') return;
    }
  }
  flash((await copyText(url)) ? '링크를 복사했어요' : `복사하지 못했어요 — ${url}`);
}

function youtubeId(url) {
  try {
    const u = new URL(url);
    const id = u.hostname === 'youtu.be' ? u.pathname.slice(1) : u.searchParams.get('v') || u.pathname.split('/').filter(Boolean).pop();
    return /^[\w-]{11}$/.test(id || '') ? id : null;
  } catch {
    return null;
  }
}

// 화면 캡처·문서·도표나 해상도가 낮은 사진은 잘라 쓰지 않고 흐린 배경 위에 전체를 보여 준다
const fitsCover = (im) => (im.kind || 'photo') === 'photo' && (im.w || 0) >= 1200;
function media(im, opts = {}) {
  if (!im) return '';
  if (fitsCover(im) || (opts.allowSmall && (im.kind || 'photo') === 'photo')) return img(im, opts);
  return `<img class="blur-fill" src="${esc(im.thumb)}" alt="" aria-hidden="true" loading="lazy" decoding="async" />${img(im, { ...opts, cls: `${opts.cls || ''} is-contain` })}`;
}

// 이미지가 없는 프로젝트를 위한 활자 표지
function typeCover(p, cls = '') {
  const c = categoryOf(p.category);
  return `<div class="type-cover ${cls}" data-cat="${esc(p.category)}" aria-hidden="true">
    <span class="tc-cat">${esc(c.label)}</span>
    <b>${esc(p.titleEn || p.title)}</b>
    <span class="tc-year">${esc(p.year || '')}</span>
  </div>`;
}

function img(im, { cls = '', eager = false, full = false, sizes = '' } = {}) {
  if (!im) return '';
  // 벡터 그림은 한 장이면 어느 크기에서나 또렷하다
  if (/\.svg$/.test(im.src)) return `<img class="${cls}" data-kind="${esc(im.kind || 'photo')}" src="${esc(im.src)}" alt="${esc(im.caption)}" width="${im.w || ''}" height="${im.h || ''}" ${eager ? 'fetchpriority="high"' : 'loading="lazy"'} decoding="async" />`;
  const w = im.w || 1600;
  const tw = im.w && im.h ? Math.round(im.w * Math.min(1, 720 / Math.max(im.w, im.h))) : 720;
  const set = `${tw < w ? `${esc(im.thumb)} ${tw}w, ` : ''}${esc(im.src)} ${w}w`;
  return `<img class="${cls}" data-kind="${esc(im.kind || 'photo')}" src="${esc(full ? im.src : im.thumb)}" ${full ? '' : `srcset="${set}" sizes="${sizes || '(max-width: 820px) 100vw, 50vw'}"`} alt="${esc(im.caption)}" width="${im.w || ''}" height="${im.h || ''}" ${eager ? 'fetchpriority="high"' : 'loading="lazy"'} decoding="async" />`;
}

export const LAUREL = `<svg class="laurel" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20.5c-4.2-1.2-7-4.8-7-9 0-1.9.5-3.6 1.3-5.1M12 20.5c4.2-1.2 7-4.8 7-9 0-1.9-.5-3.6-1.3-5.1" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/><path d="M5.4 8.6c1.5 0 2.6.9 2.9 2.4-1.5 0-2.6-.9-2.9-2.4zm-.6 3.8c1.5-.3 2.8.4 3.4 1.8-1.5.3-2.8-.4-3.4-1.8zm1.4 3.5c1.4-.5 2.8-.1 3.7 1.1-1.4.5-2.8.1-3.7-1.1zM18.6 8.6c-1.5 0-2.6.9-2.9 2.4 1.5 0 2.6-.9 2.9-2.4zm.6 3.8c-1.5-.3-2.8.4-3.4 1.8 1.5.3 2.8-.4 3.4-1.8zm-1.4 3.5c-1.4-.5-2.8-.1-3.7 1.1 1.4.5 2.8.1 3.7-1.1z" fill="currentColor"/></svg>`;

// 수상 배지: 가장 높은 등급(+ 나머지 수상 수)
function awardBadge(p) {
  const b = bestOf(p);
  if (!b) return '';
  return `<span class="card-award" data-tier="${b.key}">${LAUREL}<b>${esc(b.label)}</b>${b.count > 1 ? `<small>외 ${b.count - 1}</small>` : ''}</span>`;
}

// 프로젝트 타일 — 사진 위에 글을 얹은 시네마 플레이트(필름 릴 · 아카이브 공통)
// 릴 카드 폭(premium.css의 --card-h × 0.78, 가로 휴대폰 × 1.5)에 맞춘 sizes
const REEL_SIZES = '(max-height: 500px) and (orientation: landscape) 190px, (max-width: 820px) 210px, 290px';
// 덱 카드는 세로(폭:높이 0.78)라 가로 사진을 꽉 채우면(cover) 카드 폭보다 그만큼 넓게 그려진다 — sizes도 그만큼 키워
// 고해상도 화면(레티나 · 휴대폰)에서 작은 사진(720px)을 늘려 흐려지지 않게. box: 사진 칸의 폭:높이 · part: 사진 칸 폭 / 카드 폭
const coverSizes = (im, box = 0.78, part = 1) => {
  const k = part * (im?.w && im?.h ? Math.max(1, im.w / im.h / box) : 1);
  // 크기 값만(조건 안의 500px · 820px는 그대로)
  return REEL_SIZES.replace(/(^|\) |, )(\d+)px/g, (m, pre, n) => `${pre}${Math.round(n * k)}px`);
};
// 덱에서 통째로 보이는(contain) 도면 · 렌더 · 문서는 카드 폭 그대로
const DECK_WHOLE = new Set(['diagram', 'render', 'document']);
const reelSizes = (im) => (im && !fitsCover(im) && DECK_WHOLE.has(im.kind) ? REEL_SIZES : coverSizes(im));
// 휴대폰(화소 밀도 3)은 2배 밀도면 충분하다 — 50vw 대신 33vw로 적어 한 단계 작은 사진을 받는다
const GRID_SIZES = '(max-width: 599px) 33vw, (max-width: 1180px) 33vw, (min-width: 1600px) 20vw, 25vw';
export function projectCard(p, i, { cls = 'card' } = {}) {
  const c = categoryOf(p.category);
  const label = `${p.title}${p.awards.length ? ` — 수상 ${p.awards.length}건` : ''}`;
  // 가로 설명 그림이 대표인 프로젝트는 세로 카드 그림(p.card)이 따로 있다 — 두 칸짜리 대표작 타일은 가로 그림(p.cardWide, 없으면 대표 그림)
  const im = (p.wide && cls !== 'r-card' ? p.cardWide : p.card) || p.cover;
  return `<a class="${cls}" href="${p.path}" data-link data-cat="${esc(p.category)}" aria-label="${esc(label)}">
    <figure class="card-media">
      ${im ? media(im, { sizes: cls === 'r-card' ? reelSizes(im) : p.wide ? GRID_SIZES.replace(/(\d+)vw/g, (m, n) => `${n * 2}vw`) : GRID_SIZES, allowSmall: true }) : typeCover(p)}
      <span class="card-shade" aria-hidden="true"></span>
      <span class="card-glare" aria-hidden="true"></span>
      <span class="card-top"><span class="card-no">${pad(i + 1)}</span><span class="card-cat">${esc(c.label)}</span></span>
      ${awardBadge(p)}
      <figcaption class="card-cap">
        ${p.year ? `<span class="card-meta">${esc(p.year)}</span>` : ''}
        <h3 class="card-title">${sep(p.title)}</h3>
        <span class="card-line">${esc(p.oneLiner)}</span>
      </figcaption>
      <span class="card-open" aria-hidden="true">↗</span>
    </figure>
  </a>`;
}

// 기관 표기: 공식 로고(흰색 단색, 면적을 맞춘 높이) 또는 활자.
// 정부 상징처럼 여러 기관이 함께 쓰는 상징은 기관 이름을 곁에 적는다(lockup)
export function orgMark(o, { decorative = false } = {}) {
  if (o.logo) {
    const h = Math.max(16, Math.min(44, Math.sqrt(2400 / o.r)));
    const im = `<img class="org-logo" src="/media/orgs/${o.logo}.webp" alt="${decorative || o.lockup ? '' : esc(o.name)}" style="--lh:${h.toFixed(1)}" loading="lazy" decoding="async" />`;
    // 이름이 곁에 따로 적히는 자리(decorative)에서는 상징만
    return o.lockup && !decorative ? `<span class="org-lockup" role="img" aria-label="${esc(o.name)}">${im}<b>${esc(o.name)}</b></span>` : im;
  }
  return `<span class="org-word"${decorative ? ' aria-hidden="true"' : ` role="img" aria-label="${esc(o.name)}"`}><b>${esc(o.mark)}</b><small>${sep(o.en)}</small></span>`;
}

// 기관 × 프로젝트: 기관마다 로고 아래에 함께한 프로젝트와 받은 상 수를 붙인다
// compact: 아카이브 · 스킬에서는 로고 · 이름 · 수상 수만(프로젝트 칩은 수상 페이지에) — 같은 벽이 페이지마다 길게 반복되지 않게
function withWall({ compact = false } = {}) {
  const tile = (k) => {
    const o = ORGS[k];
    const { projects: list, awards } = ORG_INDEX[k];
    const seen = new Set();
    const chips = compact
      ? ''
      : list
      .filter(({ id }) => byId(id) && !seen.has(id) && seen.add(id))
      .map(({ id, rel }) => {
        const p = byId(id);
        return `<li><a href="${p.path}" data-link data-cat="${esc(p.category)}" title="${esc(rel)}">${sep(p.title)}</a></li>`;
      })
      .join('');
    // 정부 상징(lockup)은 타일 아래에 이름이 바로 적히므로 상징만 — 이름을 곁에 또 적으면 좁은 타일을 넘어 잘렸다
    const logo = orgMark(o, { decorative: !!o.lockup });
    const mark = o.url
      ? `<a class="ow-mark" href="${esc(o.url)}" target="_blank" rel="noopener"${o.lockup ? ` aria-label="${esc(o.name)}"` : ''}>${logo}</a>`
      : `<span class="ow-mark">${logo}</span>`;
    return `<li class="ow${o.logo ? '' : ' is-text'}${chips ? '' : ' is-solo'}">
      ${mark}
      <p class="ow-name">${esc(o.name)}${awards ? `<span class="ow-aw">수상 ${awards}</span>` : ''}</p>
      ${chips ? `<ul class="ow-proj" aria-label="${esc(o.name)}와 함께한 프로젝트">${chips}</ul>` : ''}
    </li>`;
  };
  return `<section class="with-wall reveal" aria-label="${compact ? '함께한 기관' : '함께한 기관과 프로젝트'}">
    ${kicker(`WITH — 학교 · 협업 기관 · 상을 준 곳${compact ? '' : ' × 프로젝트'}`)}
    <h2 class="ww-title">함께한 기관<sup>${pad(WALL.length)}</sup></h2>
    <ul class="wall${compact ? ' is-compact' : ''}">${WALL.map(tile).join('')}</ul>
    <p class="wall-note">로고는 기관 원본 파일 또는 상장에 인쇄된 로고를 흰색 단색으로만 바꾼 것입니다. 학업 · 수상 · 협업 이력을 밝히는 표기이며 후원이나 보증을 뜻하지&nbsp;않습니다.</p>
  </section>`;
}

const certCaption = (a) => [`${a.grade} — ${a.contest}`, a.issuer, a.date.replace(/-/g, '.')].filter(Boolean).join(' · ');
// 수여자 · 상 이름 — 상 이름이 수여자 직함을 되풀이하면 빼고, 줄이 '·'로 시작하지 않게 조각마다 묶는다
const issuerLine = (a) => {
  const who = (a.issuer || '').split(' · ').filter(Boolean);
  const norm = (x) => x.replace(/\s/g, '');
  const prize = (a.prize || '').split(' · ').filter((x) => x && !who.some((w) => norm(w).endsWith(norm(x).replace(/(상|표창)$/, ''))));
  const parts = [...who, ...prize];
  // 구분점은 앞 조각 끝에 붙여, 줄이 바뀌어도 새 줄이 '·'로 시작하지 않게
  return parts.map((x, k) => `<span class="nw">${esc(x)}${k < parts.length - 1 ? '&nbsp;·' : ''}</span>`).join(' ');
};
// 상장(없으면 시상 사진)을 라이트박스 목록으로
function awardMedia(list) {
  const out = [];
  list.forEach((a) => {
    a.at = out.length;
    a.certs.forEach((c) => out.push({ type: 'image', src: c.src, caption: certCaption(a) }));
    if (!a.certs.length && a.photo) out.push({ type: 'image', src: a.photo.src, caption: certCaption(a) });
  });
  return out;
}

// 상장 한 장: 종이처럼 — 여러 장이면 뒤에 겹쳐 보인다
function certSheet(a, { sizes = '220px' } = {}) {
  if (a.certs.length)
    return `<span class="sheet${a.certs.length > 1 ? ' is-stack' : ''}"><img src="${esc(a.certs[0].thumb)}" srcset="${esc(a.certs[0].sm)} 240w, ${esc(a.certs[0].thumb)} 480w, ${esc(a.certs[0].md)} 720w, ${esc(a.certs[0].src)} 1132w" sizes="${sizes}" alt="${esc(a.contest)} 상장" width="1132" height="1600" loading="lazy" decoding="async" /></span>`;
  if (a.photo) return `<span class="sheet is-photo"><img class="ph-bg" src="${esc(a.photo.thumb)}" alt="" aria-hidden="true" loading="lazy" decoding="async" />${img(a.photo, { sizes })}</span>`;
  return `<span class="sheet is-blank" aria-hidden="true">${LAUREL}<b>${esc(a.grade)}</b><small>${esc(a.date.slice(0, 4))}</small></span>`;
}

// 상을 준 · 함께 연 기관의 로고(로고가 있는 곳만, 이름은 위 수여자 줄에 있다)
function awardOrgLogos(a) {
  const list = awardOrgs(a).map((k) => ORGS[k]).filter((o) => o.logo);
  return list.length ? `<ul class="aw-orgs" aria-label="수여 · 주최 기관">${list.map((o) => `<li title="${esc(o.name)}">${orgMark(o)}</li>`).join('')}</ul>` : '';
}

// 수상 타일(아카이브): 상장 + 이어진 프로젝트
function awardTile(a) {
  const p = a.project;
  return `<li class="aw-cell" data-g="${TIER_KEY[a.tier]}"${p ? ' data-p' : ''}>
    <article class="aw-card" data-tier="${TIER_KEY[a.tier]}">
      ${a.certs.length || a.photo ? `<button type="button" class="aw-sheet" data-cert="${a.at}" data-n="${a.certs.length || 1}" aria-label="${esc(a.contest)} ${a.certs.length ? '상장' : '사진'} 크게 보기">${certSheet(a, { sizes: '(max-width: 599px) 44vw, 240px' })}<span class="card-glare" aria-hidden="true"></span></button>` : `<div class="aw-sheet">${certSheet(a)}</div>`}
      <div class="aw-info">
        <p class="aw-top"><span class="aw-grade">${LAUREL}${esc(a.grade)}</span><time datetime="${esc(a.date)}">${esc(a.date.replace(/-/g, '.'))}</time></p>
        <h3 class="aw-contest">${hy(esc(a.contest))}</h3>
        ${a.issuer || a.prize ? `<p class="aw-issuer">${issuerLine(a)}</p>` : ''}
        ${awardOrgLogos(a)}
        ${
          p
            ? `<a class="aw-proj" href="${p.path}" data-link data-cat="${esc(p.category)}">${p.cover ? `<span class="aw-proj-img">${img(p.cover, { sizes: '64px' })}</span>` : `<span class="aw-proj-img is-type" aria-hidden="true">${esc(categoryOf(p.category).label.slice(0, 2).toUpperCase())}</span>`}<span class="aw-proj-t"><small>PROJECT</small><b>${esc(p.title).replace(/ · /g, '&nbsp;· ')}</b></span><i aria-hidden="true">↗</i></a>`
            : ''
        }
      </div>
    </article>
  </li>`;
}

// ── 필름 카드 덱의 설명 줄(가운데 카드가 바뀔 때마다 덱 아래에서 바뀐다) ──
// 덱 설명 줄의 기관 로고(로고가 있는 곳만, 많아야 셋)
const diOrgs = (list) => {
  const logos = list.filter((o) => o.logo).slice(0, 3);
  return logos.length ? `<span class="di-orgs">${logos.map((o) => `<img src="/media/orgs/${o.logo}.webp" alt="${esc(o.name)}" title="${esc(o.name)}" style="--r:${o.r}" loading="lazy" decoding="async" />`).join('')}</span>` : '';
};
// arc: 기승전결이 있는 덱의 이 카드 — { act: '기', name: '몸과 목소리', j: 막 번호, first: 그 막의 첫 카드, line: 막의 한 줄, note: 발표 노트 }.
// 막 칩은 분류 앞에, 막의 한 줄은 그 막의 첫 카드에만(넓은 화면은 칩 + 막의 한 줄이 분류 줄을 대신한다 — 연도는 뒤 배경의 큰 글자 · 노트에),
// 발표 노트는 한 줄 소개 자리에(좁은 휴대폰은 한 줄 소개 · '노트' 단추 — clarity.css)
// 모든 프로젝트 카드에 그 프로젝트의 발표 슬라이드(/works/<id>/slides)로 가는 작은 단추
export function deckInfo(p, { arc = null } = {}) {
  const c = categoryOf(p.category);
  const b = bestOf(p);
  const act = arc ? `<span class="di-act" data-act-j="${arc.j}"><b>${esc(arc.act)}</b>&nbsp;· ${esc(arc.name)}</span>` : '';
  return `<div class="di${arc ? ` di-arc${arc.first ? ' is-act-start' : ''}${arc.note ? ' has-note' : ''}` : ''}"${arc ? ` data-act="${arc.j}"` : ''}>
    <p class="di-meta">${act}<span class="di-cat${koCls(c.label)}" data-cat="${esc(p.category)}">${esc(c.label)}</span>${p.year ? `<span>${esc(p.year)}</span>` : ''}${
      b ? `<span class="di-award" data-tier="${b.key}">${LAUREL}${esc(b.label)}${b.count > 1 ? ` 외 ${b.count - 1}건` : ''}</span>` : ''
    }${diOrgs(orgsOf(p.id))}</p>
    ${arc?.first && arc.line ? `<p class="di-actline">${act.replace('class="di-act"', 'class="di-act" aria-hidden="true"')} ${tieWords(arc.line)}</p>` : ''}
    <h3 class="di-title">${sep(p.title)}</h3>
    ${p.oneLiner ? `<p class="di-line">${tieEnd(p.oneLiner)}</p>` : ''}
    ${arc?.note ? `<p class="di-note">${tieWords(arc.note)}</p>` : ''}
    <p class="di-actions"><a class="di-open" href="${p.path}" data-link data-cat="${esc(p.category)}">프로젝트 보기 <span aria-hidden="true">→</span></a>${p.slides ? `<a class="di-ghost di-slides" href="${p.path}/slides" data-link aria-label="${esc(p.title)} 발표 슬라이드">슬라이드 <span aria-hidden="true">▶</span></a>` : ''}${
      arc?.note ? `<button type="button" class="di-ghost di-nb" data-notes aria-pressed="false">노트</button>` : ''
    }</p>
  </div>`;
}
export function deckAwardInfo(a) {
  const p = a.project;
  const who = (a.issuer || '').split(' · ')[0];
  return `<div class="di" data-tier="${TIER_KEY[a.tier]}">
    <p class="di-meta"><span class="di-grade">${LAUREL}${esc(a.grade)}</span><span>${esc(a.date.replace(/-/g, '.'))}</span>${who ? `<span class="di-issuer${koCls(who)}">${esc(who)}</span>` : ''}${diOrgs(awardOrgs(a).map((k) => ORGS[k]))}</p>
    <h3 class="di-title">${hy(esc(a.contest))}</h3>
    <p class="di-line">${sep(p.title)}${p.oneLiner ? `&nbsp;— ${tieEnd(p.oneLiner)}` : ''}</p>
    <p class="di-actions"><a class="di-open" href="${p.path}" data-link data-cat="${esc(p.category)}">수상 프로젝트 보기 <span aria-hidden="true">→</span></a><a class="di-ghost" href="/awards" data-link>상장 전체 보기</a></p>
  </div>`;
}
// 덱의 마지막 카드: 아카이브로 이어지는 '전체 보기' — 다른 작품 사진 네 장을 겹쳐 보여 준다
export function deckAllCard({ href, label, total, unit, thumbs }) {
  return `<a class="r-card deck-all" href="${esc(href)}" data-link aria-label="${esc(label)}">
    <figure class="card-media">
      <span class="all-grid" aria-hidden="true">${thumbs.map((src) => `<img src="${esc(src)}" alt="" loading="lazy" decoding="async" />`).join('')}</span>
      <span class="card-shade" aria-hidden="true"></span>
      <span class="all-copy"><small>전체 보기</small><b>${total}</b><span>${esc(unit)}</span><i aria-hidden="true">↗</i></span>
      <figcaption class="card-cap"><span class="card-meta is-ko">모아 보기</span><h3 class="card-title">${esc(label)}</h3></figcaption>
    </figure>
  </a>`;
}
// close: 기승전결의 맺음말 — 한 줄 소개를 감추는 화면(낮은 데스크톱 · 좁은 휴대폰)에서도 보인다
export function deckAllInfo({ href, title, line, cta, ghost, close = false }) {
  return `<div class="di di-all${close ? ' di-end' : ''}">
    <p class="di-meta"><span class="di-cat is-ko">모아 보기</span><span>${projects.length} PROJECTS · ${AWARDS.length} AWARDS</span></p>
    <h3 class="di-title">${esc(title)}</h3>
    <p class="di-line${close ? ' di-close' : ''}">${close ? tieWords(line) : esc(line)}</p>
    <p class="di-actions"><a class="di-open" href="${esc(href)}" data-link>${esc(cta)} <span aria-hidden="true">→</span></a>${ghost ? `<a class="di-ghost" href="${esc(ghost.href)}" data-link>${esc(ghost.label)}</a>` : ''}</p>
  </div>`;
}

// 보도 날짜(날짜를 모르면 빈칸)
const pressDate = (a) => (a.date ? a.date.replace(/-/g, '.') : '');
// 인터뷰의 첫 질문과 답(기사에서 옮겨 적은 것만 — 없으면 매체 줄)
const firstQA = (s) => (s.qa?.length ? s.qa[0] : null);
// 이 소식을 실은 매체 수 — 카드 · 설명 줄의 작은 칩(인터뷰는 '인터뷰')
const storyChip = (s) => (s.interview ? '인터뷰' : s.outlets > 1 ? `매체 ${s.outlets}곳` : '');
// 같은 소식을 실은 기사들: 매체마다 한 칸(매체 이름 — 소식의 날짜와 다른 날 실렸으면 그 날짜도) — 누르면 그 매체의 기사 원문(새 창),
// 읽기 프로그램에는 그 기사의 제목 · 날짜까지
export function outletLinks(s, { cls = 'di-outlets', date = true } = {}) {
  return `<ul class="${cls}" aria-label="${esc(`이 소식을 실은 곳 ${s.items.length}건`)}">${s.items
    .map(
      (a) =>
        `<li><a href="${esc(a.url)}" target="_blank" rel="noopener" title="${esc(a.headline)}" aria-label="${esc(`${a.publisher} — ${a.headline}${a.date ? `, ${pressDate(a)}` : ''} (새 창)`)}"><b>${esc(a.publisher)}</b>${
          date && a.date && a.date !== s.date ? `<time datetime="${esc(a.date)}">${esc(a.date.slice(5).replace('-', '.'))}</time>` : ''
        }</a></li>`
    )
    .join('')}</ul>`;
}

// 필름 '보도' 장면의 카드: 소식 하나에 한 장 — 신문에서 오려 낸 기사처럼 제호(대표 기사의 매체) · 날짜, 사진, 기사 제목,
// 아래에 이 소식을 실은 매체 수. 인터뷰는 사진 대신 짙은 잉크 칸에 큰 따옴표와 이름 — 질문과 답이 있으면 첫 질문을 싣는다
export function pressCard(s, k) {
  const a = s.lead;
  const cat = s.project?.category || 'product';
  const qa = firstQA(s);
  const chip = storyChip(s);
  const visual = s.interview
    ? `<span class="pc-iv"><i class="pc-quote" aria-hidden="true">“</i>${
        qa ? `<span class="pc-iv-q">Q. ${esc(qa.q)}</span>` : `<small>INTERVIEW</small><b>${esc(profile.name)}</b><span>${esc(profile.en)}</span>`
      }</span>`
    : s.image
      ? `<span class="pc-photo"><img src="${esc(s.image.thumb)}" srcset="${esc(s.image.thumb)} 720w, ${esc(s.image.src)} ${s.image.w}w" sizes="${coverSizes(s.image, 1.34, 0.86)}" alt="${esc(s.image.alt)}" loading="lazy" decoding="async" /></span>`
      : // 기사 사진을 받아 두지 못한 보도: 사진 칸에 기사 제목을 활자로(끝 낱말 '수상'이 홀로 줄에 남지 않게 tieEnd)
        `<span class="pc-iv is-text"><small>NEWS${s.date ? ` · ${esc(pressDate(s))}` : ''}</small><b>${tieEnd(s.headline)}</b></span>`;
  const more = s.outlets > 1 ? ` · 이 소식을 실은 매체 ${s.outlets}곳` : '';
  const label = `${a.publisher} ${s.interview ? '인터뷰' : '보도'} — ${s.headline} (새 창)${more}`;
  return `<a class="r-card p-card${s.interview ? ' is-interview' : ''}${s.outlets > 1 ? ' is-many' : ''}" href="${esc(a.url)}" target="_blank" rel="noopener" data-cat="${esc(cat)}" aria-label="${esc(label)}">
    <figure class="card-media">
      <span class="pc-mast"><b>${esc(a.publisher)}</b><span>${s.interview ? 'INTERVIEW' : 'NEWS'}</span></span>
      <span class="pc-rule" aria-hidden="true"></span>
      ${visual}
      <figcaption class="pc-cap">
        <span class="card-meta">${[pressDate(s), pad(k + 1)].filter(Boolean).join(' · ')}</span>
        <h3 class="pc-title">${esc(s.headline)}</h3>
        <span class="pc-foot">${chip ? `<em>${esc(chip)}</em>` : ''}<i aria-hidden="true">${s.interview ? '인터뷰 원문 ↗' : '기사 원문 ↗'}</i></span>
      </figcaption>
      <span class="card-glare" aria-hidden="true"></span>
    </figure>
  </a>`;
}
// 덱 아래 설명: 대표 매체 · 날짜 · 매체 수, 기사 제목, 이 소식을 실은 곳(매체마다 원문 링크), 원문 · 프로젝트 단추
export function deckPressInfo(s) {
  const a = s.lead;
  const p = s.project;
  const qa = firstQA(s);
  const chip = storyChip(s);
  return `<div class="di di-press${s.interview ? ' di-interview' : ''}">
    <p class="di-meta"><span class="di-cat${koCls(a.publisher)}">${esc(a.publisher)}</span>${pressDate(s) ? `<span>${esc(pressDate(s))}</span>` : ''}${chip ? `<span class="di-rel">${esc(chip)}</span>` : ''}</p>
    <h3 class="di-title">${esc(s.headline)}</h3>
    ${qa ? `<p class="di-line di-qa"><b>Q. ${esc(qa.q)}</b> ${esc(qa.a)}</p>` : outletLinks(s)}
    <p class="di-actions"><a class="di-open" href="${esc(a.url)}" target="_blank" rel="noopener">${s.interview ? '인터뷰 원문 보기' : '기사 원문 보기'} <span aria-hidden="true">↗</span></a>${p ? `<a class="di-ghost" href="${p.path}" data-link>${sep(p.title)} →</a>` : ''}</p>
  </div>`;
}

// 필름 '기록' 장면의 수상 카드: 프로젝트 사진 위에 상장
export function awardCard(a) {
  const p = a.project;
  const bg = a.certs.length ? p.cover : a.photo || p.cover;
  return `<a class="r-card a-card" href="${p.path}" data-link data-cat="${esc(p.category)}" data-tier="${TIER_KEY[a.tier]}" aria-label="${esc(`${a.grade} — ${a.contest} · ${p.title}`)}">
    <figure class="card-media">
      ${bg ? img(bg, { cls: 'a-bg', sizes: coverSizes(bg) }) : typeCover(p)}
      <span class="card-shade" aria-hidden="true"></span>
      ${a.certs.length ? certSheet(a, { sizes: '150px' }) : ''}
      <span class="card-glare" aria-hidden="true"></span>
      <span class="card-award" data-tier="${TIER_KEY[a.tier]}">${LAUREL}<b>${esc(a.grade)}</b></span>
      <figcaption class="card-cap">
        <span class="card-meta">${esc(a.date.slice(0, 4))}${a.issuer ? ` · ${koCls(a.issuer) ? `<span class="is-ko">${esc(a.issuer)}</span>` : esc(a.issuer)}` : ''}</span>
        <h3 class="card-title">${esc(a.contest)}</h3>
        <span class="a-proj">${sep(p.title)} <i aria-hidden="true">→</i></span>
      </figcaption>
    </figure>
  </a>`;
}

export const tabs = (on) => `<nav class="pg-tabs" aria-label="보기 전환">
    <a href="/about" data-link class="${on === 'about' ? 'is-on' : ''}"${on === 'about' ? ' aria-current="page"' : ''}>프로필</a>
    <a href="/resume" data-link class="${on === 'resume' ? 'is-on' : ''}"${on === 'resume' ? ' aria-current="page"' : ''}>이력서</a>
    <a href="/works" data-link class="${on === 'works' ? 'is-on' : ''}"${on === 'works' ? ' aria-current="page"' : ''}>프로젝트<sup>${projects.length}</sup></a>
    <a href="/awards" data-link class="${on === 'awards' ? 'is-on' : ''}"${on === 'awards' ? ' aria-current="page"' : ''}>수상<sup>${AWARDS.length}</sup></a>
    <a href="/skills" data-link class="${on === 'skills' ? 'is-on' : ''}"${on === 'skills' ? ' aria-current="page"' : ''}>스킬<sup>${SKILL_COUNT}</sup></a>
    <a href="/glossary" data-link class="${on === 'glossary' ? 'is-on' : ''}"${on === 'glossary' ? ' aria-current="page"' : ''}>용어집<sup>${GLOSSARY_COUNT}</sup></a>
  </nav>`;

const TIER_OF_KEY = Object.fromEntries(TIER_KEY.map((k, t) => [k, t]).filter(([k]) => k));

function awardsPage() {
  const media = awardMedia(AWARDS);
  const years = [...new Set(AWARDS.map((a) => a.year))];
  const count = (t) => AWARDS.filter((a) => a.tier === t).length;
  // 등급별 수치가 곧 보기 필터 — 누르면 그 등급만 남는다
  const sum = (g, n, label) => `<button type="button" data-g="${g}"${g in TIER_OF_KEY ? ` data-tier="${g}"` : ''} aria-pressed="${g === 'all'}"><b>${n}</b><span>${label}</span></button>`;
  return {
    media,
    html: `<div class="pg pg-awards">
    ${bar({ href: '/', label: '메인' })}
    <section class="works-head aw-head">
      ${kicker(`AWARD ARCHIVE — 상장과 프로젝트`)}
      <h1 class="works-title">Awards<sup>${pad(AWARDS.length)}</sup></h1>
      ${tabs('awards')}
      <div class="aw-sum" role="group" aria-label="등급별로 보기">
        ${sum('all', AWARDS.length, '전체')}
        ${[1, 2, 3, 4, 5].map((t) => sum(TIER_KEY[t], count(t), t === 5 ? '그 밖의 수상' : TIER_GROUP[t])).join('')}
        ${sum('project', AWARDS.filter((a) => a.project).length, '프로젝트와 연결')}
      </div>
    </section>
    <p class="aw-guide">수상 <b>${AWARDS.length}건 전체</b>를 연도별로 보여 드립니다&nbsp;— 해마다 <b class="g">대상</b>부터&nbsp;· 상장을 누르면 크게, 프로젝트를 누르면 그 작업으로</p>
    <div class="aw-list" id="aw-list">${years
      .map((y) => {
        // 해마다 높은 등급부터, 같은 등급은 최근 것부터
        const list = AWARDS.filter((a) => a.year === y).sort((a, b) => a.tier - b.tier || b.date.localeCompare(a.date));
        const tiers = [1, 2, 3, 4, 5]
          .map((t) => [t, list.filter((a) => a.tier === t)])
          .filter(([, l]) => l.length)
          // 금상이 있는 해만 '최우수 · 금상' — 나머지 해는 최우수상뿐이다
          .map(([t, l]) => `<span data-tier="${TIER_KEY[t]}">${t === 2 && l.some((a) => /금상/.test(a.grade)) ? TIER_GROUP[2] : ['', '대상', '최우수', '우수', '장려', '기타'][t]} ${l.length}</span>`)
          .join('');
        return `<section class="aw-year" id="y${y}" data-year="${y}" aria-label="${y}년 수상 ${list.length}건"><h2 class="aw-y"><span>${y}</span><sup>${pad(list.length)}</sup><small class="aw-y-tiers">${tiers}</small></h2><ul class="aw-grid">${list.map(awardTile).join('')}</ul></section>`;
      })
      .join('')}</div>
    ${withWall()}
    ${footer()}
  </div>`,
  };
}

// ── 보유 스킬(/skills): 숙련도 점수 대신 근거 — 기술마다 그 기술을 쓴 프로젝트와 받은 상 ──
// 근거 눈금: 프로젝트 하나에 한 칸(그 프로젝트 분야의 색)
const skTicks = (list) => `<span class="sk-ticks" aria-hidden="true">${list.map((p) => `<i data-cat="${esc(p.category)}"></i>`).join('')}</span>`;
const skDate = (a) => a.date.replace(/-/g, '.');

function skillRow(s) {
  const n = s.evidence.length;
  const explore = s.state === 'explore';
  // 프로젝트 근거가 없으면 무엇이 근거인지(자격 · 수상 · 본인 기록)를 대신 적는다
  const none = explore && !n ? '기록 없음' : s.certs.length ? '자격' : s.direct.length ? '수상' : 'NOTION';
  const label = `${s.name} — ${n ? `프로젝트 ${n}건` : none}${s.awards.length ? `, 수상 ${s.awards.length}` : ''}${s.certs.length ? `, 자격 ${s.certs.length}` : ''}${explore ? ', 탐구 중' : ''}`;
  const ev = [
    ...s.evidence.map(({ project: p, tools }) => {
      const aw = awardsOf(p.id).length;
      const meta = [p.year, categoryOf(p.category).label, ...tools].filter(Boolean).join(' · ');
      return `<li><a href="${p.path}" data-link data-cat="${esc(p.category)}"><span class="sk-ev-t"><b>${sep(p.title)}</b><small>${esc(meta)}</small></span>${aw ? `<span class="sk-ev-aw">${LAUREL}${aw}</span>` : ''}<i aria-hidden="true">↗</i></a></li>`;
    }),
    ...s.direct.map(
      (a) =>
        `<li class="is-award"><a href="/awards" data-link><span class="sk-ev-t"><b>${esc(a.contest)}</b><small>${esc(a.grade)} · ${esc(skDate(a))} · 수상 기록</small></span><span class="sk-ev-aw">${LAUREL}</span><i aria-hidden="true">↗</i></a></li>`
    ),
    ...s.certs.map(
      (c) => `<li class="is-cert"><a href="#sk-certs" data-jump><span class="sk-ev-t"><b>${esc(c.name)}</b><small>자격증${c.year ? ` · ${esc(c.year)}` : ''}</small></span><i aria-hidden="true">↓</i></a></li>`
    ),
  ];
  return `<li class="sk-item${explore ? ' is-explore' : ''}" data-p="${s.evidence.map((e) => e.project.id).join(' ')}">
    <button type="button" class="sk-key" aria-expanded="false" aria-controls="skp-${s.id}" aria-label="${esc(label)}">
      <span class="sk-name"><b>${esc(s.name)}</b><small>${esc(s.en)}</small></span>
      ${skTicks(s.evidence.map((e) => e.project))}
      <span class="sk-flags">${explore ? '<em class="sk-exp">탐구 중</em>' : ''}${s.certs.length ? '<em class="sk-cert-f">자격</em>' : ''}${
        s.awards.length ? `<em class="sk-aw-f">${LAUREL}${s.awards.length}</em>` : ''
      }</span>
      <span class="sk-cnt">${n ? `<b>${n}</b>` : `<b class="is-none">—</b>`}<small>${n ? 'PROJ' : esc(none)}</small></span>
      <span class="sk-plus" aria-hidden="true"></span>
    </button>
    <div class="sk-ev" id="skp-${s.id}" hidden>
      ${s.note ? `<p class="sk-note"><span>${explore ? 'NEXT' : 'NOTION'}</span>${esc(s.note)}</p>` : ''}
      ${ev.length ? `<ul class="sk-evl">${ev.join('')}</ul>` : ''}
    </div>
  </li>`;
}

// ── 프로필: 필름 · 아카이브에 흩어진 기록을 한 장으로 — 모두 기존 기록(프로필 · 소개 장면 · 프로젝트 · 수상 · 자격 · 보도)에서 옮긴다.
//    PDF로 저장(인쇄)하면 A4 이력서 모양으로 바뀐다 ──
const yearsOf = (y = '') => (String(y).match(/20\d{2}/g) || []).map(Number);
const dot = (d = '') => d.replace(/-/g, '.');
function aboutPage() {
  const intro = { pillars: PILLARS }; // 핵심 역량 세 축(content.js)
  const honors = historyItem('honors-club'); // 원광아너스클럽 대표 학생 선발(history.js) — 장학 · 봉사 줄에 함께
  const email = profile.links.find((l) => l.url.startsWith('mailto:'));
  const links = profile.links.filter((l) => l !== email);
  const years = [...projects.flatMap((p) => yearsOf(p.year)), ...AWARDS.map((a) => +a.year), ...CERTS.map((c) => +c.year), ...HISTORY_YEARS.map(Number)].filter(Boolean);
  const from = Math.min(...years);
  const to = Math.max(...years);
  const grand = AWARDS.filter((a) => a.tier === 1).length;
  const featured = FEATURED.map(byId).filter(Boolean);
  const certs = [...CERTS].sort((a, b) => (a.year || '9999').localeCompare(b.year || '9999'));
  const inYear = (y) => ({ p: projects.filter((p) => yearsOf(p.year).includes(+y)).length, a: AWARDS.filter((a) => a.year === String(y)).length });
  const h = (no, title, n, more) =>
    `<h2 class="ab-h"><span class="ab-no">${no}</span>${esc(title)}${n ? `<sup>${pad(n)}</sup>` : ''}${more ? `<a class="ab-more" href="${more.href}" data-link>${esc(more.label)} <span aria-hidden="true">→</span></a>` : ''}</h2>`;
  const linkList = (list) =>
    `<ul class="ab-links">${list
      .map((l) => `<li><a href="${esc(l.url)}"${l.url.startsWith('mailto:') ? '' : ' target="_blank" rel="noopener"'}><span>${esc(l.label)}</span><b>${esc(l.value)}</b></a></li>`)
      .join('')}</ul>`;
  return `<div class="pg pg-about">
    ${bar({ href: '/', label: '메인' })}
    <section class="works-head ab-head">
      ${kicker(`RÉSUMÉ — 한 장으로 보는 이력서 · PDF로 저장`)}
      <h1 class="works-title">Résumé<sup>${from}–${to}</sup></h1>
      ${tabs('resume')}
    </section>

    <section class="ab-id" aria-label="소개">
      <div class="ab-who">
        ${profile.photo ? `<figure class="ab-photo"><img src="${esc(profile.photo.src)}" width="${profile.photo.w}" height="${profile.photo.h}" alt="${esc(profile.name)} 증명사진" decoding="async" /></figure>` : ''}
        <p class="ab-name"><b>${esc(profile.name)}</b><span>${esc(profile.en)}${profile.born ? ` · ${esc(profile.born)}년생` : ''}</span></p>
        <p class="ab-role"><b>${esc(profile.role)}</b></p>
        ${profile.summary ? `<p class="ab-lead">${esc(profile.summary)}</p>` : ''}
        <p class="ab-motto">“${esc(profile.motto)}”</p>
        ${
          profile.scholarship
            ? `<p class="ab-honor"><b>${esc(profile.scholarship.title)}</b>${esc(profile.scholarship.date.slice(0, 4))} · 과학기술정보통신부${
                profile.volunteer ? `<span>봉사 ${profile.volunteer.hours}시간 · ${profile.volunteer.count}건</span>` : ''
              }${honors ? `<span>원광아너스클럽 대표 학생 · ${esc(honors.date.slice(0, 4))}</span>` : ''}</p>`
            : ''
        }
        ${profile.education?.length ? `<ul class="ab-edu" aria-label="학력">${profile.education.map((e) => `<li><b>${esc(e.school)}</b> ${esc(e.major)} <span>${esc(e.note)}</span><small>${esc(e.period)}</small></li>`).join('')}</ul>` : ''}
        <p class="ab-print-url">${esc(location.origin.replace(/^https?:\/\//, ''))}${email ? ` · ${esc(email.value)}` : ''}</p>
      </div>
      <div class="ab-act">
        ${email ? `<a class="ab-btn is-main" href="${esc(email.url)}"><span>메일 보내기</span><small>${esc(email.value)}</small></a><button type="button" class="ab-btn" data-copy="${esc(email.value)}"><span>이메일 복사</span></button>` : ''}
        <button type="button" class="ab-btn" data-print><span>PDF로 저장</span><small>A4 이력서</small></button>
        <button type="button" class="ab-btn" data-share><span>링크 공유</span></button>
      </div>
      ${linkList(links)}
    </section>

    <dl class="ab-nums">
      <div><dt>프로젝트</dt><dd>${projects.length}</dd></div>
      <div><dt>수상</dt><dd>${AWARDS.length}<small>대상 ${grand}</small></dd></div>
      <div><dt>자격증</dt><dd>${CERTS.length}</dd></div>
      <div><dt>보도</dt><dd>${PRESS.length}<small>매체 ${OUTLETS}곳</small></dd></div>
      <div><dt>활동</dt><dd>${from}<small>— ${to}</small></dd></div>
    </dl>

    ${
      intro.pillars?.length
        ? `<section class="ab-sec reveal">${h('01', '핵심 역량')}<ol class="ab-pillars">${intro.pillars
            .map((p) => `<li><span class="ab-no">${esc(p.no)}</span><b>${sep(p.title)}</b><small>${esc(p.text)}</small></li>`)
            .join('')}</ol></section>`
        : ''
    }

    <section class="ab-sec reveal">${h('02', '걸어온 길')}<ol class="ab-time">${HISTORY.map((y) => {
      const n = inYear(y.year);
      const count = [n.p && `프로젝트 ${n.p}`, n.a && `수상 ${n.a}`].filter(Boolean).join(' · ');
      return `<li><time>${esc(y.year)}</time><ul class="ab-tl">${y.items.map((it) => `<li>${esc(it.title)}</li>`).join('')}</ul>${count ? `<small>${count}</small>` : ''}</li>`;
    }).join('')}</ol></section>

    <section class="ab-sec reveal">
      ${h('03', '대표 프로젝트', featured.length, { href: '/works', label: `전체 ${projects.length}개` })}
      <ul class="ab-proj">${featured
        .map((p) => {
          const best = bestOf(p);
          return `<li data-cat="${esc(p.category)}"><a href="${p.path}" data-link>
            <span class="ab-pk">${esc(categoryOf(p.category).ko)} · ${esc(p.year)}</span>
            <b class="ab-pt">${sep(p.title)}</b>
            <span class="ab-pone">${caps(hy(esc(p.oneLiner)))}</span>
            ${p.role.length ? `<span class="ab-prole">${p.role.map((r, k, a) => `<span class="nw">${esc(r)}${k < a.length - 1 ? '&nbsp;·' : ''}</span>`).join(' ')}</span>` : ''}
            ${best ? `<span class="ab-paw" data-tier="${best.key}">${LAUREL}${esc(best.label)}${best.count > 1 ? ` 외 ${best.count - 1}` : ''}</span>` : ''}
          </a></li>`;
        })
        .join('')}</ul>
    </section>

    <section class="ab-sec reveal">
      ${h('04', '수상', AWARDS.length, { href: '/awards', label: '상장 보기' })}
      <ul class="ab-aw">${AWARDS.map(
        (a) => `<li data-tier="${TIER_KEY[a.tier]}"><time datetime="${esc(a.date)}">${esc(dot(a.date))}</time><b>${hy(esc(a.contest))}</b><span class="ab-g">${esc(a.grade)}</span>${a.issuer ? `<small>${esc(a.issuer)}</small>` : ''}</li>`
      ).join('')}</ul>
    </section>

    <section class="ab-sec ab-two reveal">
      <div>
        ${h('05', '자격증', CERTS.length)}
        <ul class="ab-cert">${certs.map((c) => `<li><time>${c.year ? esc(c.year) : '—'}</time><b>${esc(c.name)}</b></li>`).join('')}</ul>
      </div>
      <div>
        ${h('06', '언론 보도', PRESS.length)}
        <ul class="ab-press">${STORIES.map(
          // 소식마다 한 줄: 날짜 · 대표 기사 제목(원문 링크), 아래에 이 소식을 실은 곳(매체마다 원문 링크)
          (st) => `<li><time datetime="${esc(st.date)}">${st.date ? esc(dot(st.date)) : '인터뷰'}</time><a class="ab-pl" href="${esc(st.lead.url)}" target="_blank" rel="noopener"><b>${esc(st.headline)}</b></a><small>${
            st.interview ? '인터뷰 · ' : st.items.length > 1 ? `매체 ${st.outlets}곳 · ` : ''
          }${st.items
            .map((a) => `<a href="${esc(a.url)}" target="_blank" rel="noopener" title="${esc(a.headline)}" aria-label="${esc(`${a.publisher} — ${a.headline} (새 창)`)}">${esc(a.publisher)}</a>`)
            .join('<span aria-hidden="true"> · </span>')}</small></li>`
        ).join('')}</ul>
      </div>
    </section>

    <section class="ab-sec reveal">
      ${h('07', '기술', SKILL_COUNT, { href: '/skills', label: '근거 보기' })}
      <ul class="ab-skill">${DOMAIN_SKILLS.map((d) => {
        const list = d.skills.filter((s) => s.state !== 'explore' && (s.evidence.length || s.certs.length || s.direct.length)).slice(0, 8);
        return list.length ? `<li data-dom="${d.id}"><b>${esc(d.ko)}</b><span>${list.map((s) => `<i>${esc(s.name)}</i>`).join('')}</span></li>` : '';
      }).join('')}</ul>
    </section>

    <section class="ab-sec ab-contact reveal">
      ${h('08', '연락처')}
      ${linkList(profile.links)}
    </section>
    ${footer()}
  </div>`;
}

function skillsPage() {
  const proven = new Set(SKILLS.flatMap((s) => s.evidence.map((e) => e.project.id)));
  const certs = [...CERTS].sort((a, b) => (a.year || '9999').localeCompare(b.year || '9999'));
  const domainOf = (id) => DOMAIN_SKILLS.find((d) => d.id === id);
  const card = (d, k) => {
    const top = d.skills.filter((s) => s.evidence.length).slice(0, 4);
    return `<li class="sk-dcard" data-dom="${d.id}" style="--i:${k}">
      <a href="#sk-${d.id}" data-jump aria-label="${esc(`${d.ko} — 기술 ${d.skills.length}, 근거 프로젝트 ${d.projects.length}, 수상 ${d.awards}${d.certs.length ? `, 자격 ${d.certs.length}` : ''}`)}">
        <span class="sk-dk"><span class="sk-dno">${pad(k + 1)}</span>${esc(d.code)}</span>
        <span class="sk-dname">${esc(d.ko)}</span>
        <span class="sk-den">${esc(d.label)}</span>
        <span class="sk-dnum"><span><b>${d.skills.length}</b>기술</span><span><b>${d.projects.length}</b>프로젝트</span><span><b>${d.awards}</b>수상</span>${d.certs.length ? `<span><b>${d.certs.length}</b>자격</span>` : ''}</span>
        <span class="sk-dtop">${top.map((s) => `<i>${esc(s.name)}</i>`).join('')}</span>
        ${skTicks(d.projects)}
        <span class="sk-dgo" aria-hidden="true">↓</span>
      </a>
    </li>`;
  };
  const section = (d, k) => `<section class="sk-sec reveal" id="sk-${d.id}" data-dom="${d.id}" aria-labelledby="sk-h-${d.id}">
      <div class="sk-side">
        <p class="sk-sec-k"><span>${pad(k + 1)}</span>${esc(d.code)} — ${esc(d.label)}</p>
        <h2 class="sk-sec-h" id="sk-h-${d.id}" tabindex="-1">${esc(d.ko)}<sup>${pad(d.skills.length)}</sup></h2>
        <p class="sk-sec-lead">${esc(d.lead)}</p>
        <p class="sk-sec-n"><span><b>${d.projects.length}</b>프로젝트</span><span><b>${d.awards}</b>수상</span>${d.certs.length ? `<span><b>${d.certs.length}</b>자격</span>` : ''}</p>
        ${
          d.projects.length
            ? `<ul class="sk-proj" aria-label="${esc(d.ko)} 근거 프로젝트">${d.projects
                .map((p) => `<li><a href="${p.path}" data-link data-cat="${esc(p.category)}" data-p="${p.id}"><b>${sep(p.title)}</b><small>${esc(p.year)}</small></a></li>`)
                .join('')}</ul>`
            : ''
        }
      </div>
      <ul class="sk-list">${d.skills.map(skillRow).join('')}</ul>
    </section>`;
  return `<div class="pg pg-skills">
    ${bar({ href: '/', label: '메인' })}
    <section class="works-head sk-head">
      ${kicker(`SKILL MAP — 프로젝트가 증명하는 기술`)}
      <h1 class="works-title">Skills<sup>${pad(SKILL_COUNT)}</sup></h1>
      ${tabs('skills')}
      <p class="sk-lead">숙련도 점수 대신 근거를 셉니다. 기술마다 그 기술을 쓴 프로젝트와 그 프로젝트가 받은 상을 잇고, 누르면 근거가 열립니다.</p>
      <dl class="sk-sum">
        <div><dt>분야</dt><dd>${DOMAIN_SKILLS.length}</dd></div>
        <div><dt>기술</dt><dd>${SKILL_COUNT}</dd></div>
        <div><dt>근거 프로젝트</dt><dd>${proven.size}</dd></div>
        <div><dt>자격증</dt><dd>${CERTS.length}</dd></div>
      </dl>
    </section>
    <section class="sk-domains" aria-label="분야 한눈에 보기">
      <ol class="sk-dgrid">${DOMAIN_SKILLS.map(card).join('')}</ol>
      <p class="sk-legend" aria-hidden="true"><span><i class="lg-tick"></i>근거 프로젝트 한 칸(분야 색)</span><span class="lg-aw">${LAUREL}그 프로젝트들의 수상</span><span class="lg-cert">자격</span><span class="lg-exp">탐구 중 — 초기 · 검토 단계</span></p>
    </section>
    <div class="sk-matrix">${DOMAIN_SKILLS.map(section).join('')}</div>
    <section class="sk-certs reveal" id="sk-certs" aria-labelledby="sk-h-certs">
      ${kicker(`CERTIFICATIONS — 자격증`)}
      <h2 class="ww-title" id="sk-h-certs" tabindex="-1">자격증<sup>${pad(CERTS.length)}</sup></h2>
      <ol class="sk-cgrid">${certs
        .map((c) => {
          const d = domainOf(c.domain);
          return `<li class="sk-cert" data-dom="${c.domain}"><span class="sk-cy">${c.year ? esc(c.year) : '—'}</span><b>${esc(c.name)}</b><small>${esc(d.code)} · ${esc(d.ko)}</small></li>`;
        })
        .join('')}</ol>
      <p class="wall-note">근거는 프로젝트 기록(도구 · 역할 · 요약 · 스토리)에 그 기술이 적힌 경우만 셉니다. NOTION 줄과 자격증은 2026 Notion 포트폴리오의 본인 기록이며, 취득 연도가 적혀 있지 않은 자격은 비워 두었습니다.</p>
    </section>
    ${withWall({ compact: true })}
    ${footer()}
  </div>`;
}

// 용어집 화면 모듈을 받지 못했을 때(연결 끊김 · 새 배포로 조각 이름이 바뀜) — 다시 불러오기는 페이지를 새로
const glossaryMissing = () => `<div class="pg pg-glossary">
    ${bar({ href: '/', label: '메인' })}
    <section class="works-head">
      ${kicker('GLOSSARY — 프로젝트 속 전공 용어')}
      <h1 class="works-title">용어집</h1>
      ${tabs('glossary')}
      <p class="sk-lead">용어집을 불러오지 못했어요. 연결을 확인한 뒤 <a href="/glossary">다시 불러오기</a>를 눌러 주세요.</p>
    </section>
    ${footer()}
  </div>`;

export function bar(back) {
  return `<header class="pg-bar">
    <a class="pg-back" href="${back.href}" data-link>← ${esc(back.label)}</a>
    <a class="pg-brand" href="/" data-link aria-label="메인 화면으로">KWON</a>
    <button type="button" class="pg-close" data-close aria-label="닫기"><i></i><i></i></button>
    <i class="pg-progress" aria-hidden="true"></i>
  </header>`;
}

// cat: 'all' 또는 'robotics,iot'처럼 쉼표로 이은 분야 목록
const catList = (cat) => (cat === 'all' ? null : cat.split(','));

function worksPage(cat) {
  const on = catList(cat);
  const counts = Object.fromEntries(CATEGORIES.map((c) => [c.id, projects.filter((p) => p.category === c.id).length]));
  return `<div class="pg pg-works">
    ${bar({ href: '/', label: '메인' })}
    <section class="works-head">
      ${kicker(`PROJECT ARCHIVE — 권용현이 만든 것들`)}
      <h1 class="works-title">Works<sup>${pad(projects.length)}</sup></h1>
      ${tabs('works')}
      <div class="chips" role="group" aria-label="분야로 보기">
        <button type="button" data-cat="all" class="${cat === 'all' ? 'is-on' : ''}" aria-pressed="${cat === 'all'}">전체<sup>${projects.length}</sup></button>
        ${CATEGORIES.filter((c) => counts[c.id])
          .map((c) => `<button type="button" data-cat="${c.id}" class="${on?.includes(c.id) ? 'is-on' : ''}" aria-pressed="${!!on?.includes(c.id)}">${esc(c.ko)}<sup>${counts[c.id]}</sup></button>`)
          .join('')}
      </div>
    </section>
    <ul class="works-grid">
      ${projects
        .map(
          (p, i) => `<li class="w-item${on && !on.includes(p.category) ? ' is-out' : ''}" data-cat="${esc(p.category)}"${p.wide ? ' data-wide' : ''}>
            ${projectCard(p, i, { cls: 'w-card' })}
          </li>`
        )
        .join('')}
    </ul>
    ${withWall({ compact: true })}
    ${footer()}
  </div>`;
}

// 넓은 카드는 줄 안에 자리가 있을 때만 두 칸을 쓴다 — 보이는 순서와 번호가 항상 일치
function layoutGrid(grid) {
  const cols = parseInt(getComputedStyle(grid).getPropertyValue('--cols'), 10) || 4;
  const items = [...grid.children].filter((li) => !li.classList.contains('is-out'));
  const narrow = new Set();
  const pass = () => {
    let col = 0;
    const wides = [];
    items.forEach((li, n) => {
      const span = li.hasAttribute('data-wide') && !narrow.has(li) && col + 2 <= cols ? 2 : 1;
      li.classList.toggle('is-wide', span === 2);
      if (span === 2) wides.push(li);
      col = (col + span) % cols;
      const no = li.querySelector('.card-no');
      if (no) no.textContent = pad(n + 1);
    });
    return { col, wides };
  };
  // 마지막 줄에 카드 한 장만 남으면 뒤쪽의 넓은 카드를 한 칸으로 줄여 다시 배치
  for (let guard = 0; guard < 8; guard++) {
    const { col, wides } = pass();
    if (cols < 3 || col !== 1 || !wides.length) break;
    narrow.add(wides[wides.length - 1]);
  }
  return cols;
}

export function footer() {
  return `<footer class="pg-foot">
    <p>${esc(profile.name)} · ${esc(profile.en)} — ${esc(profile.role)}</p>
    <ul>${profile.links.map((l) => `<li><a href="${esc(l.url)}" ${l.url.startsWith('mailto') ? '' : 'target="_blank" rel="noopener"'}>${esc(l.label)}</a></li>`).join('')}</ul>
  </footer>`;
}

// 상세에서 쓰는 사진 목록 — 수상 칸에 상장이 있으면 프로젝트 사진 속 같은 상장 스캔은 뺀다(스토리 · 갤러리 · 라이트박스 공통)
export const isCertScan = (im) => im.kind === 'document' && /상장|증명서/.test(im.caption);
function detailImages(p) {
  return awardsOf(p.id).some((a) => a.certs.length) ? p.images.filter((im) => !isCertScan(im)) : p.images;
}

// 포트폴리오 요약(briefs.json): 기간 · 참여 인원 · 내 역할 · 핵심 결과 한 줄과 01 문제 → 06 배운 점 — 있는 항목만, 번호는 보이는 것끼리
// 요약이 없는 프로젝트도 기본 기록(기간 · 팀 · 역할 · 수상)으로 정보 줄은 둔다 — 위 정보 표(d-facts)에는 도구만 남는다
function keyResult(p, awards) {
  const best = [...awards].sort((a, b) => a.tier - b.tier || b.date.localeCompare(a.date))[0];
  if (best)
    return `<span class="db-grade" data-tier="${TIER_KEY[best.tier]}">${LAUREL}${esc(best.grade)}</span> ${hy(esc(best.contest))}${awards.length > 1 ? ` <small>외&nbsp;${awards.length - 1}건</small>` : ''}`;
  if (p.awards.length) return p.awards.map((a) => `<span class="db-line">${sep(a)}</span>`).join('');
  const m = p.metrics[0];
  if (m) return `<b class="db-num">${esc(m.value)}</b> ${sep(m.label)}`;
  return p.brief?.results[0] ? sep(p.brief.results[0]) : '';
}
// 요약 제목: 쉼표 뒤 마디는 한 덩어리(.db-hl-t)로 — 좁은 화면에서 '붙여 / 쓰는'처럼 마디 안에서 꺾이지 않게
const headline = (h) => {
  const i = h.indexOf(', ');
  return i < 0 ? caps(sep(h)) : `${caps(sep(h.slice(0, i)))}, <span class="db-hl-t">${caps(sep(h.slice(i + 2)))}</span>`;
};
// 이어진 프로젝트: 작은 카드(대표 사진 · 관계 · 제목 · 한 줄) — 없는 id는 빼고, 하나도 없으면 구역을 두지 않는다
function relatedHtml(list = []) {
  const items = list.map((r) => ({ ...r, p: byId(r.id) })).filter((r) => r.p);
  if (!items.length) return '';
  return `<ul class="db-rel">${items
    .map(
      ({ p, rel, note }) => `<li><a class="db-rel-a" href="${p.path}" data-link>
        <span class="db-rel-media${p.cover ? '' : ' is-type'}">${
          p.cover ? `<img src="${esc(p.cover.thumb)}" alt="" loading="lazy" decoding="async" />` : `<span aria-hidden="true">${esc(categoryOf(p.category).label)}</span>`
        }</span>
        <span class="db-rel-t">${rel || p.year ? `<span class="db-rel-k">${[rel, p.year].filter(Boolean).map(esc).join(' · ')}</span>` : ''}<b>${sep(p.title)}</b>${
          note ? `<span class="db-rel-n">${caps(sep(note))}</span>` : ''
        }</span>
        <span class="db-rel-go" aria-hidden="true">→</span>
      </a></li>`
    )
    .join('')}</ul>`;
}
function briefSection(p, awards) {
  const b = p.brief;
  const facts = [
    ['기간', p.period || p.year ? `<span class="db-num">${sep(p.period || p.year)}</span>` : ''],
    // 인원 수가 없으면(팀 이름 · 소속만 — '인공지능학과 연구실 산학 프로젝트') 칸 이름은 '팀'
    [p.teamSize ? '참여 인원' : '팀', p.teamSize || p.team ? `${p.teamSize ? `<span class="db-size"><b class="db-num">${p.teamSize}</b>명</span>` : ''}${p.team ? `<small class="db-team">${teamHtml(p.team)}</small>` : ''}` : ''],
    ['내 역할', p.role.length ? `<ul class="db-roles">${p.role.map((r) => `<li>${sep(r)}</li>`).join('')}</ul>` : ''],
    ['핵심 결과', keyResult(p, awards)],
  ].filter(([, v]) => v);
  const li = (t) => `<li>${caps(sep(t))}</li>`;
  const blocks = b
    ? [
        ['problem', '문제', 'PROBLEM', b.problem && `<p class="db-p">${caps(sep(b.problem))}</p>`],
        ['solution', '솔루션', 'SOLUTION', b.solution && `<p class="db-p">${caps(sep(b.solution))}</p>`],
        ['contribution', '내 기여', 'CONTRIBUTION', b.contribution.length && `<ul class="db-list">${b.contribution.map(li).join('')}</ul>`],
        [
          'troubles',
          '문제 해결 기록',
          'TROUBLESHOOTING',
          b.troubles.length &&
            `<ol class="db-trbl">${b.troubles
              .map(
                (t, k) => `<li><span class="db-tno">${pad(k + 1)}</span><dl>${[
                  ['문제', t.issue, ''],
                  ['해결', t.fix, ''],
                  ['결과', t.outcome, ' is-out'],
                ]
                  .filter(([, v]) => v)
                  .map(([kk, v, c]) => `<div class="db-tc${c}"><dt>${kk}</dt><dd>${caps(sep(v))}</dd></div>`)
                  .join('')}</dl></li>`
              )
              .join('')}</ol>`,
        ],
        ['results', '결과', 'RESULTS', b.results.length && `<ul class="db-list is-check">${b.results.map(li).join('')}</ul>`],
        ['learned', '배운 점', 'LEARNED', b.learned && `<blockquote class="db-quote"><p>${caps(sep(b.learned))}</p></blockquote>`],
        ['next', '다음', 'NEXT', b.next && `<p class="db-p">${caps(sep(b.next))}</p>`],
        ['related', '이어진 프로젝트', 'RELATED', relatedHtml(b.related)],
      ].filter(([, , , v]) => v)
    : [];
  // 기간 한 칸뿐이면(위 히어로에 이미 연도가 있다) 구역을 두지 않는다
  if (!blocks.length && (!facts.length || (facts.length === 1 && facts[0][0] === '기간'))) return '';
  return `<section class="d-brief reveal" aria-labelledby="d-brief-h">
    <h2 class="d-h" id="d-brief-h">PROJECT BRIEF</h2>
    ${b?.headline ? `<p class="db-headline">${headline(b.headline)}</p>` : ''}
    ${facts.length ? `<dl class="db-facts${p.team.length > 24 && facts.some(([k]) => k === '참여 인원' || k === '팀') ? ' has-long' : ''}" data-n="${facts.length}">${facts.map(([k, v]) => `<div><dt>${k}</dt><dd>${v}</dd></div>`).join('')}</dl>` : ''}
    ${
      blocks.length
        ? `<ol class="db-blocks">${blocks
            .map(([key, ko, en, v], k) => `<li class="db-b" data-k="${key}"><h3 class="db-k"><span class="db-no">${pad(k + 1)}</span><span class="db-ko">${ko}</span><span class="db-en">${en}</span></h3><div class="db-v">${v}</div></li>`)
            .join('')}</ol>`
        : ''
    }
  </section>`;
}

// 기술 노트(briefs.json의 tech): 한 줄 요약 → 01 사용 환경(이름 | 값 표) → 02 처리 흐름(번호 · 잇는 선) → 03 구조도(시스템 전체 도식 —
// 넓게) → 04 기술 풀이(글 · 목록 · 그림 — 그림은 눌러 확대) → 05 알고리즘 · 구현(학술지식 알고리즘 상자 · 식 | 실제 코드 · 실행 결과)
// → 06 기록(언제 · 무엇을 · 결과). 있는 것만, 번호는 보이는 것끼리 — 기술 노트가 없으면 구역을 두지 않는다.
// 풀이에 쓴 프로젝트 사진은 아래 스토리 · 갤러리에서 다시 보이지 않는다(techFiles)
export const techFiles = (p) =>
  new Set([...(p.tech?.diagrams || []), ...(p.tech?.deep || []).map((d) => d.figure)].map((f) => f?.file).filter(Boolean));
// 기술 노트의 그림을 화면에 놓이는 순서대로: 구조도(처리 흐름 다음) → 기술 풀이의 그림. techSection의 data-tfig 번호와 같은 순서
const techFigs = (p) => [...(p.tech?.diagrams || []), ...(p.tech?.deep || []).map((d) => d.figure).filter(Boolean)];
// 휴대폰 폭용 그림(figure.sm — 글자를 키운 세로 그래프)으로 바꾸는 기준: 세로 화면 · 680px 이하(눕힌 휴대폰은 넓은 그림 그대로).
// <picture>의 source · 라이트박스 · CSS(brief.css · slides.css)와 같은 값
export const SMALL_FIG = '(max-width: 680px) and (orientation: portrait)';
// 확대 보기(라이트박스)의 풀이 그림: 그림 비율(fit · ratio)대로 확대 칸을 채운다 — 원래 크기에서 멈춰 본문보다 작아지지 않게(main.css .is-fit)
export const techMedia = (p, small = false) =>
  techFigs(p).map((g) => {
    const f = small && g.sm ? g.sm : g;
    return { type: 'image', src: f.src, caption: g.caption, paper: g.kind === 'chart', fit: true, ratio: f.ratio };
  });
// 그림 한 장(<img>)에 휴대폰 폭용 그림이 있으면 <picture>로 감싼다(상세 페이지 — 슬라이드는 slides.js pic()이 그림 두 장을 CSS로 바꾼다)
export const withSmall = (f, imgHtml) => (f.sm ? `<picture><source media="${SMALL_FIG}" srcset="${esc(f.sm.src)}" />${imgHtml}</picture>` : imgHtml);
function techSection(p) {
  const t = p.tech;
  if (!t) return '';
  const li = (x) => `<li>${caps(tsep(x))}</li>`;
  let fk = 0;
  // wide: 구조도 — 본문 폭(약 1100px)까지 넓게(그래프의 760px 상한 없이)
  const figure = (f, wide = false) => {
    const k = fk++;
    // 세로 그림(논문 쪽 · 세로 화면)은 폭을 줄여 한 화면 높이 안에(.is-tall). 작은 사진(지도 한 장 352px 같은)은 원래 크기의
    // 1.4배까지만 키운다 — 흐려지지 않게. 그래프(SVG)는 그림 크기에 맞춰 420 ~ 760px(4×4 패턴 같은 작은 그림이 화면 폭만큼 커지지 않게)
    const mw = !f.w
      ? ''
      : `;--mw:${Math.round(wide ? Math.min(1100, Math.max(760, f.w * 1.5)) : f.kind === 'chart' ? Math.min(760, Math.max(420, f.w * 1.6)) : f.w * 1.4)}px`;
    // 휴대폰 폭용 그림(f.sm)이 있으면 세로 화면 · 680px 이하에서 그 그림 · 그 비율로(brief.css의 [data-sm])
    const ar = (r) => Math.min(2.6, Math.max(0.5, r)).toFixed(3);
    return `<figure class="dt-figure${wide ? ' is-wide' : ''}${f.ratio < 0.95 ? ' is-tall' : ''}"${f.sm ? ' data-sm' : ''} style="--ar:${ar(f.ratio)}${f.sm ? `;--ar-sm:${ar(f.sm.ratio)}` : ''}${mw}"><button type="button" class="dt-fig" data-tfig="${k}" data-kind="${esc(f.kind || 'photo')}" aria-label="${esc(f.caption || '그림')} 크게 보기">${withSmall(f, img(f, { sizes: '(max-width: 820px) 100vw, 900px' }))}<span class="dt-zoom" aria-hidden="true">확대</span></button>${f.caption ? `<figcaption>${sep(f.caption)}</figcaption>` : ''}</figure>`;
  };
  const hasWhen = t.records.some((r) => r.when);
  const blocks = [
    [
      'env',
      '사용 환경',
      'ENVIRONMENT',
      t.env.length && `<dl class="dt-env">${t.env.map((e) => `<div><dt>${sep(e.k)}</dt><dd>${caps(tsep(e.v))}</dd></div>`).join('')}</dl>`,
    ],
    [
      'pipeline',
      '처리 흐름',
      'PIPELINE',
      t.pipeline.length &&
        `<ol class="dt-flow">${t.pipeline
          .map((s, k) => `<li><span class="dt-fno" aria-hidden="true">${pad(k + 1)}</span><div class="dt-ft">${s.t ? `<b>${caps(tsep(s.t))}</b>` : ''}${s.d ? `<p>${caps(tsep(s.d))}</p>` : ''}</div></li>`)
          .join('')}</ol>`,
    ],
    [
      'arch',
      '구조도',
      'ARCHITECTURE',
      t.diagrams.length && `<div class="dt-arch">${t.diagrams.map((f) => figure(f, true)).join('')}</div>`,
    ],
    [
      'deep',
      '기술 풀이',
      'DEEP DIVE',
      t.deep.length &&
        `<div class="dt-deep">${t.deep
          .map(
            (d, k) => `<section class="dt-sec reveal">
              ${d.h ? `<h4 class="dt-h"><span class="dt-sno">${pad(k + 1)}</span><span>${caps(tsep(d.h))}</span></h4>` : ''}
              ${d.p ? `<p class="dt-p">${caps(tsep(d.p))}</p>` : ''}
              ${d.list.length ? `<ul class="db-list dt-list">${d.list.map(li).join('')}</ul>` : ''}
              ${d.figure ? figure(d.figure) : ''}
            </section>`
          )
          .join('')}</div>`,
    ],
    [
      'algo',
      '알고리즘 · 구현',
      'ALGORITHM · CODE',
      algosOf(p.id).length &&
        `<div class="dt-algo">${numbered(algosOf(p.id))
          .map(
            ({ it, no, eq }) => `<article class="al-item">
              ${it.lead ? `<p class="al-lead">${caps(tsep(it.lead))}</p>` : ''}
              ${it.demo ? demoHtml(it.demo) : ''}
              <div class="al-grid${it.code || it.run ? '' : ' is-one'}"><div class="al-a">${algoBox(it, no)}</div>${
                it.code || it.run ? `<div class="al-b">${it.code ? codePanel(it.code) : ''}${it.run ? runPanel(it.run) : ''}</div>` : ''
              }</div>
              ${eqsHtml(it, eq)}
              ${it.note ? `<p class="al-note">${caps(tsep(it.note))}</p>` : ''}
            </article>`
          )
          .join('')}<p class="al-foot">${tsep(algoNote(algosOf(p.id)))}</p></div>`,
    ],
    [
      'records',
      '기록',
      'RECORDS',
      t.records.length &&
        `<div class="dt-rec${hasWhen ? '' : ' no-when'}"><p class="dt-rec-h" aria-hidden="true">${hasWhen ? '<span>언제</span>' : ''}<span>무엇을</span><span>결과</span></p><ol>${t.records
          .map(
            (r) => `<li>${hasWhen ? `<span class="dt-when${koCls(r.when)}">${r.when ? sep(r.when) : '<i aria-hidden="true">—</i>'}</span>` : ''}<span class="dt-what">${caps(tsep(r.what))}</span><span class="dt-res">${caps(tsep(r.result))}</span></li>`
          )
          .join('')}</ol></div>`,
    ],
  ].filter(([, , , v]) => v);
  if (!blocks.length && !t.lead) return '';
  // 끝: 이 프로젝트에 쓰인 전공 용어 — 용어집 색인(glossary-index.json)에서 셈한다(briefs.json은 그대로). 누르면 용어집의 그 용어로
  const terms = termsOf(p.id);
  const termList = terms.length
    ? `<div class="dt-terms reveal"><h3 class="dt-terms-h" id="dt-terms-h"><span class="dt-terms-ko">이 프로젝트의 용어</span><span class="dt-terms-en">GLOSSARY</span></h3><div class="dt-terms-v"><ul class="dt-terms-l" aria-labelledby="dt-terms-h">${terms
        .map((x) => `<li><a href="/glossary#${esc(x.id)}" data-link>${sep(x.label)}</a></li>`)
        .join('')}</ul><a class="dt-terms-all" href="/glossary" data-link>용어집에서 원리 · 수식 · 예시까지 보기<span aria-hidden="true"> →</span></a></div></div>`
    : '';
  return `<section class="d-tech" aria-labelledby="d-tech-h">
    <h2 class="d-h" id="d-tech-h">TECH NOTES</h2>
    ${t.lead ? `<p class="dt-lead reveal">${caps(tsep(t.lead))}</p>` : ''}
    ${
      blocks.length
        ? `<ol class="db-blocks dt-blocks">${blocks
            .map(
              ([key, ko, en, v], k) =>
                `<li class="db-b${key === 'deep' || key === 'algo' ? '' : ' reveal'}" data-k="${key}"><h3 class="db-k"><span class="db-no">${pad(k + 1)}</span><span class="db-ko">${ko}</span><span class="db-en">${en}</span></h3><div class="db-v">${v}</div></li>`
            )
            .join('')}</ol>`
        : ''
    }
    ${termList}
  </section>`;
}

function detailPage(p) {
  const i = projects.indexOf(p);
  const next = projects[(i + 1) % projects.length];
  const prev = projects[(i - 1 + projects.length) % projects.length];
  const c = categoryOf(p.category);
  const awards = awardsOf(p.id);
  const certMedia = awardMedia(awards);
  const orgs = orgsOf(p.id);
  // 값은 HTML — 가운뎃점이 줄 맨 앞에 서지 않게(앞 낱말에 붙인다), 짧은 도구 이름은 한 덩어리로(Load Cell이 두 줄로 갈리지 않게)
  const tool = (t, last) => {
    const h = `${sep(t)}${last ? '' : '&nbsp;·'}`;
    return t.length <= 20 ? `<span class="nw">${h}</span>` : h;
  };
  // 역할 · 팀 · 기간 · 수상은 아래 요약(PROJECT BRIEF)의 정보 줄에 — 여기에는 도구만
  const facts = [['TOOLS', p.tools.map((t, k, a) => tool(t, k === a.length - 1)).join(' ')]].filter(([, v]) => v);
  const gallery = detailImages(p);
  // 히어로 사진은 스토리에서 다시 쓰지 않고, 갤러리에는 스토리에 없던 사진만 — 같은 사진이 반복되지 않게
  const coverFile = p.cover?.file;
  // 기술 노트의 풀이 그림으로 쓴 사진도 스토리 · 갤러리에서 다시 보이지 않게
  const tf = techFiles(p);
  const story = p.story.map((s) =>
    s.img && ((s.img.file === coverFile && p.story.length > 1) || !gallery.includes(s.img) || tf.has(s.img.file)) ? { ...s, img: null } : s
  );
  // 기술 노트 · 요약이 있고, 그림을 빼고 나면 스토리에 사진이 한 장도 남지 않으면(사진이 모두 풀이 그림 · 대표 사진) 스토리 칸을 두지 않는다 —
  // 같은 내용을 글 상자로만 한 번 더 늘어놓게 되므로(요약 · 기술 노트가 이미 담고 있다)
  const storyShown = !(p.tech && p.brief && story.length && !story.some((s) => s.img));
  const storyImgs = new Set(story.map((s) => s.img?.file).filter(Boolean));
  const rest = gallery.map((im, k) => ({ im, k })).filter(({ im }) => !storyImgs.has(im.file) && im.file !== coverFile && !tf.has(im.file));
  const showGallery = rest.length > 0;
  return `<article class="pg pg-detail" data-cat="${esc(p.category)}">
    ${bar({ href: '/works', label: '프로젝트 목록' })}
    <section class="d-hero${p.cover && p.cover.ratio >= 0.9 ? ' is-land' : ''}${p.cover ? '' : ' is-type'}" style="--ar:${(p.cover?.ratio || 1).toFixed(3)}">
      <div class="d-hero-media">${p.cover ? media(p.cover, { eager: true, sizes: '100vw' }) : typeCover(p, 'is-hero')}</div>
      <div class="d-hero-text">
        <p class="d-cat"><span>${esc(c.label)}</span>${p.year ? `<span>${esc(p.year)}</span>` : ''}<span>${pad(i + 1)} / ${pad(projects.length)}</span></p>
        <h1 class="d-title">${sep(p.title)}</h1>
        ${p.titleEn && p.cover ? `<p class="d-en">${esc(p.titleEn)}</p>` : ''}
        ${p.cover ? `<p class="d-one">${caps(hy(esc(p.oneLiner)))}</p>` : ''}
      </div>
      <span class="d-scroll" aria-hidden="true">SCROLL</span>
    </section>

    <section class="d-intro reveal">
      <p class="d-summary">${caps(sep(p.summary))}</p>
      ${p.metrics.length ? `<dl class="d-metrics${p.metrics.length === 4 ? ` is-4${p.metrics.map((m) => m.value).join('').length > 18 ? ' is-long' : ''}` : ''}">${p.metrics.map((m) => `<div><dd>${esc(m.value)}</dd><dt>${sep(m.label)}</dt></div>`).join('')}</dl>` : ''}
      ${facts.length ? `<dl class="d-facts">${facts.map(([k, v]) => `<div><dt>${k}</dt><dd>${v}</dd></div>`).join('')}</dl>` : ''}
      ${
        orgs.length
          ? `<div class="d-with"><p class="d-with-k">WITH</p><ul>${orgs
              .map((o) => `<li${o.logo ? '' : ' class="is-text"'}>${o.logo ? orgMark(o, { decorative: true }) : ''}<span class="d-with-t"><b>${sep(o.name)}</b><small>${sep(o.rel)}</small></span></li>`)
              .join('')}</ul></div>`
          : ''
      }
      <div class="d-acts">${p.slides ? `<a class="d-slides" href="${p.path}/slides" data-link><span aria-hidden="true">▶</span> 발표 슬라이드로 보기</a>` : ''}<button type="button" class="d-share" data-share><span aria-hidden="true">↗</span> 이 프로젝트 링크 공유</button></div>
    </section>

    ${(() => {
      // 영상은 소개 바로 아래에 — 움직이는 화면이 가장 빨리 알려 준다. 누르기 전에는 받지 않는다(preload none + 표지)
      // 같은 영상의 다른 주소(예: 파일 + YouTube 원본)는 플레이어를 두 번 두지 않고 링크로만
      const same = (v) => /같은 영상/.test(v.caption || '');
      const films = p.videos.filter((v) => !same(v));
      const alts = p.videos.filter(same);
      return films.length
        ? `<section class="d-videos reveal"${films.length > 1 ? ` data-n="${films.length}"${films.some((v) => v.tall) ? ' data-mix' : ''}` : ''}><h2 class="d-h">FILM<sup>${films.length}</sup></h2>${films
            .map((v) => {
              const yt = youtubeId(v.url);
              if (yt) {
                const short = /\/shorts\//.test(v.url);
                return `<figure class="vid${short ? ' is-short' : ''}"><button type="button" class="yt" data-yt="${yt}" aria-label="${esc(v.caption || '영상')} 재생"><img src="https://i.ytimg.com/vi/${yt}/maxresdefault.jpg" srcset="https://i.ytimg.com/vi/${yt}/hqdefault.jpg 480w, https://i.ytimg.com/vi/${yt}/maxresdefault.jpg 1280w" sizes="${short ? '(max-width: 820px) 100vw, 420px' : '(max-width: 1240px) 92vw, 1114px'}" alt="" loading="lazy" /><span class="yt-play" aria-hidden="true">▶</span></button><figcaption>${esc(v.caption)}</figcaption></figure>`;
              }
              const poster = v.poster || p.cover?.src;
              return `<figure class="vid${v.tall ? ' is-tall' : v.wide ? ' is-wide' : ''}"><video src="${esc(v.url)}"${v.w && v.h ? ` style="--ar:${(v.w / v.h).toFixed(3)};aspect-ratio:${v.w}/${v.h}"` : ''} ${poster ? `poster="${esc(poster)}"` : ''} controls muted playsinline preload="none"></video><figcaption>${esc(v.caption)}</figcaption></figure>`;
            })
            .join('')}${alts
            .map((v) => `<p class="vid-alt"><a href="${esc(v.url)}" target="_blank" rel="noopener">${esc(v.caption.replace(/\s*\(같은 영상\)/, ''))} <span>같은 영상</span> <i aria-hidden="true">↗</i></a></p>`)
            .join('')}</section>`
        : '';
    })()}

    ${briefSection(p, awards)}

    ${techSection(p)}

    ${
      awards.length
        ? `<section class="d-awards reveal" data-media='${esc(JSON.stringify(certMedia))}'><h2 class="d-h">AWARDS<sup>${awards.length}</sup></h2><ul class="aw-row">${awards
            .map(
              (a) => `<li class="aw-item" data-tier="${TIER_KEY[a.tier]}">
                ${
                  a.certs.length || a.photo
                    ? `<button type="button" class="aw-sheet" data-cert="${a.at}" aria-label="${esc(a.contest)} ${a.certs.length ? '상장' : '사진'} 크게 보기">${
                        // 시상 사진이 이미 위의 대표 사진이면 월계관 표지로 — 같은 사진을 두 번 크게 보이지 않게
                        !a.certs.length && a.photo.file === coverFile ? certSheet({ ...a, photo: null }) : certSheet(a, { sizes: '(max-width: 599px) 44vw, 240px' })
                      }</button>`
                    : `<div class="aw-sheet">${certSheet(a)}</div>`
                }
                <p class="aw-top"><span class="aw-grade">${LAUREL}${esc(a.grade)}</span><time datetime="${esc(a.date)}">${esc(a.date.replace(/-/g, '.'))}</time></p>
                <h3 class="aw-contest">${hy(esc(a.contest))}</h3>
                ${a.issuer || a.prize ? `<p class="aw-issuer">${issuerLine(a)}</p>` : ''}
              </li>`
            )
            .join('')}</ul></section>`
        : ''
    }

    ${
      story.length && storyShown
        ? `<section class="d-story">${story
            .map(
              (s, k) => `<div class="st-row${s.img ? (s.img.ratio < 0.85 ? ' is-tall' : '') : ' no-img'} reveal">
                ${s.img ? `<button type="button" class="st-media" data-gallery="${gallery.indexOf(s.img)}" aria-label="${esc(s.img.caption)} 크게 보기">${img(s.img, { sizes: `(max-width: 820px) 100vw, ${Math.min(1120, s.img.w || 1120)}px` })}<span class="st-cap">${sep(s.img.caption)}</span></button>` : ''}
                <div class="st-text"><span class="st-label">${pad(k + 1)} — ${esc(s.label)}</span><h3>${sep(s.title)}</h3><p>${sep(s.text)}</p></div>
              </div>`
            )
            .join('')}</section>`
        : ''
    }


    ${
      showGallery
        ? `<section class="d-gallery reveal"><h2 class="d-h">GALLERY<sup>${rest.length}</sup></h2>
          <div class="gal" data-n="${Math.min(rest.length, 3)}">${rest
            .map(
              ({ im, k }) => {
                const gar = Math.min(1.8, Math.max(0.6, im.ratio));
                const sizes = rest.length === 1 ? '(max-width: 820px) 100vw, min(1120px, 92vw)' : `(max-width: 820px) 50vw, ${Math.round(gar * 304)}px`;
                return `<button type="button" class="gal-item" data-gallery="${k}" style="--ar:${gar.toFixed(3)}" aria-label="${esc(im.caption)} 크게 보기">${img(im, { sizes })}<span class="gal-cap">${sep(im.caption)}</span></button>`;
              }
            )
            .join('')}</div></section>`
        : ''
    }

    ${(() => {
      // 이 프로젝트를 다룬 보도: 소식마다 한 덩어리 — 대표 기사(사진 · 날짜 · 제목 · 원문), 아래에 같은 소식을 실은 매체마다
      // 매체 이름 · 그 기사의 제목 · 날짜(원문 링크). 숫자는 기사 수
      const list = storiesOf(p.id);
      const n = list.reduce((t, st) => t + st.items.length, 0);
      return list.length
        ? `<section class="d-press reveal"><h2 class="d-h">IN THE PRESS<sup>${n}</sup></h2><ul class="dp-list">${list
            .map(
              (st) => `<li class="dp-story${st.items.length > 1 ? ' is-many' : ''}"><a class="dp-lead" href="${esc(st.lead.url)}" target="_blank" rel="noopener"><span class="dp-img${st.image ? '' : ' is-text'}">${
                st.image ? `<img src="${esc(st.image.thumb)}" alt="" loading="lazy" decoding="async" />` : `<b>${esc(st.lead.publisher)}</b>`
              }</span><span class="dp-t"><small>${esc(st.lead.publisher)} · ${esc(dot(st.date))}${st.items.length > 1 ? ` · 매체 ${st.outlets}곳` : ''}</small><b>${esc(st.headline)}</b></span><i aria-hidden="true">↗</i></a>${
                st.items.length > 1
                  ? `<ol class="dp-outlets" aria-label="${esc(`같은 소식을 실은 곳 ${st.items.length}건`)}">${st.items
                      .map(
                        (a) =>
                          `<li><a href="${esc(a.url)}" target="_blank" rel="noopener"><span class="dp-pub">${esc(a.publisher)}</span><span class="dp-h">${esc(a.headline)}</span><time datetime="${esc(a.date)}">${esc(dot(a.date))}</time><i aria-hidden="true">↗</i></a></li>`
                      )
                      .join('')}</ol>`
                  : ''
              }</li>`
            )
            .join('')}</ul></section>`
        : '';
    })()}

    ${
      p.links.length
        ? `<section class="d-links reveal"><h2 class="d-h">SOURCE</h2><ul>${p.links
            .map((l) => `<li><a href="${esc(l.url)}" target="_blank" rel="noopener"><span>${esc(l.label)}</span><i aria-hidden="true">↗</i></a></li>`)
            .join('')}</ul></section>`
        : ''
    }

    <nav class="d-next" aria-label="다른 프로젝트">
      <a class="d-prev-link" href="${prev.path}" data-link>← 이전 프로젝트&nbsp;· ${sep(prev.title)}</a>
      <a class="d-next-card" href="${next.path}" data-link>
        <div class="d-next-media">${next.cover ? media(next.cover, { sizes: '100vw' }) : typeCover(next)}</div>
        <span class="d-next-k">다음 프로젝트&nbsp;· ${esc(categoryOf(next.category).ko)}&nbsp;→</span>
        <b class="d-next-t">${sep(next.title)}</b>
      </a>
      <p class="d-next-how">카드를 누르거나 <kbd>←</kbd> <kbd>→</kbd> 키로 이전&nbsp;· 다음 프로젝트</p>
    </nav>
    ${footer()}
  </article>`;
}

// 빌드할 때 미리 써 두는 페이지(vite.config.js — runnerImport로 이 파일을 불러 쓴다): 화면을 켜자마자 스크립트를 기다리지 않고 보인다
export const preKey = (route) => (route.name === 'works' && route.cat !== 'all' ? '' : [route.name, route.id].filter(Boolean).join('/'));
export async function renderPage(route) {
  if (route.id) await loadDetail(route.id);
  const html = { works: () => worksPage('all'), awards: () => awardsPage().html, skills: skillsPage, resume: aboutPage, detail: () => detailPage(byId(route.id)) }[route.name]();
  // 스크립트가 붙기 전에도 보이게: 사진은 받는 대로, 목록의 카드와 첫 구획은 처음부터(스크롤 등장은 그 아래부터)
  let first = route.id ? 1 : Infinity;
  const out = html
    .replace(/<img class="/g, '<img class="is-loaded ')
    .replace(/<img (?!class=)/g, '<img class="is-loaded" ')
    .replace(/class="([^"]*\b(?:reveal|w-item|aw-cell|sk-dcard)\b[^"]*)"/g, (m, c) => (first-- > 0 ? `class="${c} is-in"` : m));
  // 목록의 두 칸짜리 카드는 화면 폭(열 수)에 따라 정해진다 — 첫 그림부터 제자리에 서도록 같은 계산을 HTML 안에서 바로 한다
  const place = route.name === 'works' ? `<script>{const pad=${pad};(${layoutGrid})(document.querySelector('.works-grid'))}</script>` : '';
  return { key: preKey(route), html: out + place };
}

// onPop: 뒤로 가기를 먼저 받을 겹친 창(필름의 목차) — 처리했으면 true
// prepareFilm: 페이지에서 필름으로 갈 때 커튼 뒤에서 기다릴 약속(받기 · 3D 무대) — 준비돼 있으면 null
export function createSite({ lightbox, reducedMotion, onOpen, onClose, onPop, prepareFilm }) {
  const page = document.getElementById('page');
  const curtain = document.getElementById('curtain');
  const curtainLabel = curtain.querySelector('.curtain-label');
  let current = null; // {name, id, cat}
  let filmEntered = false;
  let busy = false; // 커튼이 도는 중(그동안 누른 링크 · 닫기는 queued로 이어서 한다)
  let queued = null; // 커튼이 도는 동안 누른 이동 — 끝나면 이어서(누른 것을 버리지 않는다)
  let vt = null; // 진행 중인 뷰 전환(페이지 ↔ 페이지)
  let heroRO = null; // 상세 히어로 글 높이 재기(페이지를 떠나면 끊는다)
  let heroMediaEl = null; // 스크롤 처리가 매번 찾지 않게 페이지를 열 때 잡아 둔다
  let progressEl = null;
  let stackedHero = false;
  let saveT = 0;
  let observer = null;
  let gridCols = 0;
  let revealTimer = 0;
  let backPending = false; // history.back()을 보냈고 popstate를 기다리는 중
  let pendingPop = false; // 커튼이 도는 동안 들어온 popstate
  let filmOpener = null; // 필름에서 페이지를 연 요소(닫으면 포커스를 돌려준다)
  let glApi = null; // 용어집이 열려 있을 때: 검색 · 목차(glossary.js bindGlossary)

  // 히어로 글 높이만큼 위쪽 사진의 자리를 비운다(제목이 두 줄이 되어도 겹치지 않게)
  const fitHero = () => {
    const hero = page.querySelector('.d-hero');
    const text = page.querySelector('.d-hero-text');
    if (hero && text) hero.style.setProperty('--ht', `${text.offsetHeight}px`);
  };
  // 휴대폰에서 가로 사진 히어로는 글 위에 쌓인다 — 그때는 패럴랙스 없이
  const measureHero = () => (stackedHero = innerWidth <= 820 && !!heroMediaEl?.parentElement.classList.contains('is-land'));
  onResize(() => {
    if (page.hidden) return;
    fitHero();
    measureHero();
    const grid = page.querySelector('.works-grid');
    if (!grid) return;
    const cols = parseInt(getComputedStyle(grid).getPropertyValue('--cols'), 10);
    if (cols !== gridCols) gridCols = layoutGrid(grid);
  });

  // 발표 자료는 따로 떨어져 나갔다(yhkwon2004/wku_portfolio) — 예전 주소(/present · /growth · /history · /growth/detail)와
  // 예전 필름 장면 주소(#growth · #history · #competency · #future)는 필름 처음으로
  const GONE = new Set(['/present', '/growth', '/growth/detail', '/history']);
  const FILM_GONE = new Set(['#growth', '#history', '#competency', '#future']);
  const toFilm = () => {
    history.replaceState(history.state, '', '/');
    return { name: 'film' };
  };
  const parse = () => {
    const path = location.pathname.replace(/\/+$/, '') || '/';
    if (path.toLowerCase() === '/awards') return { name: 'awards' };
    if (path.toLowerCase() === '/glossary') return { name: 'glossary' };
    // 한글 주소 /용어집 → /glossary(Vercel의 redirects가 먼저 받지만, 미리보기 · 다른 서버에서도)
    if (hashOf(path) === '용어집') {
      history.replaceState(history.state, '', `/glossary${location.search}${location.hash}`);
      return { name: 'glossary' };
    }
    if (path.toLowerCase() === '/skills') return { name: 'skills' };
    if (GONE.has(path.toLowerCase())) return toFilm();
    // 프로필은 필름의 소개 장면(한 화면씩)
    if (path.toLowerCase() === '/about') return { name: 'film', scene: 'prologue' };
    if (path === '/' && FILM_GONE.has(location.hash)) return toFilm();
    if (path.toLowerCase() === '/resume') return { name: 'resume' };
    // 발표 슬라이드: /works/<id>/slides(#3 — 세 번째 슬라이드)
    const sl = path.match(/^\/works\/([\w-]+)\/slides$/i);
    if (sl) {
      let id = sl[1].toLowerCase();
      if (ALIAS[id] && byId(ALIAS[id])) {
        id = ALIAS[id];
        history.replaceState(history.state, '', `/works/${id}/slides${location.hash}`);
      }
      return byId(id) ? { name: 'slides', id } : { name: 'works', cat: 'all', missing: true };
    }
    const m = path.match(/^\/works(?:\/([\w-]+))?$/);
    if (!m) return { name: 'film' };
    if (m[1]) {
      let id = m[1].toLowerCase();
      // 합쳐진 프로젝트의 예전 주소는 지금 주소로
      if (ALIAS[id] && byId(ALIAS[id])) {
        id = ALIAS[id];
        history.replaceState(history.state, '', `/works/${id}`);
      }
      return byId(id) ? { name: 'detail', id } : { name: 'works', cat: 'all', missing: true };
    }
    const cat = new URLSearchParams(location.search).get('c');
    const valid = (cat || '').split(',').filter((c) => CATEGORIES.some((x) => x.id === c));
    return { name: 'works', cat: valid.length ? valid.join(',') : 'all' };
  };

  // 커튼: 필름 ↔ 페이지는 제목이 뜨는 영화 같은 커튼(약 1.7초). quick: 뷰 전환이 없는 브라우저의 페이지 ↔ 페이지 — 제목 없이 짧게(0.35초 + 0.4초)
  function sweep(label, between, { quick = false } = {}) {
    if (reducedMotion) return Promise.resolve(between());
    busy = true;
    curtainLabel.textContent = quick ? '' : label || '';
    return new Promise((resolve) => {
      // 커튼이 화면을 덮은 동안 기다릴 일이 있으면(필름 받기 · 3D 무대) 그 자리에서 멈췄다가 이어서 걷는다 — 길어지면 무엇을 기다리는지 적는다
      const mid = () => {
        const wait = between();
        if (!wait?.then) return;
        tl.pause();
        const note = setTimeout(() => {
          curtainLabel.textContent = '3D 장면을 준비하고 있어요';
          gsap.to(curtainLabel, { autoAlpha: 1, y: 0, duration: 0.3 });
        }, 500);
        wait.catch(() => {}).then(() => {
          clearTimeout(note);
          tl.resume();
        });
      };
      const tl = gsap
        .timeline({
          onComplete: () => {
            busy = false;
            resolve();
            // 전환 중에 뒤로/앞으로 가기를 눌렀다면 끝난 뒤 현재 주소로 맞춘다
            if (pendingPop) {
              pendingPop = false;
              queued = null;
              apply(parse(), { restore: history.state });
            } else if (queued) {
              // 커튼이 도는 동안 누른 링크 · 닫기는 버리지 않고 이어서
              const q = queued;
              queued = null;
              q();
            }
          },
        })
        .set(curtain, { visibility: 'visible', yPercent: 100 });
      if (quick)
        tl.to(curtain, { yPercent: 0, duration: 0.35, ease: 'power3.in' })
          .add(mid)
          .to(curtain, { yPercent: -100, duration: 0.4, ease: 'power3.out' });
      else
        tl.to(curtain, { yPercent: 0, duration: 0.55, ease: 'power3.inOut' })
          .fromTo(curtainLabel, { autoAlpha: 0, y: 20 }, { autoAlpha: 1, y: 0, duration: 0.3 }, '-=0.15')
          .add(mid)
          .to(curtainLabel, { autoAlpha: 0, duration: 0.2 }, '+=0.12')
          .to(curtain, { yPercent: -100, duration: 0.6, ease: 'power3.inOut' });
      tl.set(curtain, { visibility: 'hidden' });
    });
  }

  // 페이지 ↔ 페이지(목록 → 프로젝트 → 다음 프로젝트 · 슬라이드 · 뒤로): 뷰 전환으로 옛 페이지가 옅어지는 사이 새 페이지가 살짝 떠오르며
  // 겹쳐 들어온다(0.3초, pages.css). 전환 중에도 누른 링크는 바로 간다(새 전환이 앞 전환을 끝내고 이어 간다).
  // 뷰 전환이 없는 브라우저는 짧은 커튼. ready: 새 페이지가 자리 잡을 때까지(슬라이드의 첫 넘침 재기) 옛 모습을 잠깐 더 보인다
  function morph(label, between, ready) {
    if (reducedMotion) {
      between();
      return Promise.resolve();
    }
    if (!document.startViewTransition) return sweep(label, between, { quick: true });
    const t = document.startViewTransition(async () => {
      between();
      await ready?.();
    });
    vt = t;
    // 다음 전환이 앞 전환을 건너뛰면 ready가 거절된다(AbortError) — 처리하지 않은 거절로 콘솔에 남지 않게
    t.ready.catch(() => {});
    t.finished.catch(() => {}).finally(() => vt === t && (vt = null));
    return t.updateCallbackDone.catch(() => {});
  }

  let pageMedia = [];
  let still = false; // 이번 페이지는 등장 움직임 없이(미리 써 둔 페이지 · 움직임 줄이기)
  let deck = null; // 발표 슬라이드(열려 있을 때만)
  let demos = () => {}; // 움직이는 설명 화면을 멈추고 떼는 함수(ui/demo.js)
  let toc = () => {}; // 상세 페이지의 구역 바로가기를 떼는 함수(ui/toc.js)
  // restore: 뒤로 · 앞으로 가기로 돌아온 기록의 { scroll, focus } — 떠날 때 보던 자리와 누른 카드로
  // deferFit: 전환 안에서 여는 슬라이드 — 첫 넘침 재기를 글꼴이 자리 잡은 뒤에 한 번만(전환이 deck.ready를 기다린다)
  function mount(route, { restore = null, deferFit = false } = {}) {
    clearTimeout(saveT);
    heroRO?.disconnect();
    heroRO = null;
    glApi?.destroy();
    glApi = null;
    pageMedia = [];
    deck?.destroy();
    deck = null;
    demos();
    demos = () => {};
    toc();
    toc = () => {};
    // 맨 위로는 옛 내용에서(이미 배치돼 있다) — 새 내용을 넣은 뒤에 scrollTop을 쓰면 그 자리에서 새 페이지 전체를 배치한다
    // 빌드할 때 HTML에 미리 써 둔 페이지(vite.config.js)로 바로 들어왔으면 그대로 두고 동작만 붙인다 — 다시 그리지 않고, 등장 움직임도 없이.
    // 스크립트가 늦게 온 사이 이미 읽어 내려갔을 수 있으니 그 자리도 지킨다
    const ready = page.dataset.pre === preKey(route);
    if (!ready && !page.hidden && page.scrollTop) page.scrollTop = 0;
    page.classList.toggle('is-deck', route.name === 'slides');
    delete page.dataset.pre;
    still = ready || reducedMotion;
    if (ready) {
      if (route.name === 'awards') pageMedia = awardsPage().media;
    } else if (route.name === 'works') page.innerHTML = worksPage(route.cat);
    else if (route.name === 'slides') page.innerHTML = slidesMod.slidesPage(byId(route.id));
    else if (route.name === 'skills') page.innerHTML = skillsPage();
    else if (route.name === 'resume') page.innerHTML = aboutPage();
    else if (route.name === 'glossary') page.innerHTML = glMod ? glMod.glossaryPage(glossaryData()) : glossaryMissing();
    else if (route.name === 'awards') {
      const a = awardsPage();
      pageMedia = a.media;
      page.innerHTML = a.html;
    } else page.innerHTML = detailPage(byId(route.id));
    page.hidden = false;
    page.classList.remove('is-scrolled'); // 새 페이지는 맨 위 — 위 막대도 투명한 처음 모습으로
    document.body.classList.add('page-open');
    heroMediaEl = page.querySelector('.d-hero-media');
    progressEl = page.querySelector('.pg-progress');
    measureHero();
    bind(route, { deferFit });
    const p = route.name === 'detail' || route.name === 'slides' ? byId(route.id) : null;
    const name = { awards: 'Awards', skills: 'Skills', resume: 'Résumé', glossary: '용어집 Glossary' }[route.name] || 'Works';
    document.title = p ? `${p.title}${route.name === 'slides' ? ' — 발표 슬라이드' : ''} — 권용현 Physical AI Portfolio` : `${name} — 권용현 Physical AI Portfolio`;
    page.focus({ preventScroll: true });
    if (ready && page.scrollTop) onScroll();
    if (route.name === 'slides') return; // 슬라이드의 #3은 슬라이드 번호(덱이 읽는다)
    // 뒤로 · 앞으로 가기로 돌아왔으면 떠날 때 보던 자리와 누른 카드로
    if (restore && (restore.scroll > 0 || restore.focus)) {
      restoreView(restore);
      return;
    }
    // 주소에 자리가 있으면(필름의 이력 항목에서 들어온 경우 등) 그 자리로 — 그림이 자리 잡은 뒤에
    // (브라우저가 스스로 #자리로 옮기는 스크롤 · 글꼴이 늦게 와 줄이 바뀌는 것까지 지나간 뒤 한 번 더 맞춘다)
    if (location.hash) {
      requestAnimationFrame(() => requestAnimationFrame(() => jumpHash(false)));
      setTimeout(() => current === route && jumpHash(false), 420);
    }
  }

  function unmount() {
    clearTimeout(saveT);
    heroRO?.disconnect();
    heroRO = null;
    glApi?.destroy();
    glApi = null;
    heroMediaEl = progressEl = null;
    deck?.destroy();
    deck = null;
    demos();
    demos = () => {};
    toc();
    toc = () => {};
    if (page.scrollTop) page.scrollTop = 0; // 다음에 열 페이지가 맨 위에서(숨긴 동안 스크롤 자리가 남지 않게)
    page.classList.remove('is-deck');
    page.hidden = true;
    page.innerHTML = '';
    observer?.disconnect();
    document.body.classList.remove('page-open');
    document.title = '권용현 — Physical AI Portfolio';
  }

  // 보유 스킬: 기술 펼치기 · 기술 ↔ 근거 프로젝트 강조 · 분야로 건너뛰기
  function bindSkills() {
    const matrix = page.querySelector('.sk-matrix');
    matrix.addEventListener('click', (e) => {
      const b = e.target.closest('.sk-key');
      if (!b) return;
      const open = b.getAttribute('aria-expanded') !== 'true';
      b.setAttribute('aria-expanded', String(open));
      b.parentElement.classList.toggle('is-open', open);
      document.getElementById(b.getAttribute('aria-controls')).hidden = !open;
    });
    // 기술에 올리면 그 기술의 프로젝트가, 프로젝트에 올리면 그 프로젝트를 근거로 둔 기술이 밝아진다
    let lit = null;
    const light = (el) => {
      const item = el?.closest('.sk-item');
      const chip = el?.closest('.sk-proj a');
      const key = (item && item.dataset.p) || chip ? item || chip : null;
      if (key === lit) return;
      if (lit) {
        const old = lit.closest('.sk-sec');
        old.classList.remove('is-lit');
        old.querySelectorAll('.is-hit').forEach((x) => x.classList.remove('is-hit'));
      }
      lit = key;
      if (!lit) return;
      const sec = lit.closest('.sk-sec');
      sec.classList.add('is-lit');
      lit.classList.add('is-hit');
      if (item) {
        const ids = item.dataset.p.split(' ');
        sec.querySelectorAll('.sk-proj a').forEach((a) => a.classList.toggle('is-hit', ids.includes(a.dataset.p)));
      } else sec.querySelectorAll('.sk-item').forEach((li) => li.classList.toggle('is-hit', li.dataset.p.split(' ').includes(chip.dataset.p)));
    };
    // 마우스에서만(터치는 누르면 펼친다)
    matrix.addEventListener('pointerover', (e) => e.pointerType === 'mouse' && light(e.target));
    matrix.addEventListener('pointerleave', () => light(null));
    // 포커스는 키보드로 옮겼을 때만(터치로 누른 버튼이 다른 줄을 계속 흐리게 하지 않게)
    matrix.addEventListener('focusin', (e) => e.target.matches(':focus-visible') && light(e.target));
    matrix.addEventListener('focusout', (e) => !matrix.contains(e.relatedTarget) && light(null));
  }

  // 페이지 안의 한 자리로: 등장 전(아래로 밀린) 위치가 아니라 제자리 기준으로, 위 막대 높이만큼 띄운다.
  // 그 자리를 잠깐 밝혀 어디인지 알린다(이력 항목 등)
  // 아래쪽 구획은 화면에 가까워질 때 그린다(content-visibility: auto — pages.css). 자리를 재고 옮길 때만 모두 그려 정확히 잰다 —
  // 두 그림 뒤에 풀면 그린 크기를 기억한 채(contain-intrinsic-size: auto) 다시 쉬므로 자리가 어긋나지 않는다
  let cvQ = 0;
  function renderAll(fn) {
    page.classList.add('cv-off');
    const r = fn();
    cancelAnimationFrame(cvQ);
    cvQ = requestAnimationFrame(() => {
      cvQ = requestAnimationFrame(() => {
        cvQ = 0;
        page.classList.remove('cv-off');
      });
    });
    return r;
  }
  // 뒤로 · 앞으로 가기: 떠날 때의 스크롤 자리와 누른 카드(초점)로. 그 자리 위 · 화면 안의 구획은 등장 움직임 없이 제자리에
  function restoreView({ scroll = 0, focus = null }) {
    renderAll(() => {
      page.scrollTop = scroll;
      const els = [...page.querySelectorAll('.reveal:not(.is-in), .w-item:not(.is-in), .aw-cell:not(.is-in), .sk-dcard:not(.is-in)')];
      const tops = els.map((el) => el.getBoundingClientRect().top); // 읽기를 모두 먼저
      const shown = els.filter((el, k) => tops[k] < innerHeight);
      shown.forEach((el) => {
        el.style.transition = 'none';
        el.classList.add('is-in');
      });
      if (shown.length) {
        void page.offsetHeight; // 움직임 없이 그 모습으로 정해 둔 뒤에 전환을 되돌린다
        shown.forEach((el) => (el.style.transition = ''));
      }
    });
    const to = focus && page.querySelector(`a[href="${CSS.escape(focus)}"]`);
    to?.focus({ preventScroll: true });
  }
  // 보던 자리를 지금 기록에 적어 둔다(뒤로 · 앞으로 가기로 돌아오면 그 자리로) — 스크롤이 멈추면 · 다른 페이지로 갈 때
  function saveView(extra) {
    clearTimeout(saveT);
    if (!current || page.hidden || current.name === 'slides') return; // 주소창에서 #만 바꾼 기록(state 없음)에도 적는다
    // 커튼이 도는 사이 뒤로 · 앞으로 가기를 눌렀다면 지금 기록은 화면의 페이지 것이 아니다 — 커튼이 끝나면 그 기록의 자리로 돌아가므로 덮어쓰지 않는다
    if (pendingPop) return;
    try {
      history.replaceState({ ...history.state, scroll: Math.round(page.scrollTop), ...extra }, '');
    } catch {
      // 기록 쓰기가 너무 잦으면 브라우저가 막는다 — 다음 기회에
    }
  }
  function jumpTo(to, smooth = true) {
    if (!to) return;
    // 등장 전이거나 막 등장하는 중인 구획은 움직임 없이 제자리에 세운 뒤 잰다(아래로 밀린 만큼 어긋나지 않게)
    const rv = to.closest('.reveal');
    if (rv) {
      rv.style.transition = 'none';
      rv.classList.add('is-in');
      void rv.offsetWidth;
      rv.style.transition = '';
    }
    const y = renderAll(() => to.getBoundingClientRect().top - new DOMMatrix(getComputedStyle(to).transform).m42 + page.scrollTop);
    // 위 막대 아래에 화면 폭 가득 붙는 줄(용어집의 휴대폰 검색 줄 — [data-stick])이 있으면 그 높이만큼 더 띄운다
    const stick = page.querySelector('[data-stick]');
    const extra = stick && stick.offsetWidth > page.clientWidth * 0.8 && getComputedStyle(stick).position === 'sticky' ? stick.offsetHeight : 0;
    page.scrollTo({ top: Math.max(0, y - page.querySelector('.pg-bar').offsetHeight - 10 - extra), behavior: smooth && !reducedMotion ? 'smooth' : 'auto' });
    (to.querySelector('[tabindex="-1"]') || to).focus({ preventScroll: true });
    to.classList.remove('is-hit');
    void to.offsetWidth;
    to.classList.add('is-hit');
  }
  // 주소의 #자리(/awards#y2025 · /skills#… )로
  const jumpHash = (smooth) => {
    const id = hashOf(location.hash);
    if (!id) return;
    glApi?.show(id); // 용어집: 걸러 보는 중이라 그 용어가 숨어 있으면 먼저 전체로
    jumpTo(page.querySelector(`#${CSS.escape(id)}`), smooth);
  };
  // 용어집 안에서 뒤로 · 앞으로 가기(/glossary#a → #b): 같은 페이지이므로 다시 그리지 않고, 그 기록의 스크롤 자리로(없으면 그 용어로)
  const glossaryPop = (st) => {
    const id = hashOf(location.hash);
    if (id) glApi?.show(id);
    if (st && typeof st.scroll === 'number') restoreView({ scroll: st.scroll, focus: st.focus || null });
    else if (id) jumpHash(false);
    else page.scrollTo({ top: 0 });
  };



  function bind(route, { deferFit = false } = {}) {
    // 이미지 로드 페이드
    page.querySelectorAll('img').forEach((im) => {
      if (im.complete) im.classList.add('is-loaded');
      else im.addEventListener('load', () => im.classList.add('is-loaded'), { once: true });
    });
    if (route.name === 'slides') {
      deck = slidesMod.createDeck(page.querySelector('.pg-slides'), { reducedMotion, onExit: exitDeck, deferFit });
      return;
    }
    // 스크롤 등장
    observer?.disconnect();
    observer = new IntersectionObserver(
      (entries) =>
        entries.forEach((e) => {
          if (e.isIntersecting) {
            e.target.classList.add('is-in');
            observer.unobserve(e.target);
          }
        }),
      { root: page, rootMargin: '0px 0px -8% 0px', threshold: 0.08 }
    );
    page.querySelectorAll('.reveal, .w-item, .aw-cell, .sk-dcard').forEach((el) => observer.observe(el));
    demos();
    demos = bindDemos(page, { reduced: reducedMotion, scroller: page });
    toc();
    toc = route.name === 'detail' ? bindToc(page, { reduced: reducedMotion }) : () => {};
    // 상장 크게 보기(수상 아카이브 · 상세의 수상 칸)
    const certs = route.name === 'awards' ? pageMedia : JSON.parse(page.querySelector('.d-awards')?.dataset.media || '[]');
    // 수상 아카이브: 라이트박스도 화면에 보이는 순서(해마다 높은 등급부터)대로, 걸러 보는 중이면 보이는 수상만 넘긴다
    const showCert = (b) => {
      if (route.name !== 'awards') return lightbox.show({ media: certs }, +b.dataset.cert, b);
      const media = [];
      let at = 0;
      page.querySelectorAll('.aw-year .aw-cell:not(.is-out) [data-cert]').forEach((x) => {
        if (x === b) at = media.length;
        media.push(...certs.slice(+x.dataset.cert, +x.dataset.cert + +x.dataset.n));
      });
      lightbox.show({ media }, at, b);
    };
    page.querySelectorAll('[data-cert]').forEach((b) => b.addEventListener('click', () => showCert(b)));

    if (route.name === 'awards') {
      const sum = page.querySelector('.aw-sum');
      sum.addEventListener('click', (e) => {
        const b = e.target.closest('button[data-g]');
        if (!b) return;
        const g = b.getAttribute('aria-pressed') === 'true' && b.dataset.g !== 'all' ? 'all' : b.dataset.g;
        sum.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String(x.dataset.g === g)));
        sum.classList.toggle('is-filtered', g !== 'all');
        const keep = (li) => (g === 'all' ? true : g === 'project' ? li.hasAttribute('data-p') : li.dataset.g === g);
        const shown = [];
        page.querySelectorAll('.aw-year').forEach((sec) => {
          const cells = [...sec.querySelectorAll('.aw-cell')];
          cells.forEach((li) => li.classList.toggle('is-out', !keep(li)));
          const vis = cells.filter((li) => !li.classList.contains('is-out'));
          sec.hidden = !vis.length;
          sec.querySelector('.aw-y sup').textContent = pad(vis.length);
          shown.push(...vis);
        });
        // 안내 줄도 지금 보이는 것을 말한다 — 다시 누르면 전체로 돌아간다는 것까지
        const guide = page.querySelector('.aw-guide');
        if (guide) {
          guide.dataset.all ??= guide.innerHTML;
          const label = sum.querySelector(`button[data-g="${g}"] span`)?.textContent || '';
          guide.innerHTML = g === 'all' ? guide.dataset.all : `<b>${esc(label)} ${shown.length}건</b>만 보는 중&nbsp;— 같은 칸을 한 번 더 누르면 전체로`;
        }
        // 남은 카드는 CSS 등장 전환을 처음부터 다시 — 앞쪽 몇 장은 차례로
        shown.forEach((li, k) => {
          li.classList.remove('is-in');
          li.style.transitionDelay = reducedMotion ? '' : `${Math.min(k, 10) * 45}ms`;
        });
        void page.offsetHeight;
        shown.forEach((li) => li.classList.add('is-in'));
        clearTimeout(revealTimer);
        revealTimer = setTimeout(() => shown.forEach((li) => (li.style.transitionDelay = '')), 1600);
      });
      // 끝나면 인라인 값을 지워 버튼의 CSS(걸러 볼 때 흐려짐 · 호버 들림)가 다시 듣게
      if (!still)
        gsap.fromTo(page.querySelectorAll('.works-title, .pg-tabs a, .aw-sum > button'), { autoAlpha: 0, y: 30 }, { autoAlpha: 1, y: 0, duration: 0.8, stagger: 0.04, ease: 'expo.out', delay: 0.2, clearProps: 'opacity,visibility,transform' });
    } else if (route.name === 'works') {
      const grid = page.querySelector('.works-grid');
      gridCols = layoutGrid(grid);
      page.querySelector('.chips').addEventListener('click', (e) => {
        const b = e.target.closest('button[data-cat]');
        if (!b) return;
        const cat = b.dataset.cat;
        page.querySelectorAll('.chips button').forEach((x) => {
          x.classList.toggle('is-on', x === b);
          x.setAttribute('aria-pressed', String(x === b));
        });
        const items = [...page.querySelectorAll('.w-item')];
        items.forEach((li) => li.classList.toggle('is-out', cat !== 'all' && li.dataset.cat !== cat));
        gridCols = layoutGrid(grid);
        history.replaceState(history.state, '', cat === 'all' ? '/works' : `/works?c=${cat}`);
        if (!reducedMotion) gsap.fromTo(items.filter((li) => !li.classList.contains('is-out')), { autoAlpha: 0, y: 24 }, { autoAlpha: 1, y: 0, duration: 0.5, stagger: 0.03, ease: 'power3.out' });
      });
      if (!still) gsap.fromTo(page.querySelectorAll('.works-title, .pg-tabs a, .chips button'), { autoAlpha: 0, y: 30 }, { autoAlpha: 1, y: 0, duration: 0.8, stagger: 0.04, ease: 'expo.out', delay: 0.2 });
    } else if (route.name === 'resume') {
      page.querySelector('[data-print]')?.addEventListener('click', () => print());
      page.querySelectorAll('[data-copy]').forEach((b) =>
        b.addEventListener('click', async () => flash((await copyText(b.dataset.copy)) ? `이메일 주소를 복사했어요 — ${b.dataset.copy}` : '복사하지 못했어요'))
      );
      if (!still)
        gsap.fromTo(page.querySelectorAll('.works-title, .pg-tabs a, .ab-who > *, .ab-act > *, .ab-nums > div'), { autoAlpha: 0, y: 30 }, { autoAlpha: 1, y: 0, duration: 0.8, stagger: 0.035, ease: 'expo.out', delay: 0.2, clearProps: 'opacity,visibility,transform' });
    } else if (route.name === 'skills') {
      bindSkills();
      if (!still)
        gsap.fromTo(page.querySelectorAll('.works-title, .pg-tabs a, .sk-lead, .sk-sum > div'), { autoAlpha: 0, y: 30 }, { autoAlpha: 1, y: 0, duration: 0.8, stagger: 0.04, ease: 'expo.out', delay: 0.2, clearProps: 'opacity,visibility,transform' });
    } else if (route.name === 'glossary') {
      // 검색 · 분야 칩 · 목차(glossary.js). Enter로 고른 용어는 다른 용어 링크처럼 주소에 #id를 남긴다(뒤로 가기로 돌아옴)
      if (glMod && glossaryData()) glApi = glMod.bindGlossary(page, glossaryData(), { go: (id) => navigate(`/glossary#${id}`), flash, copyText });
      // 주소에 #용어가 있으면 머리는 움직이지 않는다(곧 그 용어로 옮기므로)
      if (!still && !location.hash)
        gsap.fromTo(page.querySelectorAll('.works-title, .pg-tabs a, .gl-lead, .gl-sum > div, .gl-chips button'), { autoAlpha: 0, y: 30 }, { autoAlpha: 1, y: 0, duration: 0.8, stagger: 0.03, ease: 'expo.out', delay: 0.2, clearProps: 'opacity,visibility,transform' });
    } else {
      const p = byId(route.id);
      const media = detailImages(p).map((im) => ({ type: 'image', src: im.src, caption: im.caption }));
      page.querySelectorAll('[data-gallery]').forEach((b) =>
        b.addEventListener('click', () => lightbox.show({ media }, +b.dataset.gallery, b))
      );
      // 기술 노트의 풀이 그림: 그림끼리 넘기며 크게(그래프는 밝은 종이 위에)
      // 휴대폰 폭에서는 글자를 키운 그래프(figure.sm)로 — 누를 때의 화면 폭으로 고른다
      page.querySelectorAll('[data-tfig]').forEach((b) =>
        b.addEventListener('click', () => lightbox.show({ media: techMedia(p, matchMedia(SMALL_FIG).matches) }, +b.dataset.tfig, b))
      );
      page.querySelectorAll('[data-yt]').forEach((b) => {
        // 썸네일을 못 받으면(막힌 망) 깨진 그림 대신 재생 단추만 남긴다
        const img = b.querySelector('img');
        const drop = () => img.remove();
        if (img) img.complete && !img.naturalWidth ? drop() : img.addEventListener('error', drop, { once: true });
        // 큰 썸네일이 없는 영상은 YouTube가 120px 빈 그림을 준다 — 그때는 보통 크기로
        img?.addEventListener('load', () => img.naturalWidth <= 120 && img.src.includes('maxres') && (img.removeAttribute('srcset'), (img.src = img.src.replace('maxresdefault', 'hqdefault'))), { once: true });
        b.addEventListener('click', () => {
          b.outerHTML = `<iframe class="yt-frame" src="https://www.youtube-nocookie.com/embed/${b.dataset.yt}?autoplay=1&rel=0" title="YouTube" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe>`;
        });
      });
      const heroMedia = page.querySelectorAll('.d-hero-media > *');
      if (heroMedia.length && !still) gsap.fromTo(heroMedia, { scale: 1.12 }, { scale: 1, duration: 2.2, ease: 'expo.out' });
      fitHero();
      document.fonts?.ready.then(fitHero);
      const heroText = page.querySelector('.d-hero-text');
      // 페이지를 떠나면(unmount · 다음 mount) 끊는다 — 프로젝트를 넘길 때마다 쌓이지 않게
      if (heroText && 'ResizeObserver' in window) (heroRO = new ResizeObserver(fitHero)).observe(heroText);
      if (!still) gsap.fromTo(page.querySelectorAll('.d-hero-text > *'), { autoAlpha: 0, y: 36 }, { autoAlpha: 1, y: 0, duration: 1, stagger: 0.08, ease: 'expo.out', delay: 0.25 });
    }
    page.querySelectorAll('[data-close]').forEach((b) => b.addEventListener('click', close));
    // 보기 전환 탭이 옆으로 넘치는 좁은 화면: 지금 페이지의 탭(맨 끝의 용어집 등)이 잘리지 않게 그 탭까지 밀어 둔다
    const tabRow = page.querySelector('.pg-tabs');
    const onTab = tabRow?.querySelector('.is-on');
    if (onTab && tabRow.scrollWidth > tabRow.clientWidth + 1) {
      const d = onTab.getBoundingClientRect().right - tabRow.getBoundingClientRect().right;
      if (d > 0) tabRow.scrollLeft += d + 6;
    }
    // 분야 카드 · 자격 줄 · 연도 칩: 페이지 안의 그 구획으로(주소는 그대로)
    page.querySelectorAll('[data-jump]').forEach((a) =>
      a.addEventListener('click', (e) => {
        const to = page.querySelector(a.getAttribute('href'));
        if (!to) return;
        e.preventDefault();
        jumpTo(to);
      })
    );
    // 링크 공유: 프로젝트는 그 프로젝트 주소, 프로필은 프로필 주소
    const p = route.name === 'detail' ? byId(route.id) : null;
    const share = p
      ? { title: `${p.title} — 권용현 Physical AI`, text: p.oneLiner, url: `${location.origin}${p.path}` }
      : { title: `${profile.name} — ${profile.role}`, text: profile.roleKo, url: `${location.origin}${location.pathname}` };
    page.querySelectorAll('[data-share]').forEach((b) => b.addEventListener('click', () => shareLink(share)));
  }

  // restore: 뒤로 · 앞으로 가기로 온 기록(history.state) — 그 페이지를 떠날 때 적어 둔 스크롤 자리 · 초점
  async function apply(route, { animate = true, restore = null } = {}) {
    // 발표 슬라이드: 모듈을 받은 뒤에 — 받는 사이 주소가 바뀌었으면(뒤로 가기 등) 이 이동은 버린다
    if (route.name === 'slides' && !slidesMod) {
      const at = location.pathname;
      try {
        await loadSlides();
      } catch {
        // 받지 못하면: 새 배포로 조각 이름이 바뀐 것이면 그 주소를 새로 연다. 연결이 끊겼으면 프로젝트 페이지로 — 같은 내용이 있다
        if (location.pathname !== at) return;
        if (animate && navigator.onLine) return location.reload();
        history.replaceState(history.state, '', `/works/${route.id}`);
        route = { name: 'detail', id: route.id };
      }
      if (location.pathname !== at && route.name === 'slides') return;
    }
    // 프로젝트(상세 · 슬라이드)는 그 본문(요약 전문 · 기술 노트 · 알고리즘)을 받은 뒤에.
    // 받지 못하면(새 배포로 조각 이름이 바뀜) 그 주소를 새로 불러온다 — HTML에 본문이 다 들어 있다. 오프라인이거나 바로 들어온 길이면 기본 기록만으로 연다
    const bodyId = (route.name === 'detail' || route.name === 'slides') && byId(route.id)?.id;
    if (bodyId && !detailReady(bodyId)) {
      const at = location.pathname;
      const ok = await loadDetail(bodyId).then(
        () => true,
        () => false
      );
      if (location.pathname !== at) return;
      if (!ok && animate && navigator.onLine) return location.reload();
    }
    // 용어집: 화면 모듈과 본문 데이터를 받은 뒤에 — 받는 사이 주소가 바뀌었으면 이 이동은 버린다(받지 못하면 상세처럼 새로 열고, 오프라인이면 다시 불러오기 안내)
    if (route.name === 'glossary' && !(glMod && glossaryReady())) {
      const at = location.pathname;
      const ok = await warmGlossary().then(
        () => true,
        () => false
      );
      if (location.pathname !== at) return;
      if (!ok && animate && navigator.onLine) return location.reload();
    }
    if (lightbox.open) lightbox.close('history'); // 주소가 바뀌며 닫힌다(연 기록은 이미 뒤에 있다)
    // 없는 프로젝트 주소는 아카이브 주소로 바로잡는다
    if (route.missing) {
      history.replaceState(history.state, '', '/works');
      flash('찾는 프로젝트가 없어 전체 목록을 보여 드려요');
    }
    if (current && route.name === current.name && route.id === current.id && route.cat === current.cat) {
      if (route.name === 'glossary') glossaryPop(restore);
      return;
    }
    const prev = current;
    current = route.name === 'film' ? null : route;
    toTop.classList.remove('is-on');
    if (route.name === 'film') {
      // 필름의 한 장면으로 가는 주소(/about)는 필름 주소(/#prologue)로 바꿔 둔다
      if (route.scene) history.replaceState(history.state, '', `/${location.search}#${route.scene}`);
      if (!prev) return onClose?.(route);
      const back = () => {
        const leave = () => {
          unmount();
          onClose?.(route);
          if (filmOpener?.isConnected) filmOpener.focus({ preventScroll: true });
          filmOpener = null;
        };
        const wait = prepareFilm?.();
        // 필름을 받는 사이 다른 페이지를 열었으면(움직임 줄이기에서는 막이 없어 링크가 눌린다) 그 페이지를 둔다
        return wait ? wait.then(() => current || leave()) : leave();
      };
      if (animate) await sweep('', back);
      else await back();
      return;
    }
    const label = route.name === 'detail' || route.name === 'slides' ? byId(route.id).title : route.name === 'resume' ? 'RÉSUMÉ' : route.name.toUpperCase();
    // 필름 → 페이지는 영화 같은 커튼, 페이지 → 페이지는 짧은 겹침 전환(morph)
    const between = !animate ? 'none' : prev ? 'morph' : 'curtain';
    const doMount = () => {
      onOpen?.(route);
      mount(route, { restore, deferFit: between !== 'none' });
    };
    if (between === 'morph') await morph(label, doMount, () => deck?.ready);
    else if (between === 'curtain') await sweep(label, doMount);
    else doMount();
  }

  // from: 누른 링크(돌아왔을 때 초점을 돌려줄 카드 — Safari는 링크를 눌러도 초점을 주지 않는다)
  function navigate(href, { replace = false, from = null } = {}) {
    // 커튼이 도는 중이면 끝난 뒤에 이어서 · 겹친 창이 연 기록을 되돌리는 중이면 그 뒤에(누른 것을 버리지 않는다)
    if (busy) {
      queued = () => navigate(href, { replace, from });
      return;
    }
    const settling = overlaySettled();
    if (settling) {
      settling.then(() => navigate(href, { replace, from }));
      return;
    }
    const url = new URL(href, location.origin);
    if (url.pathname + url.search === location.pathname + location.search) {
      // 같은 페이지 안의 다른 자리(#)
      if (url.hash && current) {
        // 용어집의 용어 사이를 오가는 것은 새 기록으로(뒤로 가기로 읽던 용어 · 자리로 돌아온다) — 떠나는 기록에 보던 자리를 적어 두고
        if (current.name === 'glossary' && url.hash !== location.hash) {
          saveView();
          clearTimeout(saveT);
          history.pushState({ app: true, depth: (history.state?.depth || 1) + 1, fromFilm: false, from: location.pathname }, '', url.pathname + url.search + url.hash);
        } else history.replaceState(history.state, '', url.pathname + url.search + url.hash);
        jumpHash(true);
      }
      return;
    }
    // 지금 기록을 바꿔 쓰면(replace) 그 기록이 어디서 왔는지는 그대로 — 필름 덱에서 연 슬라이드를 프로젝트 페이지로 바꿔도 닫으면 필름으로
    const keep = replace && history.state?.app && url.pathname !== '/';
    // depth: 필름에서 몇 단계 들어왔는지(닫기 버튼이 필름으로 바로 돌아가도록)
    const depth = keep ? history.state.depth : url.pathname === '/' ? 0 : current ? (history.state?.app ? history.state.depth : 1) + 1 : 1;
    // fromFilm: 바로 앞 기록이 필름일 때만 닫기에서 history.back()을 쓴다
    const fromFilm = keep ? !!history.state.fromFilm : !current && url.pathname !== '/';
    if (fromFilm && !keep) filmOpener = document.activeElement;
    // from: 바로 앞 주소 — 발표 슬라이드를 닫으면 그 프로젝트 페이지에서 열었을 때만 뒤로 가기
    const state = { app: true, depth, fromFilm, from: keep ? history.state.from : current ? location.pathname : '/' };
    // 떠나는 페이지의 기록에 보던 자리와 누른 링크를 적어 둔다(뒤로 가기로 돌아오면 그대로)
    if (!replace && current) {
      const a = from || document.activeElement?.closest?.('a[href]');
      saveView({ focus: a && page.contains(a) ? a.getAttribute('href') : null });
    }
    clearTimeout(saveT);
    if (replace) history.replaceState(state, '', url.pathname + url.search + url.hash);
    else history.pushState(state, '', url.pathname + url.search + url.hash);
    apply(parse());
  }

  function close() {
    if (busy) {
      queued = close;
      return;
    }
    if (backPending) return; // 두 번 눌러 포트폴리오 밖으로 나가지 않게
    // 필름에서 한 단계 들어왔다면 뒤로 가기, 아니면 필름으로 새로 이동
    if (filmEntered && history.state?.fromFilm) {
      backPending = true;
      setTimeout(() => (backPending = false), 1500);
      history.back();
    } else navigate('/');
  }

  // 발표 슬라이드 닫기 — how: 'page'(← 프로젝트 페이지 · 마지막 장의 프로젝트 페이지 링크) · 'esc'(Esc 키).
  // 그 프로젝트 페이지에서 열었으면 둘 다 뒤로 가기. 필름 덱의 '슬라이드'에서 열었으면 Esc는 뒤로 가기(발표하던 장면 · 카드로),
  // 단추 · 링크는 이름 그대로 프로젝트 페이지로 — 이 기록을 바꿔 써서, 그 페이지를 닫으면 필름으로 돌아간다
  function exitDeck(how = 'esc') {
    if (busy || backPending || current?.name !== 'slides') return;
    const to = `/works/${current.id}`;
    if (history.state?.from === to || (how === 'esc' && filmEntered && history.state?.fromFilm)) {
      backPending = true;
      setTimeout(() => (backPending = false), 1500);
      history.back();
    } else navigate(to, { replace: true });
  }

  // 화살표 키를 스스로 쓰는 곳: 입력 칸 · 코드 칸(pre — 옆으로 스크롤해 읽는다) · 키보드로 고른 스크롤 칸(tabindex=0) · 영상,
  // 그리고 옆으로 스크롤되는 칸 안 — 그곳에 초점이 있으면 ← → 로 프로젝트를 넘기지 않는다
  const ownsArrows = (el) => {
    if (!el?.closest || el === page) return false;
    if (el.closest('input, textarea, select, [contenteditable=""], [contenteditable="true"], pre, [tabindex="0"], video, audio, iframe, [role="slider"]')) return true;
    for (let n = el; n && n !== page; n = n.parentElement) if (n.scrollWidth > n.clientWidth + 2 && /(auto|scroll)/.test(getComputedStyle(n).overflowX)) return true;
    return false;
  };

  // 맨 위로 버튼(페이지가 길어 한참 내려왔을 때만)
  const toTop = document.createElement('button');
  toTop.type = 'button';
  toTop.className = 'to-top';
  toTop.setAttribute('aria-label', '맨 위로');
  toTop.innerHTML = '<span aria-hidden="true">↑</span>';
  document.body.appendChild(toTop);
  toTop.addEventListener('click', () => {
    page.scrollTo({ top: 0, behavior: reducedMotion ? 'auto' : 'smooth' });
    page.focus({ preventScroll: true });
  });

  // 히어로 패럴랙스 · 읽은 만큼 차는 막대 · 맨 위로 버튼(리스너는 하나만) — 그림마다 한 번(rAF), 요소는 페이지를 열 때 잡아 둔 것으로.
  // 읽은 만큼 차는 막대는 스크롤에 묶인 CSS 애니메이션이 되는 브라우저에서는 CSS가(pages.css — 메인 스레드가 바빠도 스크롤과 함께) 맡는다
  const cssProgress = !!window.CSS?.supports?.('animation-timeline: --pg');
  let scrollQ = 0;
  const onScroll = () => {
    scrollQ = 0;
    const y = page.scrollTop;
    if (!cssProgress && progressEl) {
      const max = page.scrollHeight - page.clientHeight;
      progressEl.style.setProperty('--sp', max > 0 ? (y / max).toFixed(4) : '0');
    }
    toTop.classList.toggle('is-on', !!current && y > innerHeight * 1.2);
    page.classList.toggle('is-scrolled', y > 40);
    if (heroMediaEl && !reducedMotion && !stackedHero && y < innerHeight * 1.2) heroMediaEl.style.transform = `translate3d(0, ${y * 0.35}px, 0)`;
  };
  page.addEventListener(
    'scroll',
    () => {
      if (!scrollQ) scrollQ = requestAnimationFrame(onScroll);
      clearTimeout(saveT);
      saveT = setTimeout(saveView, 250);
    },
    { passive: true }
  );

  // 슬라이드로 가는 단추에 손이 가면 모듈을 미리 받아 둔다(누르면 바로 열리게)
  // 프로젝트로 가는 링크도 그 본문을 미리 받아 둔다
  const warmLink = (e) => {
    if (e.target.closest?.('a[href^="/glossary"]') && !(glMod && glossaryReady())) warmGlossary().catch(() => {});
    const a = e.target.closest?.('a[href^="/works/"]');
    if (!a) return;
    const href = a.getAttribute('href');
    if (href.endsWith('/slides')) loadSlides().catch(() => {});
    loadDetail(href.split('/')[2]).catch(() => {});
  };
  document.addEventListener('pointerover', warmLink, { passive: true });
  document.addEventListener('focusin', warmLink);
  document.addEventListener('touchstart', warmLink, { passive: true });
  // 내부 링크 가로채기
  document.addEventListener('click', (e) => {
    const a = e.target.closest('a[data-link]');
    if (!a || e.metaKey || e.ctrlKey || e.shiftKey || e.button !== 0) return;
    const href = a.getAttribute('href');
    if (!href || isExternal(href)) return;
    e.preventDefault();
    navigate(href, { from: a });
  });
  addEventListener('popstate', () => {
    // 겹친 창(크게 보기 · 목차)이 열려 있으면 뒤로 가기는 그 창만 닫는다(그 창이 되돌린 기록도 여기서 끝난다)
    if (lightbox.pop?.() || onPop?.()) return;
    clearTimeout(saveT);
    backPending = false;
    if (busy) {
      pendingPop = true;
      return;
    }
    apply(parse(), { restore: history.state });
  });
  // #만 다른 기록 사이의 이동(/glossary#a → #b — 주소창 · 뒤로 · 앞으로 가기): 브라우저가 popstate 뒤에 그 요소를 맨 위(위 막대 밑)로
  // 옮긴다 — hashchange에서 다시 맞춘다. 보던 자리가 적힌 기록은 그 자리로, 아니면 그 용어를 위 막대 아래로(제목에 초점)
  addEventListener('hashchange', () => {
    if (!current || busy || current.name === 'slides' || page.hidden) return;
    const st = history.state;
    if (typeof st?.scroll === 'number') {
      if (Math.abs(page.scrollTop - st.scroll) > 1) restoreView({ scroll: st.scroll });
    } else jumpHash(false);
  });

  return {
    initial: (() => {
      // 프로필 · 이력 주소로 바로 들어오면 필름 주소의 그 장면으로(부팅 뒤 그 장면에서 시작)
      const r = parse();
      if (r.name === 'film' && r.scene) history.replaceState(history.state, '', `/${location.search}#${r.scene}`);
      return r;
    })(),
    start(route) {
      if (route.name === 'film') return;
      // 바로 들어온 페이지도 깊이 1로 기록해 두면 그 안에서 이동한 뒤 닫기가 필름으로 간다
      history.replaceState({ app: true, depth: 1, fromFilm: false }, '', location.pathname + location.search + location.hash);
      apply(route, { animate: false });
    },
    markFilm() {
      filmEntered = true;
    },
    navigate,
    close,
    get open() {
      return !!current;
    },
    get busy() {
      return busy;
    },
    key(e) {
      if (!current) return busy; // 닫히는 커튼 동안에는 필름 단축키를 막는다
      // 발표 슬라이드: Esc는 프로젝트 페이지로, 나머지 키는 덱이(← → PageUp PageDown Space Home End F)
      if (current.name === 'slides') {
        if (busy || lightbox.open) return true;
        if (e.key === 'Escape') exitDeck('esc');
        else deck?.key(e);
        return true;
      }
      if (e.key === 'Escape') {
        close();
        return true;
      }
      // 용어집: / 키로 검색 칸에(입력 칸 · 코드 칸이 아닐 때)
      if (current.name === 'glossary' && e.key === '/' && !ownsArrows(e.target) && glApi) {
        e.preventDefault();
        glApi.focusSearch();
        return true;
      }
      // 프로젝트 페이지: ← → 로 이전 · 다음 프로젝트(라이트박스 · 입력 칸 · 코드 칸 · 옆으로 스크롤되는 칸에서는 그 칸이 키를 쓴다)
      if (current.name === 'detail' && !lightbox.open && !ownsArrows(e.target) && (e.key === 'ArrowRight' || e.key === 'ArrowLeft')) {
        page.querySelector(e.key === 'ArrowRight' ? '.d-next-card' : '.d-prev-link')?.click();
        return true;
      }
      return true; // 페이지가 열려 있으면 필름 단축키를 막는다
    },
  };
}
