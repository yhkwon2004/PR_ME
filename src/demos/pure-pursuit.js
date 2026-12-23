// ROS 2 Nav2: A* 경로를 Pure Pursuit로 따라가기 — 전방 주시점 · 원호(곡률 k) · 횡방향 오차.
// public/code/ros2-nav2/nav_grid.py의 pursuit_step · simulate_pursuit를 그대로 옮긴 계산을 브라우저에서 돌린다(합성 시뮬레이션).
// 경로는 같은 코드의 A* 결과(scripts/demos/nav2_astar.py → data/pure-pursuit.json)이고, 궤적 · 오차 · 곡률이 파이썬과 같은지는
// scripts/demos/check.mjs가 확인한다. 바탕 지도와 통행 불가 셀은 nav2-astar.js의 계산을 같이 쓴다.
import D from './data/pure-pursuit.json';
import M from './data/nav2-astar.json';
import { FREE, MOVES, OCC, costmap, readMap } from './nav2-astar.js';
import { C, alpha, box, dot, lerp, line, plot, span, step, text } from './kit.js';

export const L_DS = [3, 6, 12];
const V = 0.5;
const DT = 1;
const EPS = 1;
const N_W = 20;
const N_MAX = 20000;

// 셀 경로 → 연속 좌표 (x, y) = (열, H − 1 − 행), 단위는 셀
export function pathXY() {
  let [i, j] = M.start;
  const P = [[j, M.h - 1 - i]];
  for (const ch of D.path) {
    i += MOVES[ch][0];
    j += MOVES[ch][1];
    P.push([j, M.h - 1 - i]);
  }
  return P;
}
const hyp = (x, y) => Math.sqrt(x * x + y * y);
export function distToPath(x, y, P) {
  let best = Infinity;
  for (let m = 0; m < P.length - 1; m++) {
    const [ax, ay] = P[m];
    const bx = P[m + 1][0] - ax;
    const by = P[m + 1][1] - ay;
    const lam = Math.min(1, Math.max(0, ((x - ax) * bx + (y - ay) * by) / (bx * bx + by * by)));
    best = Math.min(best, hyp(ax + lam * bx - x, ay + lam * by - y));
  }
  return best;
}
export function lookahead(P, x, y, s, ld) {
  for (let m = s; m < P.length - 1; m++) {
    const [ax, ay] = P[m];
    const [bx, by] = P[m + 1];
    if (hyp(bx - x, by - y) >= ld) {
      const dx = bx - ax;
      const dy = by - ay;
      const fx = ax - x;
      const fy = ay - y;
      const dd = dx * dx + dy * dy;
      const fd = fx * dx + fy * dy;
      const disc = Math.max(fd * fd - dd * (fx * fx + fy * fy - ld * ld), 0);
      const lam = Math.min(Math.max((-fd + Math.sqrt(disc)) / dd, 0), 1);
      return [ax + lam * dx, ay + lam * dy];
    }
  }
  return P[P.length - 1];
}
export function simulate(P, ld) {
  const G = P[P.length - 1];
  let [x, y] = P[0];
  let th = Math.atan2(P[1][1] - y, P[1][0] - x);
  let s = 0;
  let reached = false;
  const traj = [[x, y, th]];
  const e = [0];
  const k = [];
  const q = [];
  const al = [];
  for (let n = 0; n < N_MAX; n++) {
    if (hyp(G[0] - x, G[1] - y) < EPS) {
      reached = true;
      break;
    }
    let best = Infinity;
    let at = s;
    for (let m = s; m < Math.min(P.length, s + N_W); m++) {
      const r = hyp(P[m][0] - x, P[m][1] - y);
      if (r < best) [best, at] = [r, m];
    }
    s = at;
    const t = lookahead(P, x, y, s, ld);
    let a = Math.atan2(t[1] - y, t[0] - x) - th;
    a = Math.atan2(Math.sin(a), Math.cos(a));
    const kk = (2 * Math.sin(a)) / Math.max(hyp(t[0] - x, t[1] - y), 1e-9);
    const om = V * kk;
    const mid = th + 0.5 * om * DT;
    x += V * DT * Math.cos(mid);
    y += V * DT * Math.sin(mid);
    th += om * DT;
    traj.push([x, y, th]);
    e.push(distToPath(x, y, P));
    k.push(kk);
    q.push(t);
    al.push(a);
  }
  const top = (v) => v.reduce((m, z) => Math.max(m, Math.abs(z)), 0);
  return { traj, e, k, q, al, reached, steps: traj.length - 1, maxE: top(e), meanE: e.reduce((a, v) => a + v, 0) / (e.length - 1), maxK: top(k) };
}
let memo;
export function run() {
  if (memo) return memo;
  const P = pathXY();
  return (memo = { P, sweep: Object.fromEntries(L_DS.map((l) => [l, simulate(P, l)])) });
}

