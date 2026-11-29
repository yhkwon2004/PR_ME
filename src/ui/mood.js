// 분위기: 덱의 가운데 카드에 맞춰 배경이 바뀐다.
// DOM(#ambient)에는 카드 사진을 크게 흐린 빛 · 색 번짐 · 큰 연도 글자를 깔고,
// 3D에는 카드 색으로 지평선 · 바닥 격자 · 역광 · 화면 그레이드를 물들인다.
import * as THREE from 'three';
import { projects } from '../data/projects.js';
import { onResize } from '../core/schedule.js';

const DEFAULT = '#5ef2ff';
// 휴대폰: 흐린 사진 · 흐르는 사진 줄은 3D 위 합성이 무거워 빼고, 색 번짐 · 연도 · 3D 물들임만 남긴다
// 성능 단계가 보통 이하(q-lite)로 내려가도 같다 — 받지도 그리지도 않는다
const PHONE = matchMedia('(max-width: 820px), (pointer: coarse)').matches;
const lite = () => PHONE || document.documentElement.classList.contains('q-lite');

// 배경에 천천히 흘러가는 프로젝트 사진 세 줄 — 줄마다 다른 작품, 다른 빠르기, 엇갈린 방향
function buildFlow(root) {
  const covers = projects.filter((p) => p.cover).map((p) => p.cover.thumb);
  if (!covers.length) return;
  const flow = document.createElement('div');
  flow.className = 'amb-flow';
  const rows = 3;
  for (let r = 0; r < rows; r++) {
    const list = covers.filter((_, k) => k % rows === r);
    const imgs = list.map((src) => `<img src="${src}" alt="" loading="lazy" decoding="async" />`).join('');
    // 같은 줄을 두 번 이어 붙여 끊김 없이 돈다
    flow.insertAdjacentHTML('beforeend', `<div class="amb-row" style="--dur:${150 + r * 40}s">${imgs}${imgs}</div>`);
  }
  root.prepend(flow);
}

