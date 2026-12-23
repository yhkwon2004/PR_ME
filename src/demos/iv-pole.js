// 스마트 링거폴대: 무게 → 칼만 필터 → 기준 유속 자가측정 → 3단계 상태 → 4×4 패턴 → 경량 CNN.
// public/code/iot-iv-pole/iv_anomaly.py를 그대로 옮긴 계산을 브라우저에서 돌린다. 신호 · 가중치는 그 코드가 만든 합성 값
// (scripts/demos/iv_pole.py → data/iv-pole.json)이고, 결과가 파이썬과 같은지는 scripts/demos/check.mjs가 확인한다.
import D from './data/iv-pole.json';
import { C, alpha, box, clamp, dot, line, plot, text } from './kit.js';

const Q = 1e-3;
const R = 1e-2;
const T = 60;
const TW = 10;
const VMIN = 0.01;
const VMAX = 0.5;
const TAU = 0.5;
const NAMES = ['정상', '급속', '폐색'];

export function kalman(z) {
  const w = [z[0]];
  let P = 1;
  for (let t = 1; t < z.length; t++) {
    P += Q;
    const K = P / (P + R);
    w.push(w[t - 1] + K * (z[t] - w[t - 1]));
    P *= 1 - K;
  }
  return w;
}
export function calibrate(w) {
  const tries = [];
  for (let t0 = TW; t0 + T < w.length; t0 += T) {
    const v = (w[t0] - w[t0 + T]) / T;
    const ok = VMIN <= v && v <= VMAX;
    tries.push([t0, v, ok]);
    if (ok) return { v, ready: t0 + T, tries };
  }
  return { v: null, ready: null, tries };
}
export const encode = (w, vn) => w.map((x, t) => (t ? ((r) => (r < -TAU ? -1 : r > TAU ? 1 : 0))((w[t - 1] - x - vn) / vn) : 0));

export function cnn(S) {
  const { Kc, bc, W1, b1, W2, b2 } = D.params;
  const at = (i, j) => (i < 0 || j < 0 || i > 3 || j > 3 ? 0 : S[i * 4 + j]);
  const A = [];
  for (let i = 0; i < 4; i++)
    for (let j = 0; j < 4; j++) {
      const row = new Array(8).fill(0).map((_, c) => {
        let h = bc[c];
        for (let a = 0; a < 3; a++) for (let b = 0; b < 3; b++) h += at(i + a - 1, j + b - 1) * Kc[(a * 3 + b) * 8 + c];
        return Math.max(0, h);
      });
      A.push(row);
    }
  const f = [];
  for (let I = 0; I < 2; I++)
    for (let J = 0; J < 2; J++)
      for (let c = 0; c < 8; c++) f.push(Math.max(A[I * 8 + J * 2][c], A[I * 8 + J * 2 + 1][c], A[I * 8 + 4 + J * 2][c], A[I * 8 + 4 + J * 2 + 1][c]));
  const h = b1.map((b, k) => Math.max(0, f.reduce((s, x, i) => s + x * W1[i * 16 + k], b)));
  const z = b2.map((b, k) => h.reduce((s, x, i) => s + x * W2[i * 3 + k], b));
  const m = Math.max(...z);
  const e = z.map((x) => Math.exp(x - m));
  const s = e.reduce((a, x) => a + x, 0);
  return e.map((x) => x / s);
}

export function run() {
  const w = kalman(D.z);
  const cal = calibrate(w);
  const s = encode(w, cal.v);
  const probs = w.map((_, t) => (t >= cal.ready + 16 ? cnn(s.slice(t - 15, t + 1)) : null));
  return { w, cal, s, probs };
}

const EVENTS = [
  [0, 15, '손이 닿음', C.mute],
  [150, 158, '흔들림', C.violet],
  [190, 215, '급속', C.red],
  [240, 270, '폐색', C.orange],
];
const COL = { '-1': C.orange, 0: C.off, 1: C.red };
const CLS = [C.green, C.red, C.orange];