let mapCv = null;
function mapCanvas() {
  if (mapCv || typeof document === 'undefined') return mapCv;
  const grid = readMap();
  const { c } = costmap(grid);
  mapCv = document.createElement('canvas');
  mapCv.width = M.w;
  mapCv.height = M.h;
  const cx = mapCv.getContext('2d');
  const im = cx.createImageData(M.w, M.h);
  grid.forEach((v, u) => {
    const col = v === OCC ? [195, 204, 216, 255] : v !== FREE ? [0, 0, 0, 0] : c[u] === Infinity ? [74, 44, 52, 255] : [24, 34, 52, 255];
    im.data.set(col, u * 4);
  });
  cx.putImageData(im, 0, 0);
  return mapCv;
}

// 시간표: 온 지도 → 다가가기 → 달리기 → 온 지도 → 첫 모퉁이에서 세 값 견주기
const T0 = 0.05;
const T1 = 0.11;
const T2 = 0.8;
const T3 = 0.85;
const T4 = 0.88;
const T5 = 0.94;
const CORNER = [31, 238];

export default {
  ratio: 2.2,
  ratioSm: 0.645,
  seconds: 26,
  still: 1,
  choices: [{ key: 'ld', label: '전방 주시 거리', options: [[12, '12셀'], [6, '6셀'], [3, '3셀']] }],
  create({ ld = 12 } = {}) {
    const { P, sweep } = run();
    const me = sweep[ld];
    const N = me.steps;
    // 모퉁이는 천천히, 곧은 길은 빠르게 보여 준다(걸음마다의 계산은 그대로)
    const turn = me.al.map((a) => Math.min(1, Math.abs(Math.sin(a)) / 0.4));
    const near = turn.map((_, n) => {
      let s = 0;
      for (let m = n - 25; m <= n + 25; m++) s += turn[Math.min(N - 1, Math.max(0, m))];
      return s / 51;
    });
    const cum = [0];
    near.forEach((v) => cum.push(cum[cum.length - 1] + 1 + 5 * v));
    const at = (p) => {
      const v = span(p, T1, T2) * cum[N];
      let a = 0;
      let b = N;
      while (b - a > 1) {
        const m = (a + b) >> 1;
        if (cum[m] <= v) a = m;
        else b = m;
      }
      return v >= cum[N] ? N : a + (v - cum[a]) / (cum[a + 1] - cum[a]);
    };
    // 카메라: 앞뒤 걸음의 평균을 따라가 흔들리지 않는다
    const sum = [[0, 0]];
    me.traj.forEach(([x, y]) => sum.push([sum[sum.length - 1][0] + x, sum[sum.length - 1][1] + y]));
    const mean = (n) => {
      const a = Math.max(0, n - 30);
      const b = Math.min(N, n + 50);
      return [0, 1].map((k) => (sum[b + 1][k] - sum[a][k]) / (b + 1 - a));
    };
    const cam = me.traj.map((_, n) => mean(n));
    const pose = (f) => {
      const a = Math.floor(f);
      const t = f - a;
      const p = me.traj[a];
      const q = me.traj[Math.min(N, a + 1)];
      return p.map((v, k) => lerp(v, q[k], t));
    };
    const runMax = me.e.reduce((m, v) => (m.push(Math.max(m.length ? m[m.length - 1] : 0, v)), m), []);
    const runK = me.k.reduce((m, v) => (m.push(Math.max(m[m.length - 1], Math.abs(v))), m), [0]);
    const END = { 3: ['경로에 바짝 붙지만 크게 꺾습니다', '주시점이 가까우면 작은 어긋남에도 바로 돕니다'], 6: ['중간만큼 붙고 중간만큼 꺾습니다', '모퉁이 안쪽을 조금 가로지릅니다'], 12: ['부드럽지만 모퉁이를 가로지릅니다', '주시점이 멀면 덜 꺾는 대신 경로에서 벗어납니다'] }[ld];
    const say = (p, n) => {
      if (p < T1) return ['A*가 찾은 경로를 로봇이 따라갑니다', `로봇에서 ${ld}셀 떨어진 경로 위의 점이 주시점입니다`];
      if (p >= T4) return END;
      if (p >= T2) return ['목표에 도착했습니다', '지나온 길을 경로와 겹쳐 봅니다'];
      return near[Math.min(N - 1, n)] > 0.22 ? ['주시점 쪽으로 원호를 그리며 돕니다', '방향각 α가 클수록 곡률 k = 2·sin α / l_d도 커집니다'] : ['주시점이 거의 정면이라 곧게 갑니다', 'α가 0에 가까우면 곡률 k도 0에 가깝습니다'];
    };
    return {
      draw(g, { w: W, h: H, sm, p }) {
        const size = sm ? 11 : 12;
        const pad = sm ? 10 : 14;
        const vw = sm ? W - pad * 2 : Math.round(W * 0.585);
        const vh = sm ? Math.round(H * 0.465) : H - pad * 2;
        const f = at(p);
        const n = Math.floor(f);
        // 1) 화면(카메라)
        const all = { c: [174, 148], k: Math.min(vw / 350, vh / 292) };
        const close = sm ? 6.4 : 9;
        const shot = p < T2 ? { c: pose2(cam, f, N), k: close, t: step(p, T0, T1) } : p < T3 ? { c: cam[N], k: close, t: 1 - step(p, T2, T3) } : { c: sm ? [CORNER[0] + 1, CORNER[1] + 1] : CORNER, k: sm ? 6.6 : 12, t: step(p, T4, T5) };
        const k = all.k * (shot.k / all.k) ** shot.t;
        const u = (1 / k - 1 / shot.k) / (1 / all.k - 1 / shot.k);
        const cx = lerp(shot.c[0], all.c[0], u);
        const cy = lerp(shot.c[1], all.c[1], u);
        const X = (x) => pad + vw / 2 + (x - cx) * k;
        const Y = (y) => pad + vh / 2 - (y - cy) * k;
        g.save();
        g.beginPath();
        g.roundRect(pad, pad, vw, vh, 10);
        g.clip();
        const cv = mapCanvas();
        if (cv) {
          g.imageSmoothingEnabled = false;
          g.drawImage(cv, X(-0.5), Y(M.h - 0.5), M.w * k, M.h * k);
        }
        const big = k > all.k * 2;
        const wide = big ? 1 : 0.7;
        line(g, P.map(([x, y]) => [X(x), Y(y)]), { color: C.blue, lw: 2.5 * wide, dash: big ? [7, 6] : [4, 3], cap: 'butt' });
        const final = p >= T4;
        const lab = step(p, T4 + 0.02, T5);
        if (final)
          L_DS.filter((l) => l !== ld).forEach((l) => line(g, sweep[l].traj.map(([x, y]) => [X(x), Y(y)]), { color: alpha(C.fg2, 0.75 * lab), lw: 2, dash: l === 3 || (l === 6 && ld === 3) ? [2, 4] : null }));
        const [x, y, th] = pose(f);
        line(g, [...me.traj.slice(0, n + 1), [x, y]].map(([a, b]) => [X(a), Y(b)]), { color: C.green, lw: big ? 3.5 : 2.5 });
        const S = P[0];
        const G = P[P.length - 1];
        [[S, '시작 S', C.fg, 1], [G, '목표 G', C.orange, -1]].forEach(([[a, b], s, col, side]) => {
          dot(g, X(a), Y(b), sm ? 4.5 : 6, col, C.bg);
          text(g, s, X(a) + side * (sm ? 9 : 12), Y(b) - (sm ? 6 : 8), { size: size + 1, color: col, weight: 700, align: side > 0 ? 'left' : 'right', halo: 4 });
        });
        if (p < T2 + 0.02 && big) {
          // 주시 거리 원 · 주시점 · 지금 자세에서 주시점까지의 원호
          const q = n < N ? aim(me, n, f - n) : G;
          let a = Math.atan2(q[1] - y, q[0] - x) - th;
          a = Math.atan2(Math.sin(a), Math.cos(a));
          const lq = hyp(q[0] - x, q[1] - y);
          g.beginPath();
          g.arc(X(x), Y(y), ld * k, 0, 7);
          g.fillStyle = alpha(C.orange, 0.06);
          g.fill();
          g.setLineDash([4, 5]);
          g.lineWidth = 1.2;
          g.strokeStyle = alpha(C.orange, 0.6);
          g.stroke();
          g.setLineDash([]);
          // 바라보는 방향과 α
          line(g, [[X(x), Y(y)], [X(x + ld * Math.cos(th)), Y(y + ld * Math.sin(th))]], { color: alpha(C.fg, 0.5), lw: 1.5, dash: [3, 4] });
          const arc = [];
          for (let t = 0; t <= 20; t++) {
            const w = (2 * a * t) / 20;
            arc.push(Math.abs(a) < 1e-4 ? [X(x + (lq * t * Math.cos(th)) / 20), Y(y + (lq * t * Math.sin(th)) / 20)] : [X(x + (lq / (2 * Math.sin(a))) * (Math.sin(th + w) - Math.sin(th))), Y(y - (lq / (2 * Math.sin(a))) * (Math.cos(th + w) - Math.cos(th)))]);
          }
          line(g, arc, { color: C.orange, lw: 3 });
          // α: 바라보는 방향(점선)과 주시점 방향 사이 — 원이 너무 작거나 α가 거의 0이면 적지 않는다
          const seen = ld * k > 45 ? span(Math.abs(a), 0.07, 0.14) : 0;
          if (seen > 0) {
            const R = ld * k * 0.72;
            const off = (Math.sign(a) * -12) / R;
            g.globalAlpha = seen;
            line(g, [[X(x), Y(y)], [X(q[0]), Y(q[1])]], { color: alpha(C.orange, 0.45), lw: 1.2 });
            line(g, Array.from({ length: 9 }, (_, t) => [X(x) + R * Math.cos(th + (a * t) / 8), Y(y) - R * Math.sin(th + (a * t) / 8)]), { color: C.fg, lw: 1.6 });
            text(g, 'α', X(x) + R * Math.cos(th + off), Y(y) - R * Math.sin(th + off), { size: size + 2, color: C.fg, weight: 700, align: 'center', halo: 4 });
            g.globalAlpha = 1;
          }
          dot(g, X(q[0]), Y(q[1]), sm ? 5 : 6.5, C.orange, C.bg);
          const ux = Math.cos(th + a);
          const right = ux >= -0.2;
          text(g, '주시점', X(q[0]) + (right ? 1 : -1) * (sm ? 9 : 12), Y(q[1]) + (Math.sin(th + a) > 0.5 ? -8 : 12), { size: size + 1, color: C.orange, weight: 700, align: right ? 'left' : 'right', halo: 4 });
        }
        if (!final) robot(g, X(x), Y(y), th, big ? (sm ? 9 : 12) : 7);
        if (lab > 0) {
          g.globalAlpha = lab;
          L_DS.forEach((l) => {
            const T = sweep[l].traj;
            const [i, dx, dy, al] = { 3: [36, -14, 0, 'right'], 6: [16, -16, -18, 'right'], 12: [26, 14, 0, 'left'] }[l];
            const a = [X(T[i][0]), Y(T[i][1])];
            const b = [a[0] + dx * (sm ? 0.8 : 1), a[1] + dy];
            const on = l === ld;
            line(g, [a, b], { color: on ? C.green : C.fg2, lw: 1.2 });
            dot(g, a[0], a[1], 3, on ? C.green : C.fg2);
            text(g, `l_d ${l}`, b[0] + (al === 'left' ? 4 : -4), b[1], { size: size + 1, color: on ? C.green : C.fg2, weight: on ? 700 : 600, align: al, halo: 4 });
          });
          g.globalAlpha = 1;
        }
        // 색 풀이
        const keys = [[C.blue, 'A* 경로', [5, 4]], [C.green, '지나온 길'], ['rgb(74,44,52)', '통행 불가']];
        const kw = sm ? 206 : 238;
        box(g, pad + 8, pad + vh - (sm ? 27 : 32), kw, sm ? 20 : 24, { r: 6, fill: alpha(C.bg, 0.82) });
        keys.forEach(([col, s, dash], r) => {
          const a = pad + 16 + r * (sm ? 68 : 79);
          const b = pad + vh - (sm ? 17 : 20);
          if (r < 2) line(g, [[a, b], [a + 14, b]], { color: col, lw: 2.5, dash, cap: 'butt' });
          else box(g, a + 2, b - 5, 10, 10, { r: 2, fill: col, stroke: alpha(C.red, 0.55) });
          text(g, s, a + 18, b, { size, color: C.fg2 });
        });
        g.restore();
        box(g, pad, pad, vw, vh, { r: 10, stroke: C.line });
        // 2) 지금 하는 일
        const x0 = sm ? pad : pad + vw + 30;
        const pw = W - x0 - (sm ? pad : 22);
        const [head, sub] = say(p, n);
        const y0 = sm ? pad + vh + 22 : 46;
        text(g, head, x0, y0, { size: sm ? 14 : 18, color: C.fg, weight: 700, max: pw });
        text(g, sub, x0, y0 + (sm ? 20 : 29), { size: sm ? 11.5 : 13, color: C.fg2, max: pw });
        // 3) 횡방향 오차
        const gx = x0 + (sm ? 20 : 24);
        const gy = y0 + (sm ? 62 : 104);
        const gh = sm ? H * 0.145 : H * 0.29;
        const A = plot(g, { x: gx, y: gy, w: pw - (gx - x0) - 4, h: gh, x0: 0, x1: 880, y0: 0, y1: 4, yt: [0, 2, 4], xt: [[0, '0'], [400, '400'], [800, '800스텝']], title: '경로에서 벗어난 거리(횡방향 오차, 셀)', size });
        if (final) L_DS.filter((l) => l !== ld).forEach((l) => line(g, sweep[l].e.map((v, i) => [A.X(i), A.Y(v)]), { color: alpha(C.fg2, 0.45 * lab), lw: 1.2 }));
        if (n > 0) line(g, me.e.slice(0, n + 1).map((v, i) => [A.X(i), A.Y(v)]), { color: C.green, lw: 2 });
        dot(g, A.X(n), A.Y(me.e[n]), 3.5, C.fg);
        // 4) 세 값 견주기
        const ty = gy + gh + (sm ? 46 : 66);
        const rh = sm ? 19 : 30;
        const col = [x0, x0 + pw * 0.62, x0 + pw];
        text(g, '전방 주시 거리', col[0], ty, { size, color: C.mute });
        text(g, '최대 오차', col[1], ty, { size, color: C.mute, align: 'right' });
        text(g, '최대 곡률 |k|', col[2], ty, { size, color: C.mute, align: 'right' });
        L_DS.forEach((l, r) => {
          const yy = ty + rh * (r + 1);
          const on = l === ld;
          const show = on ? n > 0 : lab > 0.5;
          const c = on ? C.fg : C.fg2;
          line(g, [[x0, yy - rh / 2], [x0 + pw, yy - rh / 2]], { color: C.grid, lw: 1, cap: 'butt' });
          text(g, `l_d = ${l}셀`, col[0], yy, { size: size + 1, color: on ? C.green : C.fg2, weight: on ? 700 : 500 });
          text(g, show ? `${(on ? runMax[n] : sweep[l].maxE).toFixed(2)}셀` : '–', col[1], yy, { size: size + 1, color: show ? c : C.mute, weight: on ? 700 : 500, align: 'right' });
          text(g, show ? (on ? runK[n] : sweep[l].maxK).toFixed(3) : '–', col[2], yy, { size: size + 1, color: show ? c : C.mute, weight: on ? 700 : 500, align: 'right' });
        });
      },
      read(p) {
        const n = Math.floor(at(p));
        if (p >= T4) return [['진행', `도착 · ${N}스텝`], ['최대 오차', `${me.maxE.toFixed(2)}셀`], ['평균 오차', `${me.meanE.toFixed(2)}셀`], ['최대 곡률 |k|', `${me.maxK.toFixed(3)} /셀`]];
        const kk = me.k[Math.min(n, N - 1)];
        const sign = (v, d) => `${v < 0 ? '−' : '+'}${Math.abs(v).toFixed(d)}`;
        const a = (me.al[Math.min(n, N - 1)] * 180) / Math.PI;
        return [
          ['진행', n >= N ? `도착 · ${N}스텝` : `${n}스텝`],
          ['주시점 방향각 α', n >= N ? '–' : `${sign(a, 1)}°`],
          ['곡률 k', n >= N ? '–' : `${sign(kk, 3)} /셀`],
          ['횡방향 오차', `${me.e[n].toFixed(2)}셀`],
        ];
      },
    };
  },
};
function pose2(cam, f, N) {
  const a = Math.floor(f);
  const b = Math.min(N, a + 1);
  return [0, 1].map((k) => lerp(cam[a][k], cam[b][k], f - a));
}
// 걸음 사이의 주시점: 두 걸음의 답을 잇는다
function aim(me, n, t) {
  const a = me.q[n];
  const b = me.q[Math.min(me.q.length - 1, n + 1)];
  return [lerp(a[0], b[0], t), lerp(a[1], b[1], t)];
}
function robot(g, x, y, th, r) {
  const at = (a, d) => [x + Math.cos(th + a) * d, y - Math.sin(th + a) * d];
  const pts = [at(0, r * 1.35), at(2.45, r), at(Math.PI, r * 0.45), at(-2.45, r)];
  g.beginPath();
  pts.forEach(([a, b], k) => (k ? g.lineTo(a, b) : g.moveTo(a, b)));
  g.closePath();
  g.lineJoin = 'round';
  g.lineWidth = 4;
  g.strokeStyle = C.bg;
  g.stroke();
  g.fillStyle = C.fg;
  g.fill();
}
