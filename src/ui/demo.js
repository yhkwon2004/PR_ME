// 움직이는 설명 화면: 알고리즘을 브라우저에서 실제로 계산해 한 단계씩 보여 준다(상세 페이지 · 발표 슬라이드).
// 그림 하나하나(src/demos/<id>.js)는 화면 가까이 왔을 때만 받고, 보일 때만 그린다. 그리는 것은 시각 p(0 → 1)의 함수라서
// 멈춤 · 되감기 · 끌어 보기가 되고, 움직임을 줄인 설정에서는 가장 뜻이 잘 보이는 한 장면(still)으로 서 있다.
//
// 모듈 모양: export default { ratio, ratioSm, seconds, still, choices?: [{ key, label, options: [[값, 이름], …] }],
//   create(선택) → { draw(g, { w, h, sm, p }), read(p) → [[이름, 값], …] } }
const MODULES = import.meta.glob('../demos/*.js');
const ESC = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' };
const esc = (s = '') => String(s).replace(/[&<>"]/g, (c) => ESC[c]);

// d: { id, title, alt, note } — algo.json의 demo 항목
export const demoHtml = (d) => `<figure class="dm" data-demo="${esc(d.id)}">
  <div class="dm-head"><span class="dm-tag">움직여 보기</span><b class="dm-title">${esc(d.title)}</b><span class="dm-kind">설명용</span></div>
  <div class="dm-stage"><canvas role="img" aria-label="${esc(d.alt || d.title)}"></canvas></div>
  <div class="dm-bar"><button type="button" class="dm-play" aria-label="재생"><i aria-hidden="true"></i></button><input class="dm-seek" type="range" min="0" max="1000" value="0" aria-label="${esc(d.title)} 진행 위치" /><div class="dm-pick"></div></div>
  <dl class="dm-read" aria-live="off"></dl>
  ${d.note ? `<figcaption>${esc(d.note)}</figcaption>` : ''}
</figure>`;

// manual: 보이는지를 부르는 쪽이 정한다(발표 슬라이드의 무대 — 모든 장이 한자리에 겹쳐 있어 교차 관찰로는 알 수 없다): 돌려준 함수의
// show(보일 요소)로 켜고 끄고, still()로 모두 한 장면씩 그려 둔다(인쇄)
export function bindDemos(root, { reduced = false, scroller = null, manual = false } = {}) {
  const figs = [...root.querySelectorAll('.dm[data-demo]')];
  if (!figs.length) return Object.assign(() => {}, { show() {}, still: async () => {} });
  const all = figs.map((el) => player(el, reduced));
  const of = (el) => all[figs.indexOf(el)];
  const near = new IntersectionObserver((es) => es.forEach((e) => e.isIntersecting && (near.unobserve(e.target), of(e.target).load())), { root: scroller, rootMargin: '500px 0px' });
  const seen = new IntersectionObserver((es) => es.forEach((e) => of(e.target.closest('.dm')).visible(e.isIntersecting)), { root: scroller, threshold: 0.4 });
  if (!manual)
    figs.forEach((el) => {
      near.observe(el);
      seen.observe(el.querySelector('.dm-stage'));
    });
  const size = new ResizeObserver((es) => es.forEach((e) => of(e.target.closest('.dm')).fit()));
  figs.forEach((el) => size.observe(el.querySelector('.dm-stage')));
  return Object.assign(
    () => {
      near.disconnect();
      seen.disconnect();
      size.disconnect();
      all.forEach((p) => p.stop());
    },
    {
      show: (box) =>
        figs.forEach((el, i) => {
          const v = !!box?.contains(el);
          if (v) all[i].load();
          all[i].visible(v);
        }),
      still: () => Promise.all(all.map((p) => p.still())),
    }
  );
}

function player(el, reduced) {
  const stage = el.querySelector('.dm-stage');
  const canvas = stage.querySelector('canvas');
  // 불투명한 그림판: 투명하면 PDF로 인쇄할 때 바탕이 흰색이 되어 밝은 글자가 사라진다(그리기도 조금 가볍다)
  const g = canvas.getContext('2d', { alpha: false });
  let bg = '#0a0f17';
  const play = el.querySelector('.dm-play');
  const seek = el.querySelector('.dm-seek');
  const pick = el.querySelector('.dm-pick');
  const read = el.querySelector('.dm-read');
  let mod = null;
  let sim = null;
  let choice = {};
  let p = 0;
  let on = false; // 재생 중
  let held = reduced; // 보는 사람이 멈췄다(움직임 줄이기면 처음부터) — 다시 보여도 저절로 재생하지 않는다
  let shown = false;
  let raf = 0;
  let last = 0;
  let lastRead = '';
  let box = { w: 0, h: 0, sm: false };
  const off = new AbortController(); // 놓아줄 때 단추의 처리도 함께 뗀다

  function fit() {
    if (!mod) return;
    const cw = stage.clientWidth;
    if (!cw) return;
    // --dm-z: 멀리서 보는 큰 화면(발표 슬라이드 무대)에서는 그만큼 작은 폭에 그린 뒤 키운다 — 글자도 함께 커진다
    // 그 밖에는 가로 그림의 자리(1060px)보다 좁으면 그만큼 줄여 그린다 — 넓은 배치를 좁은 폭에 욱여넣으면 표와 그림이 겹친다
    const z = parseFloat(getComputedStyle(stage).getPropertyValue('--dm-z')) || (cw < 620 ? 1 : Math.min(1, Math.max(0.6, cw / 1060)));
    const w = Math.round(cw / z);
    const sm = w < 620;
    stage.style.aspectRatio = String((sm && mod.ratioSm) || mod.ratio || 2.4);
    const h = Math.round(stage.clientHeight / z);
    const dpr = Math.min(2.5, devicePixelRatio || 1) * z;
    if (box.w === w && box.h === h && canvas.width === Math.round(w * dpr)) return;
    box = { w, h, sm };
    bg = getComputedStyle(el).backgroundColor;
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    draw();
  }
  function draw() {
    if (!sim || !box.w) return;
    g.fillStyle = bg;
    g.fillRect(0, 0, box.w, box.h);
    g.save();
    sim.draw(g, { ...box, p });
    g.restore();
    seek.value = Math.round(p * 1000);
    const rows = sim.read?.(p) || [];
    const html = rows.map(([k, v]) => `<div><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`).join('');
    if (html !== lastRead) read.innerHTML = lastRead = html;
  }
  function tick(now) {
    raf = 0;
    if (!on) return;
    p = Math.min(1, p + Math.min(0.1, (now - last) / 1000) / (mod.seconds || 12));
    last = now;
    draw();
    if (p >= 1) return pause();
    raf = requestAnimationFrame(tick);
  }
  function label() {
    const name = on ? '멈춤' : p >= 1 ? '다시 보기' : '재생';
    play.setAttribute('aria-label', name);
    play.title = name;
    play.dataset.s = on ? 'on' : p >= 1 ? 'end' : 'off';
  }
  function start() {
    if (!sim || on) return;
    if (p >= 1) p = 0;
    on = true;
    last = performance.now();
    raf ||= requestAnimationFrame(tick);
    label();
  }
  function pause() {
    on = false;
    cancelAnimationFrame(raf);
    raf = 0;
    label();
  }
  // 받다가 끊기면 비워 두고, 다음에 보이거나 재생을 누를 때 다시 받는다
  let loading = null;
  const load = () => (loading ||= prepare().catch(() => (loading = null)));
  async function prepare() {
    const m = (await MODULES[`../demos/${el.dataset.demo}.js`]()).default;
    if (off.signal.aborted) return;
    mod = m;
    pick.replaceChildren(); // 보기 방식이 바뀌어(슬라이드 무대 ↔ 세로 넘김) 다시 이어질 때 앞의 것이 넣은 단추를 치운다
    (mod.choices || []).forEach((c) => {
      choice[c.key] = c.options[0][0];
      const box = document.createElement('div');
      box.className = 'dm-opts';
      box.setAttribute('role', 'group');
      box.setAttribute('aria-label', c.label);
      box.innerHTML = `<span>${esc(c.label)}</span>${c.options.map(([v, n], i) => `<button type="button" data-v="${esc(v)}" aria-pressed="${i === 0}">${esc(n)}</button>`).join('')}`;
      box.addEventListener('click', (e) => {
        const b = e.target.closest('button');
        if (!b) return;
        box.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
        choice = { ...choice, [c.key]: c.options.find(([v]) => String(v) === b.dataset.v)[0] };
        sim = mod.create(choice);
        p = reduced ? mod.still ?? 0.8 : 0;
        draw();
        if (!reduced) start();
      });
      pick.append(box);
    });
    await document.fonts.ready;
    if (off.signal.aborted) return;
    sim = mod.create(choice);
    p = reduced ? mod.still ?? 0.8 : 0;
    el.classList.add('is-ready');
    fit();
    draw();
    label();
    if (shown && !held) start();
  }
  function visible(v) {
    shown = v;
    if (v) load();
    if (v && !held && p < 1) start();
    else if (!v && on) pause();
  }
  play.addEventListener(
    'click',
    () => {
      held = on;
      if (on) return pause();
      start();
      if (!sim) load();
    },
    { signal: off.signal }
  );
  seek.addEventListener(
    'input',
    () => {
      held = true;
      pause();
      p = seek.value / 1000;
      draw();
      label();
    },
    { signal: off.signal }
  );
  // 끌고 난 막대가 초점을 쥐고 있으면 발표 중에 → · PageDown이 장을 넘기지 못한다
  seek.addEventListener('pointerup', () => seek.blur(), { signal: off.signal });
  // 점검 · 인쇄: 정한 자리의 그림으로 세운다
  el.demoAt = (x) => {
    held = true;
    pause();
    p = x;
    draw();
    label();
  };
  const still = () => load().then(() => sim && el.demoAt(p > 0 ? p : mod.still ?? 0.8));
  const stop = () => {
    pause();
    off.abort();
  };
  return { load, fit, visible, still, stop };
}
