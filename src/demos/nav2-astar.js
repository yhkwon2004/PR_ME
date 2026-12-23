// ROS 2 Nav2: 실제 지도(map.pgm) → 장애물 팽창 → 8-이웃 A*가 셀을 넓혀 가는 모습 → 찾은 경로.
// public/code/ros2-nav2/nav_grid.py를 그대로 옮긴 계산을 브라우저에서 돌린다. 지도는 그 폴더의 map.pgm을 이어진 길이로
// 줄여 적은 것(scripts/demos/nav2_astar.py → data/nav2-astar.json)이고, 넓힌 셀 수 · 비용 · 경로가 파이썬과 같은지는
// scripts/demos/check.mjs가 확인한다.
import D from './data/nav2-astar.json';
import { C, alpha, box, dot, line, span, step, text, widthOf } from './kit.js';

export const FREE = 0;
export const UNKNOWN = -1;
export const OCC = 100;
const R_INS = 3;
const R_INF = 8;
const GAMMA = 0.5;
const ETA = 10;
const S2 = Math.sqrt(2);
export const MOVES = [[-1, 0, 1], [1, 0, 1], [0, -1, 1], [0, 1, 1], [-1, -1, S2], [-1, 1, S2], [1, -1, S2], [1, 1, S2]];

export function readMap() {
  const grid = new Int8Array(D.w * D.h);
  let k = 0;
  for (const [, c, n] of D.map.matchAll(/([ufo])(\d*)/g)) {
    const e = k + (+n || 1);
    grid.fill(c === 'f' ? FREE : c === 'o' ? OCC : UNKNOWN, k, e);
    k = e;
  }
  return grid;
}
// 식 (2): 빈 곳이 아닌 셀까지의 거리(r_inf 밖은 ∞) · 식 (3): 셀 비용
export function costmap(grid) {
  const { w, h } = D;
  const disk = [];
  for (let di = -R_INF; di <= R_INF; di++) for (let dj = -R_INF; dj <= R_INF; dj++) if (Math.sqrt(di * di + dj * dj) <= R_INF) disk.push([di, dj, Math.sqrt(di * di + dj * dj)]);
  const d = new Float64Array(w * h).fill(Infinity);
  for (let i = 0; i < h; i++)
    for (let j = 0; j < w; j++) {
      const u = i * w + j;
      if (grid[u] === FREE) continue;
      d[u] = 0;
      // 둘레가 모두 막힌 셀은 빈 곳에 가장 가까운 셀이 될 수 없다
      if ((!i || grid[u - w] !== FREE) && (i === h - 1 || grid[u + w] !== FREE) && (!j || grid[u - 1] !== FREE) && (j === w - 1 || grid[u + 1] !== FREE)) continue;
      for (const [di, dj, r] of disk) {
        const a = i + di;
        const b = j + dj;
        if (a >= 0 && a < h && b >= 0 && b < w && r < d[a * w + b]) d[a * w + b] = r;
      }
    }
  const c = d.map((x) => (x <= R_INS ? Infinity : x <= R_INF ? 1 + ETA * Math.exp(-GAMMA * (x - R_INS)) : 1));
  return { c, d };
}
const octile = (i, j) => {
  const di = Math.abs(i - D.goal[0]);
  const dj = Math.abs(j - D.goal[1]);
  return Math.max(di, dj) + (S2 - 1) * Math.min(di, dj);
};
// 식 (4) · (5): 8-이웃 A*. hw = 0이면 Dijkstra. order는 닫힌(넓힌) 차례, fs는 그때 꺼낸 f
export function astar(c, hw = 1) {
  const { w, h } = D;
  const s = D.start[0] * w + D.start[1];
  const t = D.goal[0] * w + D.goal[1];
  const g = new Float64Array(w * h).fill(Infinity);
  const parent = new Int32Array(w * h).fill(-1);
  const closed = new Uint8Array(w * h);
  const order = [];
  const fs = [];
  // 이진 힙: [f, 넣은 차례, 셀]
  const heap = [[hw * octile(...D.start), 0, s]];
  const less = (a, b) => a[0] < b[0] || (a[0] === b[0] && a[1] < b[1]);
  const push = (x) => {
    let k = heap.push(x) - 1;
    for (let q; k && less(x, heap[(q = (k - 1) >> 1)]); k = q) heap[k] = heap[q];
    heap[k] = x;
  };
  const pop = () => {
    const top = heap[0];
    const x = heap.pop();
    const n = heap.length;
    if (n) {
      let k = 0;
      for (let q; (q = 2 * k + 1) < n; k = q) {
        if (q + 1 < n && less(heap[q + 1], heap[q])) q++;
        if (!less(heap[q], x)) break;
        heap[k] = heap[q];
      }
      heap[k] = x;
    }
    return top;
  };
  g[s] = 0;
  let tick = 0;
  while (heap.length) {
    const [f, , u] = pop();
    if (closed[u]) continue;
    closed[u] = 1;
    order.push(u);
    fs.push(f);
    if (u === t) break;
    const ui = Math.floor(u / w);
    const uj = u % w;
    for (const [di, dj, len] of MOVES) {
      const vi = ui + di;
      const vj = uj + dj;
      if (vi < 0 || vi >= h || vj < 0 || vj >= w) continue;
      const v = vi * w + vj;
      if (c[v] === Infinity || (di && dj && (c[ui * w + vj] === Infinity || c[vi * w + uj] === Infinity))) continue;
      const wuv = (len * (c[u] + c[v])) / 2;
      if (!closed[v] && g[u] + wuv < g[v]) {
        g[v] = g[u] + wuv;
        parent[v] = u;
        push([g[v] + hw * octile(vi, vj), ++tick, v]);
      }
    }
  }
  const path = [];
  if (closed[t]) for (let u = t; u >= 0; u = parent[u]) path.push(u);
  const len = path.reduce((a, u, k) => (k ? a + Math.hypot(Math.floor(u / w) - Math.floor(path[k - 1] / w), (u % w) - (path[k - 1] % w)) : 0), 0);
  return { path: path.reverse(), len, g: g[t], n: order.length, order: Int32Array.from(order), fs: Float64Array.from(fs), closed };
}
let memo;
export function run() {
  if (memo) return memo;
  const grid = readMap();
  const { c, d } = costmap(grid);
  return (memo = { grid, c, d, astar: astar(c, 1), dijkstra: astar(c, 0) });
}

