// 압력센서 측정 클리커: 4채널 정규화 · 평균 → DFT 피크 주파수 → 반응 지연(첫 임계값 교차).
// public/code/pressure-clicker/behavior_score.py를 그대로 옮긴 계산을 브라우저에서 돌린다. 압력 신호는 그 코드가 만든
// 합성 세션(scripts/demos/clicker_dft.py → data/clicker-dft.json)이고, 결과가 파이썬과 같은지는 scripts/demos/check.mjs가 확인한다.
import D from './data/clicker-dft.json';
import { C, alpha, arrow, box, clamp, dot, lerp, line, plot, span, step, text } from './kit.js';

// 식 (1): 최소 · 최대 정규화
export const normalize = (P) => P.map((ch) => ch.map((v) => (v / 100 - D.pMin) / (D.pMax - D.pMin)));
// 식 (4): 직접 합 — f = 0 … ⌊T/2⌋
export function dft(x) {
  const T = x.length;
  return Array.from({ length: Math.floor(T / 2) + 1 }, (_, f) => {
    let re = 0;
    let im = 0;
    for (let t = 0; t < T; t++) {
      const a = (-2 * Math.PI * ((f * t) % T)) / T;
      re += x[t] * Math.cos(a);
      im += x[t] * Math.sin(a);
    }
    return { mag: Math.hypot(re, im), ph: Math.atan2(im, re) };
  });
}
// 식 (5): DC를 뺀 최대 칸(동률이면 작은 f)
export function peakBin(x, X) {
  if (x.every((v) => v === x[0])) return 0;
  let k = 1;
  for (let f = 2; f < X.length; f++) if (X[f].mag > X[k].mag) k = f;
  return k;
}
// 식 (6) · (7): 자극 뒤 처음 x(t) > τ
export function latency(x, tStim = D.tStim, tau = D.tau, fs = D.fs) {
  for (let t = tStim; t < x.length; t++) if (x[t] > tau) return (t - tStim) / fs;
  return null;
}
export function run(id) {
  const s = D.sessions.find((q) => q.id === id);
  const x = normalize(s.P);
  const T = x[0].length;
  const xbar = x[0].map((_, t) => (x[0][t] + x[1][t] + x[2][t] + x[3][t]) / 4);
  const X = dft(xbar);
  const k = peakBin(xbar, X);
  return { ...s, T, x, xbar, X, k, fPeak: (k * D.fs) / T, lat: latency(xbar), none: latency(xbar, D.tStim, D.tauHigh) === null };
}

const FMAX = 40; // 그리는 칸 수(8 Hz) — 계산은 25 Hz까지 모두 한다
const KMAX = 27;
const T1 = 0.3; // 신호가 흐르는 구간
const T2 = 0.6; // 주파수 칸을 훑는 구간
const T3 = 0.7; // 피크를 보여 주는 구간
const T4 = 0.76; // 자극 앞뒤로 확대
const T5 = 0.9; // 첫 교차까지 훑는 구간

