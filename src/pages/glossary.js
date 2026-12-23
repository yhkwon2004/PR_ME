// 용어집(/glossary) — 프로젝트 기록에 나오는 전공 용어를 원리 → 수식 → 예시 → 이 포트폴리오에서 쓰인 곳 → 이어진 용어 → 참고 문헌 순서로.
// 이 모듈과 glossary.css는 용어집 주소에서만 받는다(site.js가 import()로 — 본문 데이터 glossary.json도 그때). 필름 첫 화면의 짐을 늘리지 않게.
//
// 화면: 머리(제목 · 탭 · 한 줄 목적 · 수치 · 분야 칩) → 찾기(검색 · 목차: 분야별 | 가나다순) | 용어(분야마다 구획, 용어마다 /glossary#<id>).
// 넓은 화면은 왼쪽에 찾기 · 목차가 붙어 따라오고, 좁은 화면은 위에 검색 줄이 붙고 목차는 '목차' 단추로 펼친다.
// 글 표기는 알고리즘 · 구현과 같다(ui/algo.js mark — $수식$ · **굵게** · `코드`), 식은 학술지처럼 번호를 붙인 종이 상자.
import '../styles/glossary.css';
import { esc, pad, sep, kicker, bar, tabs, footer } from './site.js';
import { mark, script } from '../ui/algo.js';
import { byId, categoryOf } from '../data/projects.js';
import { GL_CATS, termLabel } from '../data/glossary.js';

// 본문 글: 표기(mark)에 더해 가운뎃점 · 줄표가 줄 맨 앞에 서지 않게, 닫는 괄호 · %와 뒤따르는 조사가 떨어지지 않게(site.js tsep과 같은 규칙)
const gm = (s = '') =>
  mark(s)
    .replace(/ ([·—–→]) /g, '&nbsp;$1 ')
    .replace(/([)%])(?=[가-힣])/g, '$1&#8288;');
// 번호 붙은 식: 식 전체를 수식 글꼴로($ 표시는 떼고) — 길면 상자 안에서 줄을 바꾼다
const eq = (m = '') => script(esc(m).replace(/\$/g, ''));
const host = (url) => {
  try {
    return new URL(url).hostname.replace(/^www\./, '');
  } catch {
    return '';
  }
};

// 가나다 목차: 첫 글자의 초성(된소리는 예사소리 칸으로) · 로마자는 대문자 · 숫자는 한 칸
const CHO = 'ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ';
const PLAIN = { ㄲ: 'ㄱ', ㄸ: 'ㄷ', ㅃ: 'ㅂ', ㅆ: 'ㅅ', ㅉ: 'ㅈ' };
const initialOf = (s) => {
  const c = s.trim().charAt(0);
  const k = c.charCodeAt(0) - 0xac00;
  if (k >= 0 && k < 11172) {
    const ch = CHO[Math.floor(k / 588)];
    return PLAIN[ch] || ch;
  }
  if (/[0-9]/.test(c)) return '0–9';
  if (/[A-Za-z]/.test(c)) return c.toUpperCase();
  return '#';
};
// 초성으로 찾기(ㅋㅁ → 칼만 필터): 한글 음절은 초성으로, 나머지는 그대로
const choOf = (s) =>
  [...s]
    .map((c) => {
      const k = c.charCodeAt(0) - 0xac00;
      return k >= 0 && k < 11172 ? CHO[Math.floor(k / 588)] : c;
    })
    .join('');