const rgb = (hex) => [1, 3, 5].map((k) => parseInt(hex.slice(k, k + 2), 16));
const mix = (a, b, t) => a.map((x, k) => Math.round(x + (b[k] - x) * t));
const pack = ([r, g, b]) => (255 << 24) | (b << 16) | (g << 8) | r;
const num = (n) => Math.round(n).toLocaleString('en-US');
const FLOOR = rgb('#182234');
// 시간표: 지도 → 팽창 → 탐색(두 방식 모두 같은 빠르기로 넓힌다) → 경로 → 견줌
const T1 = 0.07;
const T2 = 0.24;
const RATE = 0.52;

export default {
  ratio: 2.2,
  ratioSm: 0.655,
  seconds: 20,
  still: 0.95,
  choices: [{ key: 'way', label: '탐색', options: [['astar', 'A*'], ['dijkstra', 'Dijkstra']] }],
  create({ way = 'astar' } = {}) {
    const all = run();
    const { grid, c, d } = all;
    const { w: MW, h: MH } = D;
    const me = all[way];
    const isA = way === 'astar';
    const nd = all.dijkstra.n;
    const T3 = T2 + (RATE * me.n) / nd;
    const T4 = T3 + 0.1;
    const T5 = T4 + 0.1;
    const xy = me.path.map((u) => [(u % MW) + 0.5, Math.floor(u / MW) + 0.5]);
    // 색 표: 바탕(벽 · 빈 곳) · 팽창한 바탕 · 넓힌 셀
    const N = MW * MH;
    const raw = new Int32Array(N);
    const base = new Int32Array(N);
    const hit = new Int32Array(N);
    const extra = new Int32Array(N);
    const fresh = pack(rgb('#d6ecff'));
    for (let u = 0; u < N; u++) {
      const wall = grid[u] === OCC;
      raw[u] = wall ? pack(rgb(C.fg2)) : grid[u] === FREE ? pack(FLOOR) : 0;
      const col = c[u] === Infinity ? mix(FLOOR, rgb(C.red), 0.42) : c[u] > 1 ? mix(FLOOR, rgb(C.orange), 0.1 + 0.035 * (c[u] - 1)) : FLOOR;
      base[u] = grid[u] === FREE ? pack(col) : raw[u];
      extra[u] = pack(mix(FLOOR, rgb(C.violet), 0.5));
    }
    me.order.forEach((u, k) => (hit[u] = pack(mix(FLOOR, rgb(C.blue), 0.62 - 0.36 * (k / me.n)))));
    const rest = (isA ? all.dijkstra : me).order.filter((u) => !all.astar.closed[u]);
    const px = new Int32Array(N);
    let cv = null;
    let img = null;
    const count = (p) => (p < T2 ? 0 : Math.max(1, Math.round(me.n * span(p, T2, T3))));
    const radius = (p) => R_INF * span(p, T1, T2 - 0.03);
    function paint(p) {
      const r = radius(p);
      if (r <= 0) px.set(raw);
      else if (r >= R_INF) px.set(base);
      else for (let u = 0; u < N; u++) px[u] = d[u] <= r ? base[u] : raw[u];
      const n = count(p);
      const { order } = me;
      for (let k = 0; k < n; k++) px[order[k]] = hit[order[k]];
      if (p < T3) for (let k = Math.max(0, n - 500); k < n; k++) px[order[k]] = fresh;
      const m = Math.round(rest.length * span(p, T4, T5));
      for (let k = 0; k < m; k++) px[rest[k]] = extra[rest[k]];
      if (!cv) {
        if (typeof document === 'undefined') return;
        cv = document.createElement('canvas');
        cv.width = MW;
        cv.height = MH;
        img = new ImageData(new Uint8ClampedArray(px.buffer), MW, MH);
      }
      cv.getContext('2d').putImageData(img, 0, 0);
    }
    const phase = (p) => (p < T1 ? 0 : p < T2 ? 1 : p < T3 ? 2 : p < T4 ? 3 : 4);
    const less = num(nd - all.astar.n);
    const SAY = [
      ['저장해 둔 지도를 읽습니다', '밝은 선은 벽, 남색은 빈 곳, 검은 곳은 미확인입니다'],
      ['벽 둘레를 부풀려 거리를 두게 합니다', '3셀 안은 통행 불가, 8셀까지는 비용을 더합니다'],
      isA ? ['f = g + h가 가장 작은 셀부터 넓힙니다', '지나온 비용 g에 목표까지 어림한 거리 h(휴리스틱)를 더합니다'] : ['지나온 비용 g가 가장 작은 셀부터 넓힙니다', '목표 쪽을 모르므로(h = 0) 사방으로 퍼집니다'],
      ['목표에 닿아 거꾸로 되짚습니다', '부모 셀을 따라가면 비용이 가장 작은 경로입니다'],
      isA ? ['같은 경로 비용을 더 적은 셀로 찾았습니다', `보라는 Dijkstra라면 더 넓혔을 ${num(rest.length)}셀입니다`] : ['경로 비용은 같지만 더 많이 넓혔습니다', `보라는 A*라면 넓히지 않았을 ${num(rest.length)}셀입니다`],
    ];
    const LEG = [
      [C.fg2, '벽'],
      [pack2(mix(FLOOR, rgb(C.red), 0.42)), '통행 불가'],
      [pack2(mix(FLOOR, rgb(C.orange), 0.4)), '비용 띠'],
      [pack2(mix(FLOOR, rgb(C.blue), 0.5)), '넓힌 셀'],
      [C.green, '경로'],
    ];
    function pack2(a) {
      return `rgb(${a.join(',')})`;
    }
    return {
      draw(g, { w: W, h: H, sm, p }) {
        const size = sm ? 11 : 12;
        paint(p);
        // 1) 지도: 벽이 있는 부분만 잘라 키운다(셀 좌표 그대로)
        const [cx, cy, cw, ch] = [3, 4, 345, 287];
        const pad = sm ? 10 : 14;
        const k = sm ? (W - pad * 2) / cw : (H - pad * 2) / ch;
        const X = (x) => pad + (x - cx) * k;
        const Y = (y) => pad + (y - cy) * k;
        g.imageSmoothingEnabled = false;
        if (cv) g.drawImage(cv, cx, cy, cw, ch, pad, pad, cw * k, ch * k);
        // 경로: 목표에서 거꾸로
        const m = Math.round((xy.length - 1) * step(p, T3, T4));
        if (m > 0) {
          const pts = xy.slice(xy.length - 1 - m).map(([x, y]) => [X(x), Y(y)]);
          line(g, pts, { color: C.bg, lw: sm ? 5 : 7 });
          line(g, pts, { color: C.green, lw: sm ? 2.5 : 3.5 });
        }
        [[xy[0], '시작 S', C.fg, 1], [xy[xy.length - 1], '목표 G', C.orange, 0]].forEach(([[x, y], s, col, right]) => {
          dot(g, X(x), Y(y), sm ? 4.5 : 6, col, C.bg);
          text(g, s, X(x) + (right ? 1 : -1) * (sm ? 8 : 11), Y(y) - (right ? 4 : 0), { size: size + 1, color: col, weight: 700, align: right ? 'left' : 'right', halo: 4 });
        });
        // 2) 지금 하는 일
        const x0 = sm ? pad : pad + cw * k + 34;
        const pw = W - x0 - (sm ? pad : 22);
        const ph = phase(p);
        let y = sm ? pad + ch * k + 22 : 46;
        text(g, SAY[ph][0], x0, y, { size: sm ? 14 : 18, color: C.fg, weight: 700, max: pw });
        text(g, SAY[ph][1], x0, y + (sm ? 20 : 29), { size: sm ? 11.5 : 13.5, color: C.fg2, max: pw });
        // 3) 넓힌 셀 수: 고른 방식은 자라고, 다른 방식은 끝에서 견준다
        y += sm ? 52 : 96;
        text(g, '넓힌 셀 수(확장 노드)', x0, y, { size: size + 1, color: C.fg, weight: 600 });
        const lw = sm ? 56 : 66;
        const nw = sm ? 50 : 58;
        const bw = pw - lw - nw;
        const bh = sm ? 12 : 20;
        const gap = sm ? 22 : 38;
        y += sm ? 20 : 34;
        [['astar', 'A*', C.blue], ['dijkstra', 'Dijkstra', C.violet]].forEach(([key, name, col], r) => {
          const mine = key === way;
          const yy = y + r * gap;
          const v = mine ? count(p) : all[key].n * step(p, T4, T5);
          text(g, name, x0, yy, { size: size + 1, color: mine ? C.fg : C.mute, weight: mine ? 700 : 500 });
          box(g, x0 + lw, yy - bh / 2, bw, bh, { r: 4, fill: C.panel, stroke: C.line });
          if (v > 0) box(g, x0 + lw, yy - bh / 2, Math.max(3, (bw * v) / nd), bh, { r: 4, fill: mine ? col : alpha(col, 0.55) });
          text(g, v > 0 ? num(v) : '–', x0 + pw, yy, { size: size + 1, color: v > 0 ? (mine ? C.fg : C.fg2) : C.mute, weight: 600, align: 'right', mono: true });
        });
        // 4) 꺼낸 셀의 f: h가 있으면 처음부터 목표까지의 어림에서 시작한다
        y += gap + (sm ? 28 : 62);
        text(g, isA ? '방금 꺼낸 셀의 f = g + h' : '방금 꺼낸 셀의 f = g (h = 0)', x0, y, { size: size + 1, color: C.fg, weight: 600 });
        y += sm ? 18 : 34;
        const n = count(p);
        const fv = n ? me.fs[n - 1] : 0;
        const FX = (v) => x0 + (bw + lw) * (v / me.g);
        box(g, x0, y - bh / 2, bw + lw, bh, { r: 4, fill: C.panel, stroke: C.line });
        if (n) {
          const h0 = me.fs[0];
          box(g, x0, y - bh / 2, Math.max(3, FX(fv) - x0), bh, { r: 4, fill: C.blue });
          if (h0 > 0) box(g, x0, y - bh / 2, FX(h0) - x0, bh, { r: 4, fill: alpha(C.orange, 0.9) });
          text(g, fv.toFixed(1), x0 + pw, y, { size: size + 1, color: C.fg, weight: 600, align: 'right', mono: true });
          y += sm ? 17 : 27;
          // 막대의 두 색이 g와 h로 읽히지 않게 무엇인지 적는다(주황 = 출발 셀의 h, 파랑 = 그 뒤로 커진 만큼)
          if (h0 > 0) {
            const s0 = `출발 때 어림 ${h0.toFixed(1)}`;
            text(g, s0, x0, y, { size, color: C.orange });
            text(g, `+ 커진 만큼 ${(fv - h0).toFixed(1)}`, x0 + widthOf(g, s0, { size }) + 6, y, { size, color: C.blue });
          }
          if (p >= T3) text(g, `경로 비용 ${me.g.toFixed(2)}`, x0 + bw + lw, y, { size, color: C.green, weight: 600, align: 'right' });
        } else {
          text(g, '–', x0 + pw, y, { size: size + 1, color: C.mute, align: 'right', mono: true });
          y += sm ? 17 : 27;
        }
        // 5) 색 풀이
        const leg = [...LEG];
        if (p >= T4) leg.push([pack2(mix(FLOOR, rgb(C.violet), 0.5)), 'Dijkstra만']);
        let lx = x0;
        let ly = sm ? H - 24 : H - 40;
        leg.forEach(([col, name]) => {
          const tw = widthOf(g, name, { size }) + 18;
          if (lx + tw > x0 + pw + 1) {
            lx = x0;
            ly += sm ? 17 : 22;
          }
          box(g, lx, ly - 5, 10, 10, { r: 2, fill: col });
          text(g, name, lx + 15, ly, { size, color: C.fg2 });
          lx += tw + (sm ? 9 : 16);
        });
      },
      read(p) {
        const n = count(p);
        return [
          ['단계', ['지도 읽기', '장애물 팽창', '셀 넓히기', '경로 되짚기', '비교'][phase(p)]],
          ['넓힌 셀', `${num(n)}셀`],
          ['경로 비용', p >= T3 ? me.g.toFixed(2) : p >= T2 ? '찾는 중' : '–'],
          ['경로 길이', p >= T4 ? `${me.len.toFixed(1)}셀` : '–'],
        ];
      },
    };
  },
};
