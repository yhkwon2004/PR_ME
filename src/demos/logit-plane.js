// Fact Maze 판정 단계: 9개 점수 × 가중치를 차례로 더하고 bias를 더한 logit → 시그모이드 → 경계 두 개로 3단계 판정.
// public/code/ai-detector/logit_detector.py의 logit() · sigmoid() · band_index()를 그대로 옮긴 계산이다. 점수 · 가중치 · bias는
// 그 코드의 합성 예시 값(scripts/demos/logit_plane.py → data/logit-plane.json)이고, 결과가 파이썬과 같은지는 check.mjs가 확인한다.
import D from './data/logit-plane.json';
import { C, alpha, arrow, box, dot, lerp, line, plot, step, text, widthOf } from './kit.js';

export const sigmoid = (z) => {
  const e = Math.exp(-Math.abs(z)); // |z|가 커도 넘치지 않는 꼴
  return z >= 0 ? 1 / (1 + e) : e / (1 + e);
};
export function decide(x, w = D.w, b = D.b, [t1, t2] = D.theta) {
  if (x.length !== 9 || !x.every((v) => v >= 0 && v <= 1)) throw new Error('특성 점수는 [0, 1] 값 9개');
  const parts = x.map((v, i) => w[i] * v);
  const sums = parts.reduce((a, v) => [...a, a.at(-1) + v], [0]);
  const z = sums.at(-1) + b;
  const p = sigmoid(z);
  const k = (p > t1 ? 1 : 0) + (p >= t2 ? 1 : 0); // 넘은 경계 수
  return { parts, sums, z, p, k, band: D.bands[k] };
}

const GROUP = [[0, 3, '그라디언트'], [3, 4, '재압축 오차'], [4, 5, '고주파 에너지'], [5, 6, '센서 노이즈'], [6, 8, '생성 모델 흔적'], [8, 9, '메타데이터']];
const HUE = [C.green, C.orange, C.red];
const ADD = [0.07, 0.45];
const BIAS = [0.48, 0.58];
const SIG = [0.62, 0.74];
const CUT = [0.77, 0.87];
const CAP = [
  [0, '9개 점수는 모두 0과 1 사이입니다', '점수 읽기'],
  [ADD[0] - 0.01, '점수마다 가중치를 곱해 차례로 더합니다', '가중치 곱해 더하기'],
  [0.465, 'bias까지 더한 값이 logit입니다', 'bias 더하기'],
  [0.605, '시그모이드가 logit을 확률로 바꿉니다', '확률로 바꾸기'],
  [CUT[0] - 0.01, '확률을 경계 35%, 65%와 견줍니다', '경계와 견주기'],
];
const WHY = ['35% 이하이므로 LIKELY_REAL입니다', '두 경계 사이이므로 UNCERTAIN입니다', '65% 이상이므로 LIKELY_AI입니다'];
const END = 0.89;
const sgn = (v, n = 2) => `${v < 0 ? '−' : ''}${Math.abs(v).toFixed(n)}`;
const pct = (p) => `${(p * 100).toFixed(1)}%`;
const FULL = 1040; // 데스크톱 배치에 드는 가장 좁은 폭 — 더 좁은 태블릿에서는 통째로 줄인다
const PHONE = 358; // 휴대폰 배치의 폭 — 더 넓으면 통째로 키운다