const norm = (s = '') => s.normalize('NFC').toLowerCase().replace(/[$*`]/g, '').replace(/\s+/g, ' ').trim();
const KO = new Intl.Collator('ko');

const k = (ko, en) => `<h4 class="gl-k"><span>${ko}</span><em lang="en">${en}</em></h4>`;

function termHtml(e, no) {
  const cat = GL_CATS.find((c) => c.id === e.cat);
  const uses = e.uses.map((u) => ({ ...u, p: byId(u.project) })).filter((u) => u.p);
  return `<article class="gl-term" id="${esc(e.id)}" data-gc="${esc(e.cat)}" aria-labelledby="gl-h-${esc(e.id)}">
    <header class="gl-th">
      <p class="gl-tk"><span class="gl-tcat">${esc(cat?.short || e.cat)}</span><span class="gl-tno">${pad(no)}</span><button type="button" class="gl-copy" data-copy-term="${esc(e.id)}" aria-label="${esc(`${e.term} — 이 용어로 바로 오는 링크 복사`)}"><span aria-hidden="true">#</span> 링크</button></p>
      <h3 class="gl-tt" id="gl-h-${esc(e.id)}" tabindex="-1">${sep(e.term)}</h3>
      ${e.en ? `<p class="gl-ten" lang="en">${esc(e.en)}</p>` : ''}
    </header>
    <p class="gl-short">${gm(e.short)}</p>
    ${e.principle.length ? `<section class="gl-sec gl-prin">${k('원리', 'PRINCIPLE')}${e.principle.map((p) => `<p>${gm(p)}</p>`).join('')}</section>` : ''}
    ${
      e.formulas.length
        ? `<section class="gl-sec gl-form">${k('수식', 'FORMULAS')}<ol class="gl-eqs">${e.formulas
            .map(
              (f, j) =>
                `<li class="gl-eq"><div class="gl-eq-row">${f.label ? `<span class="gl-eq-l">${esc(f.label)}</span>` : '<span class="gl-eq-l"></span>'}<span class="al-m gl-eq-m">${eq(f.m)}</span><span class="gl-eq-no" aria-hidden="true">(${j + 1})</span></div>${
                  f.desc ? `<p class="gl-eq-d">${gm(f.desc)}</p>` : ''
                }</li>`
            )
            .join('')}</ol></section>`
        : ''
    }
    ${e.example ? `<section class="gl-sec gl-exm">${k('예시', 'WORKED EXAMPLE')}<div class="gl-ex"><p>${gm(e.example)}</p></div></section>` : ''}
    ${
      uses.length
        ? `<section class="gl-sec gl-use">${k('이 포트폴리오에서', 'IN THIS PORTFOLIO')}<ul class="gl-uses">${uses
            .map(
              ({ p, how }) =>
                `<li data-cat="${esc(p.category)}"><a href="${p.path}" data-link><span class="gl-u-k">${esc(categoryOf(p.category).ko)}${p.year ? ` · ${esc(p.year)}` : ''}</span><b>${sep(p.title)}</b><i aria-hidden="true">→</i></a>${
                  how ? `<p>${sep(how)}</p>` : ''
                }</li>`
            )
            .join('')}</ul></section>`
        : ''
    }
    ${
      e.related.length
        ? `<section class="gl-sec gl-relw">${k('함께 보면 좋은 용어', 'RELATED')}<ul class="gl-rel">${e.related
            .map((r) => `<li><a href="/glossary#${esc(r)}" data-link data-term="${esc(r)}">${sep(termLabel(r))}</a></li>`)
            .join('')}</ul></section>`
        : ''
    }
    ${
      e.refs.length
        ? `<section class="gl-sec gl-refw">${k('참고 문헌', 'REFERENCES')}<ol class="gl-refs">${e.refs
            .map((r) => `<li><a href="${esc(r.url)}" target="_blank" rel="noopener"><span>${sep(r.label)}</span><small>${esc(host(r.url))}<span aria-hidden="true"> ↗</span></small></a></li>`)
            .join('')}</ol></section>`
        : ''
    }
  </article>`;
}

const ixItem = (e) => `<li data-t="${esc(e.id)}" data-gc="${esc(e.cat)}"><a href="/glossary#${esc(e.id)}" data-link data-term="${esc(e.id)}">${sep(termLabel(e.id))}</a></li>`;

// 받지 못했을 때(연결 끊김 · 새 배포로 조각 이름이 바뀜)
export const glossaryFail = () => `<div class="pg pg-glossary">
    ${bar({ href: '/', label: '메인' })}
    <section class="works-head gl-head">
      ${kicker('GLOSSARY — 프로젝트 속 전공 용어')}
      <h1 class="works-title gl-title">용어집</h1>
      ${tabs('glossary')}
      <p class="gl-lead">용어집을 불러오지 못했어요. 연결을 확인한 뒤 <a href="/glossary">다시 불러오기</a>를 눌러 주세요.</p>
    </section>
    ${footer()}
  </div>`;

export function glossaryPage(list) {
  if (!Array.isArray(list) || !list.length) return glossaryFail();
  const byCat = GL_CATS.map((c) => ({ ...c, terms: list.filter((e) => e.cat === c.id) })).filter((c) => c.terms.length);
  const formulas = list.reduce((n, e) => n + e.formulas.length, 0);
  const linked = new Set(list.flatMap((e) => e.uses.map((u) => u.project)).filter((id) => byId(id)));
  const refs = list.reduce((n, e) => n + e.refs.length, 0);
  // 가나다순 목차: 숫자 → 한글 → 로마자(한국어 정렬), 첫 글자마다 한 칸
  const abc = [...list].sort((a, b) => KO.compare(termLabel(a.id), termLabel(b.id)));
  const groups = [];
  for (const e of abc) {
    const g = initialOf(termLabel(e.id));
    if (groups.at(-1)?.g !== g) groups.push({ g, terms: [] });
    groups.at(-1).terms.push(e);
  }
  return `<div class="pg pg-glossary">
    ${bar({ href: '/', label: '메인' })}
    <section class="works-head gl-head">
      ${kicker('GLOSSARY — 프로젝트 속 전공 용어')}
      <h1 class="works-title gl-title">용어집<span class="gl-title-en" lang="en">Glossary</span><sup>${pad(list.length)}</sup></h1>
      ${tabs('glossary')}
      <p class="gl-lead">${sep('프로젝트 기록에 나오는 전공 용어를 모았습니다 — 원리부터 수식 · 예시 · 이 포트폴리오에서 쓰인 곳까지, 모르는 용어를 하나씩 찾아보세요.')}</p>
      <dl class="sk-sum gl-sum">
        <div><dt>용어</dt><dd>${list.length}</dd></div>
        <div><dt>번호 붙은 식</dt><dd>${formulas}</dd></div>
        <div><dt>쓰인 프로젝트</dt><dd>${linked.size}</dd></div>
        <div><dt>참고 문헌</dt><dd>${refs}</dd></div>
      </dl>
      <div class="chips gl-chips" role="group" aria-label="분야로 보기">
        <button type="button" data-gc="all" class="is-on" aria-pressed="true">전체<sup>${list.length}</sup></button>
        ${byCat.map((c) => `<button type="button" data-gc="${c.id}" aria-pressed="false" aria-label="${esc(`${c.ko} ${c.terms.length}개`)}">${esc(c.short)}<sup>${c.terms.length}</sup></button>`).join('')}
      </div>
    </section>

    <div class="gl-wrap">
      <aside class="gl-side" aria-label="용어 찾기" data-stick>
        <div class="gl-find" role="search">
          <label class="gl-q-l" for="gl-q">용어 찾기</label>
          <div class="gl-q-box">
            <svg class="gl-q-i" viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M15.5 15.5 21 21" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>
            <input id="gl-q" class="gl-q" type="search" placeholder="칼만 · CNN · ㅋㅁ" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search" aria-describedby="gl-count" aria-controls="gl-list" />
            <button type="button" class="gl-q-x" aria-label="검색어 지우기" hidden><span aria-hidden="true">×</span></button>
          </div>
          <button type="button" class="gl-ix-btn" aria-expanded="false" aria-controls="gl-ix"><span>목차</span><i aria-hidden="true"></i></button>
        </div>
        <p class="gl-count" aria-hidden="true">용어 ${list.length}개 — 이름 · 영어 · 한 줄 풀이로 찾습니다</p>
        <p class="gl-sr" id="gl-count" role="status"></p>
        <nav class="gl-ix" id="gl-ix" aria-label="용어 목차">
          <div class="gl-ix-mode" role="group" aria-label="목차 순서">
            <button type="button" data-mode="cat" aria-pressed="true">분야별</button>
            <button type="button" data-mode="abc" aria-pressed="false">가나다순</button>
          </div>
          <div class="gl-ix-list" data-mode="cat">${byCat
            .map((c) => `<div class="gl-ix-g" data-gc="${c.id}"><p class="gl-ix-h">${esc(c.ko)}<sup>${c.terms.length}</sup></p><ol>${c.terms.map(ixItem).join('')}</ol></div>`)
            .join('')}</div>
          <div class="gl-ix-list" data-mode="abc" hidden>${groups
            .map((g) => `<div class="gl-ix-g"><p class="gl-ix-h is-letter">${esc(g.g)}</p><ol>${g.terms.map(ixItem).join('')}</ol></div>`)
            .join('')}</div>
        </nav>
      </aside>

      <div class="gl-main" id="gl-list">
        ${byCat
          .map(
            (c, ci) => `<section class="gl-cat" data-gc="${c.id}" aria-labelledby="gl-c-${c.id}">
          <header class="gl-cat-head">
            <p class="gl-cat-k"><span>${pad(ci + 1)}</span>${esc(c.en)}</p>
            <h2 class="gl-cat-h" id="gl-c-${c.id}">${esc(c.ko)}<sup>${pad(c.terms.length)}</sup></h2>
            <p class="gl-cat-lead">${sep(c.lead)}</p>
          </header>
          ${c.terms.map((e, j) => termHtml(e, j + 1)).join('')}
        </section>`
          )
          .join('')}
        <div class="gl-empty" hidden>
          <p>‘<b class="gl-empty-q"></b>’에 맞는 용어가 없어요. 이름의 일부(예: 칼만 · 필터), 영어 이름, 초성(ㅋㅁ)으로도 찾을 수 있습니다.</p>
          <button type="button" class="gl-reset">검색 지우기 · 전체 보기</button>
        </div>
        <p class="wall-note gl-note">원리 · 수식 · 예시는 각 용어의 참고 문헌(교과서 · 논문 · 공식 문서 · 데이터시트)을 따랐고, 예시의 수는 다시 계산해 확인했습니다. ‘이 포트폴리오에서’는 프로젝트 기록(기술 노트 · 요약)에 적힌 만큼만 옮겼습니다.</p>
      </div>
    </div>
    ${footer()}
  </div>`;
}

// root: 용어집 페이지(#page — 페이지 전체가 이 안에서 스크롤된다). go(id): 그 용어로(주소에 #id를 남긴다 — site.js navigate)
export function bindGlossary(root, list, { go, flash, copyText }) {
  const scroller = root; // #page — 페이지 전체가 이 안에서 스크롤된다
  const side = root.querySelector('.gl-side');
  if (!side) return { show() {}, focusSearch() {}, destroy() {} };
  const input = root.querySelector('#gl-q');
  const clear = root.querySelector('.gl-q-x');
  const sr = root.querySelector('#gl-count');
  const shown = root.querySelector('.gl-count');
  const empty = root.querySelector('.gl-empty');
  const ix = root.querySelector('.gl-ix');
  const ixBtn = root.querySelector('.gl-ix-btn');
  const wrap = root.querySelector('.gl-wrap');
  const chips = root.querySelector('.gl-chips');
  const items = list.map((e) => {
    const label = termLabel(e.id);
    const hay = norm([e.term, label, e.en, e.short, e.id.replace(/-/g, ' ')].join(' '));
    return {
      e,
      el: root.querySelector(`#${CSS.escape(e.id)}`),
      ix: [...root.querySelectorAll(`.gl-ix li[data-t="${CSS.escape(e.id)}"]`)],
      hay,
      flat: hay.replace(/ /g, ''),
      cho: choOf(norm(`${e.term} ${label}`)).replace(/ /g, ''),
    };
  });
  const cats = [...root.querySelectorAll('.gl-cat')];
  const groups = [...root.querySelectorAll('.gl-ix-g')];
  let q = '';
  let cat = 'all';

  const match = (it) => {
    if (cat !== 'all' && it.e.cat !== cat) return false;
    if (!q) return true;
    const words = q.split(' ');
    if (/^[ㄱ-ㅎ ]+$/.test(q)) return it.cho.includes(q.replace(/ /g, ''));
    return words.every((w) => it.hay.includes(w)) || it.flat.includes(q.replace(/ /g, ''));
  };
  let srT = 0;
  const filter = () => {
    let n = 0;
    let first = null;
    for (const it of items) {
      const ok = match(it);
      if (ok) {
        n++;
        first ||= it;
      }
      if (it.el) it.el.hidden = !ok;
      it.ix.forEach((li) => (li.hidden = !ok));
    }
    cats.forEach((s) => (s.hidden = !s.querySelector('.gl-term:not([hidden])')));
    groups.forEach((g) => (g.hidden = !g.querySelector('li:not([hidden])')));
    const c = GL_CATS.find((x) => x.id === cat);
    const raw = input.value.trim();
    empty.hidden = n > 0;
    if (!n) empty.querySelector('.gl-empty-q').textContent = raw || c?.short || '';
    const text = !q && cat === 'all' ? `용어 ${items.length}개 — 이름 · 영어 · 한 줄 풀이로 찾습니다` : `${n}개 용어${c ? ` · ${c.short}` : ''}${raw ? ` — ‘${raw}’` : ''}`;
    shown.textContent = text;
    clear.hidden = !raw;
    // 화면 읽기 프로그램에는 입력이 멈춘 뒤 한 번만
    clearTimeout(srT);
    srT = setTimeout(() => (sr.textContent = n ? text : `맞는 용어가 없습니다${raw ? ` — ‘${raw}’` : ''}`), 450);
    return first;
  };
  // 목록이 바뀌면 결과가 보이게 목록 맨 위로(이미 그 위에 있으면 그대로)
  const toList = () => {
    const bar = root.querySelector('.pg-bar');
    const top = wrap.getBoundingClientRect().top - (bar?.offsetHeight || 0);
    if (top < 0) scroller.scrollTop += top;
  };
  input.addEventListener('input', () => {
    q = norm(input.value);
    filter();
    toList();
  });
  input.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && input.value) {
      // 페이지를 닫지 않고 검색어만 지운다
      e.stopPropagation();
      e.preventDefault();
      reset(false);
    } else if (e.key === 'Enter' && !e.isComposing) {
      e.preventDefault();
      const it = items.find((x) => x.el && !x.el.hidden);
      if (!it) return;
      if (matchMedia('(pointer: coarse)').matches) input.blur(); // 휴대폰 자판을 내려 결과가 보이게
      go(it.e.id);
    }
  });
  const reset = (all = true) => {
    input.value = '';
    q = '';
    if (all) setCat('all');
    filter();
  };
  clear.addEventListener('click', () => {
    reset(false);
    input.focus();
  });
  root.querySelector('.gl-reset')?.addEventListener('click', () => {
    reset(true);
    input.focus();
  });
  const setCat = (c) => {
    cat = c;
    chips.querySelectorAll('button').forEach((b) => {
      const on = b.dataset.gc === c;
      b.classList.toggle('is-on', on);
      b.setAttribute('aria-pressed', String(on));
    });
  };
  chips.addEventListener('click', (e) => {
    const b = e.target.closest('button[data-gc]');
    if (!b) return;
    // 켜진 분야를 한 번 더 누르면 전체로
    setCat(b.dataset.gc === cat && cat !== 'all' ? 'all' : b.dataset.gc);
    filter();
    toList();
  });

  // 목차: 분야별 | 가나다순
  const modes = [...ix.querySelectorAll('.gl-ix-mode button')];
  ix.querySelector('.gl-ix-mode').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-mode]');
    if (!b) return;
    modes.forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
    ix.querySelectorAll('.gl-ix-list').forEach((l) => (l.hidden = l.dataset.mode !== b.dataset.mode));
    markCurrent(currentId, true);
  });
  // 좁은 화면: '목차' 단추로 펼치고, 고르면 · 바깥을 누르면 · Esc면 접는다
  const setOpen = (open) => {
    side.classList.toggle('is-open', open);
    ixBtn.setAttribute('aria-expanded', String(open));
    if (open) markCurrent(currentId, true);
  };
  ixBtn.addEventListener('click', () => setOpen(!side.classList.contains('is-open')));
  const outside = (e) => side.classList.contains('is-open') && !side.contains(e.target) && setOpen(false);
  document.addEventListener('pointerdown', outside, true);
  side.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && side.classList.contains('is-open')) {
      e.stopPropagation();
      setOpen(false);
      ixBtn.focus();
    }
  });

  // 용어 링크(목차 · 이어진 용어): 걸러 보는 중이라 그 용어가 숨어 있으면 먼저 전체로(누른 링크는 site.js가 #id로 옮긴다)
  const onClick = (e) => {
    const a = e.target.closest('a[data-term]');
    if (a) {
      const it = items.find((x) => x.e.id === a.dataset.term);
      if (it?.el?.hidden) reset(true);
      if (side.contains(a)) setOpen(false);
      return;
    }
    const cp = e.target.closest('[data-copy-term]');
    if (cp) {
      const url = `${location.origin}/glossary#${cp.dataset.copyTerm}`;
      copyText(url).then((ok) => flash(ok ? `이 용어의 링크를 복사했어요 — ${url.replace(/^https?:\/\//, '')}` : `복사하지 못했어요 — ${url}`));
    }
  };
  root.addEventListener('click', onClick);

  // 지금 읽는 용어를 목차에 표시(넓은 화면은 목차를 그 자리로 굴린다)
  let currentId = '';
  const markCurrent = (id, scroll = false) => {
    if (!id) return;
    currentId = id;
    ix.querySelectorAll('a[aria-current]').forEach((a) => a.removeAttribute('aria-current'));
    const list = [...ix.querySelectorAll('.gl-ix-list')].find((l) => !l.hidden);
    const a = list?.querySelector(`li[data-t="${CSS.escape(id)}"] a`);
    if (!a) return;
    a.setAttribute('aria-current', 'location');
    // 목차가 스스로 스크롤되는 칸일 때만(scrollIntoView는 페이지까지 굴리므로 직접 잰다)
    if (ix.scrollHeight > ix.clientHeight + 4 && getComputedStyle(ix).overflowY !== 'visible') {
      const top = a.offsetTop - ix.offsetTop;
      const h = a.offsetHeight;
      if (scroll || top < ix.scrollTop + 8 || top + h > ix.scrollTop + ix.clientHeight - 8) ix.scrollTop = Math.max(0, top - ix.clientHeight / 3);
    }
  };
  const io = new IntersectionObserver(
    (entries) => {
      // 화면 위에서 24% 줄에 걸친 용어 — 경계에서 둘이 걸치면 뒤의 것(막 들어선 용어)
      const hit = entries.filter((x) => x.isIntersecting).sort((a, b) => b.boundingClientRect.top - a.boundingClientRect.top)[0];
      if (hit) markCurrent(hit.target.id);
    },
    { root: scroller, rootMargin: '-24% 0px -75% 0px', threshold: 0 }
  );
  items.forEach((it) => it.el && io.observe(it.el));

  filter();
  return {
    // 주소의 #id로 갈 때: 걸러 보는 중이라 숨어 있으면 먼저 전체로
    show(id) {
      const it = items.find((x) => x.e.id === id);
      if (it?.el?.hidden) reset(true);
    },
    focusSearch() {
      input.focus();
      input.select();
    },
    destroy() {
      io.disconnect();
      clearTimeout(srT);
      document.removeEventListener('pointerdown', outside, true);
      root.removeEventListener('click', onClick); // root는 계속 남는 상자라 떼지 않으면 떠난 용어집이 메모리에 쌓인다
    },
  };
}
