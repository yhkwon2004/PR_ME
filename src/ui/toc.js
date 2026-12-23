// 상세 페이지의 구역 바로가기 — 긴 페이지(기술 노트 · 알고리즘까지 2만 픽셀 안팎)에서 보고 싶은 곳으로 바로 간다.
// 넓은 화면은 왼쪽 여백에 눈금 목록, 좁은 화면은 아래 가운데 '지금 구역' 단추 → 목록. 구역은 이미 있는 제목에서 읽는다.
const PARTS = [
  ['.d-videos', '영상'],
  ['.d-brief', '요약'],
  ['.d-tech [data-k="env"]', '환경'],
  ['.d-tech [data-k="arch"]', '구조도'],
  ['.d-tech [data-k="deep"]', '기술 풀이'],
  ['.d-tech [data-k="algo"]', '알고리즘'],
  ['.d-tech [data-k="records"]', '기록'],
  ['.d-awards', '수상'],
  ['.d-story', '과정'],
  ['.d-gallery', '사진'],
  ['.d-press', '보도'],
];

export function bindToc(page, { reduced = false } = {}) {
  const parts = PARTS.map(([sel, name]) => ({ name, el: page.querySelector(sel) })).filter((x) => x.el);
  if (parts.length < 4) return () => {};
  // 화면에 놓인 순서대로(영상이 앞에 오는 프로젝트가 있다)
  parts.sort((a, b) => (a.el.compareDocumentPosition(b.el) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1));
  const nav = document.createElement('nav');
  nav.className = 'toc';
  nav.setAttribute('aria-label', '이 페이지의 구역');
  nav.innerHTML = `<button type="button" class="toc-now" aria-expanded="false" aria-controls="toc-l"><i aria-hidden="true"></i><span>목차</span></button><ol class="toc-l" id="toc-l">${parts
    .map((x, k) => `<li><button type="button" data-to="${k}"><span>${x.name}</span></button></li>`)
    .join('')}</ol>`;
  document.body.appendChild(nav);
  const btn = nav.querySelector('.toc-now');
  const now = btn.querySelector('span');
  const items = [...nav.querySelectorAll('[data-to]')];
  const end = page.querySelector('.d-next');
  let at = -1;

  const open = (v) => {
    nav.classList.toggle('is-open', v);
    btn.setAttribute('aria-expanded', String(v));
  };
  const mark = (k) => {
    if (k === at) return;
    items[at]?.removeAttribute('aria-current');
    at = k;
    items[k]?.setAttribute('aria-current', 'true');
    now.textContent = parts[k]?.name || '목차';
  };

  // 지금 구역 = 화면 위에서 35% 높이의 선을 마지막으로 지난 구역 — 스크롤이 움직인 그림마다 한 번(구역 열 개 남짓의 자리만 읽는다)
  let raf = 0;
  let y0 = 0;
  let hush = 0;
  const pick = () => {
    raf = 0;
    const y = page.clientHeight * 0.35;
    let k = -1;
    for (let i = 0; i < parts.length && parts[i].el.getBoundingClientRect().top <= y + 1; i++) k = i;
    // 표지를 지나면 보이고(소개를 읽는 동안에는 지금 구역 표시 없이), 화면을 꽉 채우는 '다음 프로젝트'에 닿으면 비킨다
    const on = page.scrollTop > page.clientHeight * 0.6 && !(end && end.getBoundingClientRect().top < page.clientHeight * 0.55);
    nav.classList.toggle('is-on', on);
    if (!on) open(false);
    // 좁은 화면의 단추: 아래로 읽는 동안에는 글을 가리지 않게 비키고, 위로 올리거나 구역이 바뀌면 잠깐 나타난다
    const y1 = page.scrollTop;
    const moved = k !== at;
    mark(k);
    if (moved || y1 < y0 - 6) {
      nav.classList.remove('is-away');
      clearTimeout(hush);
      hush = 0;
      if (moved && y1 >= y0)
        hush = setTimeout(() => {
          hush = 0;
          nav.classList.add('is-away'); // 목록이 열려 있거나 단추에 초점이 있으면 스타일이 그대로 보여 준다
        }, 1800);
    } else if (y1 > y0 + 6 && !hush) nav.classList.add('is-away');
    if (Math.abs(y1 - y0) > 6) y0 = y1;
  };
  const onScroll = () => (raf ||= requestAnimationFrame(pick));
  page.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  let stopSettle = () => {};
  function settle(top) {
    stopSettle();
    let left = 24;
    const quit = () => (left = 0);
    const evs = ['wheel', 'touchstart', 'keydown'];
    evs.forEach((ev) => window.addEventListener(ev, quit, { passive: true, once: true }));
    stopSettle = () => {
      quit();
      evs.forEach((ev) => window.removeEventListener(ev, quit));
    };
    const step = () => {
      if (left-- <= 0) return stopSettle();
      if (Math.abs(top() - page.scrollTop) > 3) page.scrollTo({ top: top() });
      requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }
  function go(k) {
    const el = parts[k].el;
    // 아직 떠오르는 중인 구역(.reveal)은 아래로 밀려 있다 — 그만큼 빼서 다 떠오른 자리로 간다
    const lift = () => new DOMMatrixReadOnly(getComputedStyle(el).transform).m42;
    const top = () => page.scrollTop + el.getBoundingClientRect().top - lift() - (innerWidth < 821 ? 74 : 92);
    const far = Math.abs(top() - page.scrollTop) > innerHeight * 2.5;
    page.scrollTo({ top: top(), behavior: far || reduced ? 'auto' : 'smooth' });
    // 멀리 뛰면 지나온 구역(content-visibility)의 실제 높이가 그때부터 정해져 자리가 밀린다 — 자리가 잡힐 때까지 잠깐 따라간다
    // (그 사이 보는 사람이 스크롤하면 그만둔다)
    if (far) settle(top);
    const h = el.querySelector('h2, h3') || el;
    h.tabIndex = -1;
    h.focus({ preventScroll: true });
  }
  const onClick = (e) => {
    const b = e.target.closest('button');
    if (b === btn) return open(!nav.classList.contains('is-open'));
    if (!b) return;
    open(false);
    go(+b.dataset.to);
  };
  const away = (e) => nav.classList.contains('is-open') && !nav.contains(e.target) && open(false);
  // Esc: 열린 목록만 닫는다(페이지까지 닫히지 않게)
  const onKey = (e) => {
    if (e.key !== 'Escape' || !nav.classList.contains('is-open')) return;
    e.stopPropagation();
    open(false);
    btn.focus();
  };
  nav.addEventListener('click', onClick);
  document.addEventListener('pointerdown', away);
  window.addEventListener('keydown', onKey, true);
  return () => {
    page.removeEventListener('scroll', onScroll);
    clearTimeout(hush);
    cancelAnimationFrame(raf);
    stopSettle();
    document.removeEventListener('pointerdown', away);
    window.removeEventListener('keydown', onKey, true);
    nav.remove();
  };
}