export default {
  ratio: 2.12,
  ratioSm: 0.68,
  seconds: 23,
  still: 1,
  choices: [{ key: 'x', label: '점수', options: [['demo', '합성 예시'], ['half', '모두 0.5']] }],
  create({ x: pick = 'demo' } = {}) {
    const x = D.x[pick];
    const R = decide(x);
    const stageOf = (p) => (p >= END ? 5 : CAP.reduce((k, [a], i) => (p >= a ? i : k), 0));
    const dt = (ADD[1] - ADD[0]) / 9;
    const grown = (p, i) => step(p, ADD[0] + dt * i, ADD[0] + dt * (i + 0.75));
    const total = (p) => R.parts.reduce((s, v, i) => s + v * grown(p, i), 0);
    const curve = Array.from({ length: 101 }, (_, i) => -5 + i / 10).map((z) => [z, sigmoid(z)]);
    return {
      draw(g, { w, h, sm, p }) {
        const zoom = sm ? Math.max(1, w / PHONE) : Math.min(1, w / FULL);
        const [W, H] = [w / zoom, h / zoom];
        g.scale(zoom, zoom);
        const st = stageOf(p);
        const fs = sm ? 11 : 12;
        const sx = sm ? 12 : 20;
        const col = HUE[R.k];
        dot(g, sx + 10, 26, 10, st === 5 ? col : C.blue);
        text(g, String(st + 1), sx + 10, 26.5, { size: 12, color: '#08111c', weight: 700, align: 'center' });
        text(g, st === 5 ? WHY[R.k] : CAP[st][1], sx + 28, 26.5, { size: sm ? 14 : 17, color: C.fg, weight: 700 });

        const px = sm ? 134 : 330;
        const pw = W - px - (sm ? 14 : 24);
        const top = sm ? 50 : 56;
        const rh = sm ? 20 : 20.5;
        const X = (z) => px + ((z + 5) / 10) * pw;
        const bot = top + rh * 10;
        const sy = bot + (sm ? 42 : 46);
        const sh = H - sy - (sm ? 26 : 28);

        // 1) 차례로 쌓이는 막대: 0에서 시작해 점수만큼 오른쪽으로, bias만큼 왼쪽으로
        for (let z = -4; z <= 4; z += 2) line(g, [[X(z), top], [X(z), bot]], { color: z ? C.grid : C.line, lw: 1 });
        if (!sm)
          GROUP.forEach(([a, b, name]) => {
            text(g, name, sx, top + (rh * (a + b)) / 2 + 0.5, { size: 12, color: C.mute });
            line(g, [[sx + 92, top + rh * a + 4], [sx + 92, top + rh * b - 4]], { color: C.off, lw: 2 });
          });
        D.features.forEach((name, i) => {
          const y = top + rh * (i + 0.5);
          const u = grown(p, i);
          const now = st === 1 && p >= ADD[0] + dt * i && p < ADD[0] + dt * (i + 1);
          text(g, name, sm ? sx : sx + 104, y + 0.5, { size: fs, color: now ? C.fg : C.fg2, weight: now ? 700 : 500, mono: true });
          const x0 = X(R.sums[i]);
          if (sm) text(g, `${x[i].toFixed(2)}×${D.w[i]}`, (u > 0 ? x0 : X(0)) - 6, y + 0.5, { size: 11, color: now ? C.fg : C.fg2, align: 'right', mono: true, weight: now ? 700 : 500, halo: 4 });
          else text(g, `${x[i].toFixed(2)} × ${D.w[i]}`, px - 14, y + 0.5, { size: 12, color: now ? C.fg : C.fg2, align: 'right', mono: true, weight: now ? 700 : 500 });
          if (u > 0) {
            box(g, x0, y - rh * 0.32, Math.max(1.5, X(R.sums[i] + R.parts[i] * u) - x0), rh * 0.64, { r: 2, fill: now ? C.blue : alpha(C.blue, 0.62) });
            if (u >= 1) line(g, [[X(R.sums[i + 1]), y + rh * 0.32], [X(R.sums[i + 1]), y + rh * 0.68]], { color: alpha(C.fg2, 0.6), lw: 1 });
          }
        });
        const yb = top + rh * 9.5;
        text(g, sm ? 'bias' : 'bias b', sm ? sx : sx + 104, yb + 0.5, { size: fs, color: st === 2 ? C.fg : C.fg2, weight: st === 2 ? 700 : 500, mono: true });
        text(g, sgn(D.b), sm ? px - 12 : px - 14, yb + 0.5, { size: fs, color: st === 2 ? C.fg : C.fg2, weight: st === 2 ? 700 : 500, align: 'right', mono: true });
        const ub = step(p, ...BIAS);
        const s9 = R.sums[9];
        if (ub > 0) {
          const xe = X(s9 + D.b * ub);
          box(g, xe, yb - rh * 0.32, Math.max(1.5, X(s9) - xe), rh * 0.64, { r: 2, fill: C.violet });
        }
        // 지금까지 더한 값
        const run = total(p) + D.b * ub;
        if (!sm) {
          const cx = X(-4.75);
          text(g, ub >= 1 ? 'logit z' : '지금까지 더한 값', cx, top + 22, { size: 13, color: C.mute, weight: 600 });
          text(g, sgn(run), cx, top + 50, { size: 30, color: ub >= 1 ? C.fg : C.blue, weight: 700, mono: true });
          if (ub >= 1) text(g, `= ${s9.toFixed(2)} − ${Math.abs(D.b).toFixed(2)}`, cx, top + 78, { size: 13, color: C.fg2, mono: true });
        }

        // 2) 시그모이드: 가로축은 위 막대와 같은 logit
        const P = plot(g, { x: px, y: sy, w: pw, h: sh, x0: -5, x1: 5, y0: 0, y1: 1, xt: [[-4, '−4'], [-2, '−2'], [0, '0'], [2, '2'], [4, '4']], size: fs });
        const edge = [0, ...D.theta, 1];
        const uc = step(p, ...CUT);
        const done = st === 5;
        D.bands.forEach((name, k) => {
          const y1 = P.Y(edge[k + 1]);
          const h = P.Y(edge[k]) - y1;
          const me = done && k === R.k;
          const lw = px - sx - (sm ? 42 : 56);
          box(g, sx, y1 + 2, lw, h - 4, { r: 6, fill: alpha(HUE[k], me ? 0.24 : 0.07), stroke: alpha(HUE[k], me ? 1 : 0.35), lw: me ? 2 : 1 });
          text(g, name, sx + (sm ? 6 : 12), y1 + h / 2 - (sm ? 7 : 8), { size: sm ? 11 : 14, color: done && !me ? C.mute : HUE[k], weight: 700 });
          text(g, `${Math.round(edge[k] * 100)}–${Math.round(edge[k + 1] * 100)}%`, sx + (sm ? 6 : 12), y1 + h / 2 + (sm ? 8 : 11), { size: fs, color: C.mute });
          if (me) box(g, px, y1, pw, h, { r: 0, fill: alpha(HUE[k], 0.08) });
        });
        D.theta.forEach((t) => {
          const y = P.Y(t);
          line(g, [[px, y], [px + pw, y]], { color: alpha(C.orange, st === 4 ? 0.95 : 0.45), lw: 1.2, dash: [5, 4] });
          text(g, `${Math.round(t * 100)}%`, px - 6, y + 0.5, { size: fs, color: C.fg2, align: 'right' });
        });
        text(g, '0%', px - 6, P.Y(0) - 3, { size: fs, color: C.mute, align: 'right' });
        text(g, '100%', px - 6, P.Y(1) + 3, { size: fs, color: C.mute, align: 'right' });
        D.theta.forEach((t, k) => (!sm || k) && text(g, sm ? '예시 값' : k ? '경계 65% (예시 값)' : '경계 35%', px + (sm ? 4 : 8), P.Y(t) - 9, { size: fs, color: C.orange, halo: 3 }));
        line(g, curve.map(([z, v]) => [P.X(z), P.Y(v)]), { color: alpha(C.fg2, st >= 3 ? 0.95 : 0.4), lw: 2 });
        text(g, sm ? 'P(AI) = σ(z)' : 'P(AI) = σ(z), 위 막대와 같은 가로축', px, sy - 12, { size: sm ? 12 : 13, color: C.fg, weight: 600 });
        text(g, 'logit z', px + pw, sy - 12, { size: fs, color: C.mute, align: 'right' });

        // 3) logit에서 곡선으로 내려가고, 곡선에서 확률 축으로
        if (ub >= 1) {
          const zx = X(R.z);
          const us = step(p, ...SIG);
          const y0 = yb + rh * 0.32;
          const y1 = P.Y(R.p);
          if (us > 0) line(g, [[zx, y0], [zx, lerp(y0, y1, us)]], { color: C.fg, lw: 1.8, dash: [2, 4] });
          const zt = `z = ${sgn(R.z)}`;
          const left = X(R.z) - widthOf(g, zt, { size: sm ? 12 : 14, weight: 700, mono: true }) - 10;
          text(g, zt, Math.max(px, left), yb + 0.5, { size: sm ? 12 : 14, color: C.fg, weight: 700, mono: true, halo: 3 });
          if (us >= 1) {
            const pcx = P.X(sm ? (R.k ? 0.95 : 0.6) : 2.2);
            const big = P.Y((edge[R.k] + edge[R.k + 1]) / 2); // 판정된 구간 안에 적는다
            if (uc > 0) arrow(g, zx, y1, lerp(zx, px + 3, uc), y1, { color: col, lw: 2, head: 8 });
            dot(g, zx, y1, sm ? 5 : 6.5, done || uc > 0 ? col : C.fg, C.bg);
            text(g, pct(R.p), pcx, big - (done ? (sm ? 9 : 11) : 0), { size: sm ? 21 : 26, color: C.fg, weight: 700, mono: true, halo: 4 });
            if (done) text(g, R.band, pcx, big + (sm ? 13 : 16), { size: sm ? 13 : 17, color: col, weight: 700, halo: 3 });
          }
        }
      },
      read(p) {
        const st = stageOf(p);
        const n = R.parts.filter((_, i) => grown(p, i) >= 1).length;
        return [
          ['지금 단계', `${st + 1}. ${st === 5 ? '판정' : CAP[st][2]}`],
          ['더한 점수', `${n} / 9개`],
          [p >= BIAS[1] ? 'logit z' : '지금까지 합', sgn(total(p) + D.b * step(p, ...BIAS))],
          ['P(AI)', p < SIG[1] ? '–' : pct(R.p)],
        ];
      },
    };
  },
};