export default {
  ratio: 2.6,
  ratioSm: 0.72,
  seconds: 26,
  still: 0.775,
  create() {
    const { w, cal, s, probs } = run();
    const N = w.length;
    const ratio = w.map((x, t) => (t ? (w[t - 1] - x) / cal.v : 1));
    const at = (p) => Math.min(N - 1, Math.floor(p * N));
    return {
      draw(g, { w: W, h: H, sm, p }) {
        const n = at(p);
        const size = sm ? 11 : 12;
        const pl = sm ? 34 : 44;
        const cw = sm ? W - pl - 10 : W * 0.63 - pl;
        // 1) 무게: 원 신호(점)와 칼만 필터(선)
        const h1 = sm ? H * 0.2 : H * 0.3;
        const A = plot(g, { x: pl, y: 34, w: cw, h: h1, x0: 0, x1: N, y0: 468, y1: 504, yt: [470, 485, 500], title: '무게 g · 점은 로드셀, 선은 칼만 필터', size });
        // 2) 유속 배율과 허용 범위
        const y2 = 34 + h1 + (sm ? 42 : 48);
        const h2 = sm ? H * 0.2 : H * 0.3;
        const B = plot(g, { x: pl, y: y2, w: cw, h: h2, x0: 0, x1: N, y0: -1, y1: 4, yt: [[0, '0'], [1, '1'], [3, '3']], title: '유속 ÷ 기준 유속 · 띠는 정상 범위(±50 %)', size });
        // 자가측정 창
        cal.tries.forEach(([t0, v, ok], k) => {
          if (n < t0) return;
          const e = Math.min(n, t0 + T);
          box(g, A.X(t0), 34, A.X(e) - A.X(t0), h1, { r: 3, fill: alpha(ok ? C.green : C.red, 0.1) });
          if (n >= t0 + T) text(g, ok ? (sm ? '채택' : `${k + 1}차 채택 ${v.toFixed(3)} g/s`) : sm ? '기각' : `${k + 1}차 기각 ${v.toFixed(3)} g/s`, A.X(t0 + T / 2), 34 + h1 - 11, { size, color: ok ? C.green : C.red, weight: 600, align: 'center', halo: 3 });
          else text(g, '기준 유속 재는 중', A.X(t0) + 4, 34 + h1 - 11, { size, color: C.fg2, halo: 3 });
        });
        g.save();
        g.beginPath();
        g.rect(pl, 30, cw + 2, h1 + 6);
        g.clip();
        g.fillStyle = alpha(C.fg2, 0.55);
        for (let t = 0; t <= n; t++) g.fillRect(A.X(t) - 1, A.Y(D.z[t]) - 1, 2, 2);
        line(g, w.slice(0, n + 1).map((v, t) => [A.X(t), A.Y(v)]), { color: C.blue, lw: 2 });
        g.restore();
        if (n < 40) text(g, '+40 g 손이 닿음 ↑', A.X(sm ? 4 : 2), 44, { size, color: C.mute, halo: 3 });
        // 유속: 감시를 시작한 뒤부터
        if (n >= cal.ready) {
          box(g, B.X(cal.ready), B.Y(1.5), B.X(N) - B.X(cal.ready), B.Y(0.5) - B.Y(1.5), { r: 2, fill: alpha(C.green, 0.12) });
          line(g, ratio.slice(cal.ready, n + 1).map((v, i) => [B.X(cal.ready + i), B.Y(clamp(v, -1, 4))]), { color: C.blue, lw: 2 });
        } else text(g, '기준 유속이 정해지면 감시를 시작합니다', B.X(N / 2), y2 + h2 / 2, { size, color: C.mute, align: 'center' });
        EVENTS.slice(1).forEach(([a, , name, col]) => {
          if (n >= a) {
            line(g, [[B.X(a), y2], [B.X(a), y2 + h2]], { color: alpha(col, 0.8), lw: 1, dash: [3, 3] });
            text(g, name, B.X(a) + 4, y2 + 7, { size, color: col, weight: 600, halo: 3 });
          }
        });
        // 3) 상태 띠: 느림 · 정상 · 빠름
        const y3 = y2 + h2 + (sm ? 12 : 16);
        const sh = sm ? 10 : 14;
        for (let t = cal.ready; t <= n; t++) {
          g.fillStyle = COL[s[t]];
          g.fillRect(B.X(t), y3, cw / N + 0.4, sh);
        }
        text(g, '상태', pl - 7, y3 + sh / 2, { size, color: C.mute, align: 'right' });
        for (const t of [0, 90, 180, 270]) text(g, `${t}${t === 270 ? ' s' : ''}`, B.X(t), y3 + sh + size, { size, color: C.mute, align: t === 270 ? 'right' : 'center' });
        dot(g, B.X(n), y3 + sh / 2, 3.5, C.fg);
        // 4) 최근 16칸 → 4×4
        const gx = sm ? 14 : W * 0.69;
        const gy = sm ? y3 + sh + 58 : 40;
        const cell = sm ? Math.min((H - gy - 14) / 4, (W * 0.44) / 4) : Math.min(H * 0.118, 50);
        text(g, '최근 16초를 4×4로', gx, gy - 14, { size: size + 1, color: C.fg, weight: 600 });
        const live = n >= cal.ready + 16;
        if (live) {
          box(g, B.X(n - 15) - 1, y3 - 3, B.X(n + 1) - B.X(n - 15) + 2, sh + 6, { r: 3, stroke: C.fg, lw: 1.5 });
        }
        for (let k = 0; k < 16; k++) {
          const v = live ? s[n - 15 + k] : null;
          const x = gx + (k % 4) * cell;
          const y = gy + Math.floor(k / 4) * cell;
          box(g, x + 1.5, y + 1.5, cell - 3, cell - 3, { r: 4, fill: v == null ? C.panel : COL[v], stroke: v == null ? C.line : null });
          if (v != null) text(g, v < 0 ? '−1' : v > 0 ? '+1' : '0', x + cell / 2, y + cell / 2 + 0.5, { size: sm ? 11 : 13, color: v ? '#1a1206' : C.mute, weight: 700, align: 'center', mono: true });
        }
        // 5) CNN 판정
        const bx = sm ? gx + cell * 4 + 22 : gx;
        const by = sm ? gy : gy + cell * 4 + 40;
        const bw = sm ? W - bx - 12 : W - gx - 18;
        text(g, sm ? 'CNN 판정' : '경량 CNN 판정(파라미터 659개)', bx, by - 14, { size: size + 1, color: C.fg, weight: 600 });
        const pr = probs[n];
        const top = pr ? pr.indexOf(Math.max(...pr)) : -1;
        const rh = sm ? (cell * 4) / 3 : Math.min(38, (H - by - 6) / 3);
        NAMES.forEach((nm, k) => {
          const y = by + rh * k + rh / 2;
          const v = pr ? pr[k] : 0;
          const lx = sm ? 0 : 38;
          text(g, nm, bx, sm ? y - 8 : y, { size: size + 1, color: k === top ? CLS[k] : C.mute, weight: k === top ? 700 : 500 });
          const ty = sm ? y + 5 : y - 5;
          box(g, bx + lx, ty, bw - lx - 44, 10, { r: 5, fill: C.panel });
          if (v > 0.005) box(g, bx + lx, ty, Math.max(10, (bw - lx - 44) * v), 10, { r: 5, fill: k === top ? CLS[k] : C.off });
          text(g, pr ? `${Math.round(v * 100)}%` : '–', bx + bw, ty + 5, { size: size, color: k === top ? C.fg : C.mute, align: 'right', mono: true });
        });
      },
      read(p) {
        const n = at(p);
        const pr = probs[n];
        const k = pr ? pr.indexOf(Math.max(...pr)) : -1;
        const alarms = n >= cal.ready + 16 ? s.slice(n - 15, n + 1).filter(Boolean).length : 0;
        return [
          ['시각', `${n}초`],
          ['기준 유속', n >= cal.ready ? `${cal.v.toFixed(3)} g/s` : '재는 중'],
          ['16칸 중 벗어난 칸', n >= cal.ready + 16 ? `${alarms}칸` : '–'],
          ['판정', k < 0 ? '–' : NAMES[k]],
        ];
      },
    };
  },
};