// getStage: 3D 무대는 필름을 열 때 만들어지므로 매번 물어본다
export function createMood({ getStage, reducedMotion }) {
  const root = document.getElementById('ambient');
  const type = document.getElementById('amb-type');
  if (!root || !type) return { set() {}, clear() {}, update() {} };
  const roots = [root, type];
  let flowBuilt = false; // 흐르는 사진은 분위기가 처음 켜질 때 만든다(상세 페이지로 바로 들어오면 받지 않게)
  const layers = [...root.querySelectorAll('.amb-photo')];
  const years = [...type.querySelectorAll('.amb-year')];
  let front = 0;
  let yearFront = 0;
  let photo = '';
  let year = '';
  let seq = 0;

  const tint = new THREE.Color(DEFAULT);
  const target = new THREE.Color(DEFAULT);
  const display = new THREE.Color();
  let current = null;

  // 연도 · 색 번짐의 높이: 덱의 레이아웃 위치(등장 트윈의 y 이동은 빼고)로 재고, 창 크기가 바뀌면 다시 잰다
  // 다 읽은 뒤에 쓴다(쓰고 다시 읽으면 배치를 한 번 더 잰다)
  function placeY() {
    const s = current?.closest('.deck-stage');
    const h = s?.offsetHeight;
    if (!h) return;
    let y = 0;
    for (let n = s; n; n = n.offsetParent) y += n.offsetTop;
    const v = `${Math.round(y + h * 0.3)}px`;
    roots.forEach((x) => x.style.setProperty('--ay', v));
  }
  let resizeT = 0;
  onResize(() => {
    clearTimeout(resizeT);
    resizeT = setTimeout(placeY, 120);
  });
  let amt = 0;
  let amtTarget = 0;
  let pulse = 0;

  // 사진은 미리 받아 둔 뒤 앞뒤 두 장을 맞바꿔 겹쳐 사라지게
  function showPhoto(src) {
    if (src === photo) return;
    photo = src;
    const token = ++seq;
    if (!src) {
      layers.forEach((l) => l.classList.remove('is-on'));
      return;
    }
    const swap = () => {
      if (token !== seq) return;
      const next = layers[1 - front];
      next.style.backgroundImage = `url("${src}")`;
      next.classList.remove('is-on');
      void next.offsetWidth;
      next.classList.add('is-on');
      layers[front].classList.remove('is-on');
      front = 1 - front;
    };
    const im = new Image();
    im.decoding = 'async';
    im.src = src;
    if (im.decode) im.decode().then(swap, swap);
    else im.onload = im.onerror = swap;
  }

  // 큰 연도 글자: 바뀔 때만 아래에서 올라오며 겹쳐 바뀐다
  let yearSeq = 0;
  function showYear(text, dir) {
    if (text === year) return;
    year = text;
    const next = years[1 - yearFront];
    const prev = years[yearFront];
    next.textContent = text;
    // 들어오는 글자는 시작 자리로 순간 이동한 뒤(앞으로 넘기면 아래에서) 가운데로 올라온다 —
    // 이동은 두 프레임 뒤에 이어 붙인다(그 자리에서 배치를 다시 재게 하지 않게)
    next.style.transition = 'none';
    next.style.setProperty('--to', dir < 0 ? '-18%' : '18%');
    next.classList.remove('is-on');
    const t = ++yearSeq;
    requestAnimationFrame(() =>
      requestAnimationFrame(() => {
        if (t !== yearSeq) return;
        next.style.transition = '';
        next.classList.add('is-on');
      })
    );
    // 나가는 글자는 반대쪽으로(아주 빠르게 연달아 바뀌어 들어오다 만 글자도 움직임을 되살려서)
    prev.style.transition = '';
    prev.style.setProperty('--to', dir < 0 ? '18%' : '-18%');
    prev.classList.remove('is-on');
    yearFront = 1 - yearFront;
  }

  return {
    // card: 덱의 가운데 카드 · dir: 넘긴 방향(1 · -1 · 0)
    set(card, dir = 0) {
      if (!card) return this.clear();
      // 수상 카드는 등급 색(대상은 금빛), 프로젝트 카드는 분야 색 — 덱이 처음에 읽어 둔 값(없으면 여기서 한 번 읽어 둔다)
      if (card._amb == null) {
        const cs = getComputedStyle(card);
        card._amb = ((card.classList.contains('a-card') && cs.getPropertyValue('--tc')) || cs.getPropertyValue('--cc')).trim();
      }
      const color = card._amb || DEFAULT;
      target.set(color);
      amtTarget = 1;
      if (dir) pulse = 1;
      if (!flowBuilt && !lite()) {
        flowBuilt = true;
        buildFlow(root);
      }
      roots.forEach((r) => {
        r.style.setProperty('--amb', color);
        r.classList.add('is-on');
      });
      const im = card.querySelector('.card-media img:not(.blur-fill)');
      showPhoto(!lite() && im ? im.currentSrc || im.src : '');
      showYear((card.querySelector('.card-meta')?.textContent.match(/\d{4}/) || [''])[0], dir);
      // 덱 높이에 맞춰 연도 글자를 덱 뒤에 둔다 — 같은 덱 안에서 카드만 바뀌면 덱 자리는 그대로라 다시 재지 않는다
      const moved = card.closest('.deck-stage') !== current?.closest('.deck-stage');
      current = card;
      if (moved) placeY();
    },
    clear() {
      current = null;
      amtTarget = 0;
      roots.forEach((r) => r.classList.remove('is-on'));
      showPhoto('');
      year = '';
      years.forEach((y) => y.classList.remove('is-on'));
    },
    update(dt) {
      const stage = getStage();
      if (!stage) return;
      const k = reducedMotion ? 1 : Math.min(1, dt * 2.2);
      amt += (amtTarget - amt) * k;
      tint.lerp(target, k);
      pulse = Math.max(0, pulse - dt * 1.4);
      const u = stage.film.uniforms;
      // 필름 패스는 화면 색(sRGB) 단계 — 3D 조명 · 안개는 선형 색 그대로
      u.uTint.value.copy(display.copy(tint).convertLinearToSRGB());
      u.uTintAmt.value = amt;
      u.uPulse.value = reducedMotion ? 0 : pulse;
      stage.setMood(tint, amt);
    },
  };
}