export default {
  ratio: 2.24,
  ratioSm: 0.62,
  seconds: 24,
  still: 1,
  choices: [{ key: 's', label: '합성 세션', options: D.sessions.map((s) => [s.id, `${s.id} · ${s.rate.toFixed(1)} Hz`]) }],
  create({ s = 'A' } = {}) {
    const R = run(s);
    const { T, xbar, X, k: kp } = R;
    const sec = T / D.fs;
    const hz = (k) => (k * D.fs) / T;
    const res = hz(1);
    const stim = D.tStim / D.fs;
    const ystep = X[kp].mag > 12 ? 10 : 2;
    const yt = [0, 1, 2, 3].map((v) => v * ystep).filter((v) => v <= X[kp].mag * 1.1);
    const wave = (k) => xbar.map((_, t) => X[0].mag / T + ((2 * X[k].mag) / T) * Math.cos((2 * Math.PI * k * t) / T + X[k].ph));
    const waves = Array.from({ length: FMAX + 1 }, (_, k) => wave(k));
    const cross = D.tStim + Math.round(R.lat * D.fs);
    const end = stim + R.lat + 0.4; // 확대 구간의 끝 — 지연이 짧은 세션에서도 화살표 글이 들어가게
    const between = Math.abs(R.rate / res - Math.round(R.rate / res)) > 1e-9;
    const lo = Math.floor(R.rate / res) * res;
    const bin = (p) => (p < T1 ? 0 : p < T2 ? clamp(Math.floor(span(p, T1, T2) * FMAX) + 1, 1, FMAX) : kp);
    const scan = (p) => (p < T4 ? D.tStim : clamp(D.tStim + Math.floor(span(p, T4, T5 - 0.02) * (cross - D.tStim + 1)), D.tStim, cross));
    const phrase = (p) =>
      p < T1 ? '4채널 누름 신호를 정규화해 하나로 평균합니다'
      : p < T2 ? '주파수 칸마다 같은 물결이 얼마나 들었는지 잽니다'
      : p < T3 ? `진폭이 가장 큰 ${R.fPeak.toFixed(1)} Hz가 피크 주파수입니다`
      : p < T5 ? '자극 뒤 처음 임계값 τ를 넘는 순간을 찾습니다'
      : '신호에 넣은 값과 계산한 값을 나란히 봅니다';

    // z: 칸 자리 { pl(왼쪽 여백), cw, ly, lh(채널 한 줄), xy, xh, fx, fw, fy, fh, card:[x,y,w,h] }
    function scene(g, W, H, sm, p, z) {
      const size = sm ? 11 : 12;
      text(g, phrase(p), sm ? 12 : 18, sm ? 20 : 24, { size: sm ? 13 : 16, weight: 600, color: C.fg });
      const n = Math.floor(clamp(p / (T1 - 0.02)) * (T - 1));
      const zoom = step(p, T3, T4);
      const v0 = lerp(0, 0.35, zoom);
      const v1 = lerp(sec, end, zoom);
      const XA = (t) => z.pl + (t / sec) * z.cw;
      // 1) 압력 4채널
      text(g, `압력센서 4채널 · 구간 ${sec.toFixed(0)}초`, z.pl, z.ly - 11, { size: size + 1, weight: 600, color: C.fg });
      if (!sm) text(g, `세로 0–${KMAX} kPa`, z.pl + z.cw, z.ly - 11, { size, color: C.mute, align: 'right' });
      if (zoom > 0) box(g, XA(v0), z.ly - 2, XA(v1) - XA(v0), z.lh * 4 + 4, { r: 4, fill: alpha(C.fg2, 0.08), stroke: alpha(C.fg2, 0.35 * zoom) });
      R.P.forEach((ch, i) => {
        const base = z.ly + z.lh * (i + 1) - 2;
        line(g, [[z.pl, base], [z.pl + z.cw, base]], { color: C.grid, lw: 1 });
        text(g, sm ? `${i + 1}` : `센서 ${i + 1}`, z.pl - 8, base - z.lh * 0.36, { size, color: C.mute, align: 'right' });
        const pts = [];
        for (let t = 0; t <= n; t++) pts.push([XA(t / D.fs), base - (ch[t] / 100 / KMAX) * (z.lh - 4)]);
        line(g, pts, { color: alpha(C.blue, 0.75), lw: 1.4 });
        if (p < T1) dot(g, ...pts[pts.length - 1], 2.5, C.blue);
      });
      // 2) 채널 평균
      const kk = bin(p);
      const lit = p >= T1 && p < T3;
      const B = plot(g, { x: z.pl, y: z.xy, w: z.cw, h: z.xh, x0: v0, x1: v1, y0: 0, y1: 0.55, yt: [0, [D.tau, `τ ${D.tau.toFixed(2)}`], 0.4], xt: (zoom > 0.5 ? [0.5, 1, 1.5] : [0, 1, 2, 3, 4, 5]).filter((v) => v >= v0 - 1e-9 && v <= v1 - (zoom > 0.5 ? 0.05 : -1e-9)).map((v, i, a) => [v, `${zoom > 0.5 ? v.toFixed(1) : v}${i === a.length - 1 ? ' s' : ''}`]), size });
      const head = lit ? `평균 x̄(t)와 ${hz(kk).toFixed(1)} Hz 물결` : zoom > 0.5 ? '평균 x̄(t) · 자극 앞뒤 확대' : sm ? '정규화한 4채널 평균 x̄(t)' : '정규화한 4채널 평균 x̄(t) · 0–40 kPa를 0–1로';
      text(g, head, z.pl, z.xy - 11, { size: size + 1, weight: 600, color: C.fg });
      line(g, [[z.pl, B.Y(D.tau)], [z.pl + z.cw, B.Y(D.tau)]], { color: alpha(C.fg2, 0.35 + 0.4 * zoom), lw: 1.2, dash: [5, 4] });
      if (n >= D.tStim) {
        line(g, [[B.X(stim), z.xy], [B.X(stim), z.xy + z.xh]], { color: C.fg2, lw: 1.5 });
        text(g, '자극', B.X(stim) - 5, z.xy + 8, { size, weight: 600, color: C.fg2, align: 'right', halo: 3 });
      }
      g.save();
      g.beginPath();
      g.rect(z.pl - 1, z.xy - 4, z.cw + 2, z.xh + 5);
      g.clip();
      const P = [];
      for (let t = 0; t <= n; t++) P.push([B.X(t / D.fs), B.Y(xbar[t])]);
      line(g, P, { color: lit ? alpha(C.blue, 0.7) : C.blue, lw: 2 });
      if (lit) line(g, waves[kk].map((v, t) => [B.X(t / D.fs), B.Y(v)]), { color: p < T2 ? C.violet : C.green, lw: 2.4 });
      if (zoom > 0.5) for (let t = 0; t < T; t++) if (t / D.fs >= v0 && t / D.fs <= v1) dot(g, P[t][0], P[t][1], sm ? 1.6 : 2.4, C.blue);
      g.restore();
      if (p < T1) dot(g, ...P[P.length - 1], 3.5, C.blue);
      // 4) 반응 지연
      if (zoom > 0.9) {
        const c = scan(p);
        const done = c === cross && p >= T5 - 0.02;
        const xs = B.X(stim);
        const xo = B.X(stim + R.delay);
        const xc = B.X(c / D.fs);
        const y1 = B.Y(0.46);
        const y2 = B.Y(sm ? 0.325 : 0.34);
        line(g, [[xo, y1 - 5], [xo, B.Y(0)]], { color: alpha(C.orange, 0.8), lw: 1.3, dash: [4, 4] });
        arrow(g, xs, y1, xo, y1, { color: C.orange, lw: 1.8, head: 7 });
        text(g, `${sm ? '넣은' : '넣은 지연'} ${R.delay.toFixed(2)} s`, xs + 5, y1 - 10, { size: size + (sm ? 0 : 1), weight: 600, color: C.orange, halo: 4 });
        if (c > D.tStim) arrow(g, xs, y2, xc, y2, { color: C.green, lw: 1.8, head: 7 });
        if (done) line(g, [[xc, y2 - 5], [xc, B.Y(0)]], { color: alpha(C.green, 0.8), lw: 1.3, dash: [4, 4] });
        if (c > D.tStim) text(g, `${sm ? '계산' : '계산한 지연'} ${((c - D.tStim) / D.fs).toFixed(2)} s`, xs + 5, y2 - 10, { size: size + (sm ? 0 : 1), weight: 600, color: C.green, halo: 4 });
        dot(g, xc, B.Y(xbar[c]), done ? 5.5 : 4.5, done ? C.green : C.fg, done ? C.fg : null);
        if (done) text(g, '첫 교차', xo - 8, B.Y(0.13), { size, weight: 600, color: C.fg, align: 'right', halo: 4 });
      }
      // 3) DFT 막대
      const top = X[kp].mag * (sm ? 1.5 : 1.28); // 위쪽은 이름표 자리
      const F = plot(g, { x: z.fx, y: z.fy, w: z.fw, h: z.fh, x0: -0.12, x1: 8.12, y0: 0, y1: top, yt, xt: [0, 2, 4, 6, 8].map((v) => [v, v === 8 ? '8 Hz' : `${v}`]), size });
      text(g, '주파수별 진폭 |X(f)| · 8 Hz까지 표시', z.fx, z.fy - 11, { size: size + 1, weight: 600, color: C.fg });
      const bw = Math.max(3, ((res * z.fw) / 8.24) * 0.68);
      const found = p >= T2;
      if (p >= T1) {
        box(g, F.X(0) - bw / 2, z.fy, bw, z.fh, { r: 1, fill: C.off });
        text(g, 'DC 제외', F.X(0) + bw / 2 + 4, z.fy + 7, { size, color: C.mute, halo: 3 });
        const upto = p < T2 ? kk : FMAX;
        for (let f = 1; f <= upto; f++) {
          const y = F.Y(X[f].mag);
          const hot = found ? f === kp : f === kk;
          box(g, F.X(hz(f)) - bw / 2, y, bw, z.fy + z.fh - y, { r: 1, fill: hot ? (found ? C.green : C.violet) : alpha(C.blue, found ? 0.45 : 0.7) });
        }
        if (!found) text(g, `${hz(kk).toFixed(1)} Hz`, Math.min(F.X(hz(kk)) + bw / 2 + 4, z.fx + z.fw - 34), Math.min(F.Y(X[kk].mag), F.Y(top * 0.12)) - 10, { size, weight: 600, color: C.violet, halo: 3 });
      } else text(g, '구간이 다 차면 주파수를 찾습니다', z.fx + z.fw / 2, z.fy + z.fh / 2, { size, color: C.mute, align: 'center', halo: 6 });
      if (found) {
        const x = F.X(R.rate);
        line(g, [[x, z.fy + 16], [x, z.fy + z.fh]], { color: C.orange, lw: 1.5, dash: [4, 3] });
        const lx = F.X(Math.max(R.fPeak, R.rate)) + bw / 2 + 6;
        const ly = z.fy + (sm ? 8 : 14);
        text(g, `피크 ${R.fPeak.toFixed(1)} Hz`, lx, ly, { size: size + 1, weight: 700, color: C.green, halo: 4 });
        text(g, `넣은 반복 ${R.rate.toFixed(1)} Hz`, lx, ly + (sm ? 16 : 19), { size, weight: 600, color: C.orange, halo: 4 });
      }
      // 5) 넣은 값 · 계산한 값
      const [cx, cy, cw, ch] = z.card;
      const shut = step(p, T5, T5 + 0.03);
      box(g, cx, cy, cw, ch, { r: 8, fill: C.panel, stroke: shut ? alpha(C.fg2, 0.25 + 0.45 * shut) : C.line });
      const c1 = cx + cw * (sm ? 0.42 : 0.4);
      const c2 = cx + cw * (sm ? 0.74 : 0.73);
      const hy = cy + (sm ? 14 : 20);
      text(g, '신호에 넣은 값', c1, hy, { size, weight: 600, color: C.orange, align: 'center' });
      text(g, '계산한 값', c2, hy, { size, weight: 600, color: C.green, align: 'center' });
      const rh = (ch - (sm ? 22 : 32)) / 2;
      [
        ['반복', `${R.rate.toFixed(1)} Hz`, found ? `${R.fPeak.toFixed(1)} Hz` : '–', found && (between ? `칸 간격이 ${res.toFixed(1)} Hz라 ${lo.toFixed(1)}와 ${(lo + res).toFixed(1)} 중 큰 칸` : `칸 간격 ${res.toFixed(1)} Hz에 맞아 그대로 찾음`)],
        ['반응 지연', `${R.delay.toFixed(2)} s`, p >= T5 - 0.02 ? `${R.lat.toFixed(2)} s` : '–', p >= T5 - 0.02 && `누르기 시작해 τ를 넘기까지 ${(R.lat - R.delay).toFixed(2)} s 더`],
      ].forEach(([a, b, c, note], i) => {
        const y = cy + (sm ? 20 : 32) + rh * i;
        line(g, [[cx + 10, y], [cx + cw - 10, y]], { color: C.line, lw: 1 });
        const my = y + rh * (sm ? 0.34 : 0.36);
        text(g, a, cx + 12, my, { size: size + 1, weight: 600, color: C.fg });
        text(g, b, c1, my, { size: sm ? 16 : 20, weight: 700, color: C.fg2, align: 'center' });
        text(g, c, c2, my, { size: sm ? 16 : 20, weight: 700, color: c === '–' ? C.mute : C.fg, align: 'center' });
        if (note) text(g, note, cx + 12, y + rh * (sm ? 0.78 : 0.77), { size, color: C.mute });
      });
    }
    return {
      draw(g, { w, h, sm, p }) {
        if (sm) {
          const f = Math.max(1, w / 358); // 넓은 휴대폰에서는 통째로 키운다
          g.scale(f, f);
          w /= f;
          h /= f;
          const fy = h * 0.545;
          const cy = fy + h * 0.17 + 28;
          return scene(g, w, h, true, p, { pl: 48, cw: w - 68, ly: 54, lh: 20, xy: 162, xh: fy - 162 - 44, fx: 34, fw: w - 54, fy, fh: h * 0.17, card: [12, cy, w - 24, h - cy - 10] });
        }
        const k = Math.min(1, w / 980); // 좁은 태블릿에서는 통째로 줄인다
        const W = w / k;
        const H = h / k;
        const fx = W * 0.665;
        const cy = H * 0.63;
        g.save();
        g.scale(k, k);
        scene(g, W, H, false, p, { pl: 64, cw: W * 0.615 - 64, ly: 66, lh: 35, xy: 246, xh: H - 246 - 34, fx, fw: W - fx - 23, fy: 66, fh: H * 0.63 - 66 - 42, card: [fx - 26, cy, W - fx + 8, H - cy - 14] });
        g.restore();
      },
      read(p) {
        const i = [T1, T2, T3, T5].findIndex((x) => p < x);
        return [
          ['지금 단계', ['신호 받기', '주파수 훑기', '피크 찾기', '반응 지연 재기', '비교'][i < 0 ? 4 : i]],
          ['피크 주파수', p >= T2 ? `${R.fPeak.toFixed(1)} Hz` : p >= T1 ? `${hz(bin(p)).toFixed(1)} Hz 재는 중` : '–'],
          ['반응 지연', p >= T5 - 0.02 ? `${R.lat.toFixed(2)} s` : p >= T4 ? '재는 중' : '–'],
          ['신호에 넣은 값', `${R.rate.toFixed(1)} Hz · ${R.delay.toFixed(2)} s`],
        ];
      },
    };
  },
};
