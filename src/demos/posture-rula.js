// 작업자 자세감지(세잎): 키포인트 → 세 점 각 → 30프레임 평균 → 부위 구간 점수 → Table A · B · C → RULA 점수 · 등급.
// public/code/worker-posture-ios/posture_rula.py를 그대로 옮긴 계산을 브라우저에서 돌린다. 막대 인형 4자세 · 키포인트 잡음은
// 그 코드의 데모 값(scripts/demos/posture_rula.py → data/posture-rula.json)이고, 결과가 파이썬과 같은지는 scripts/demos/check.mjs가 확인한다.
import D from './data/posture-rula.json';
import { C, alpha, box, clamp, dot, ease, lerp, line, span, step, text, widthOf } from './kit.js';

const RAD = Math.PI / 180;
const KEYS = ['nose', 'left_eye', 'right_eye', 'left_ear', 'right_ear', 'left_shoulder', 'right_shoulder', 'left_elbow', 'right_elbow', 'left_wrist', 'right_wrist', 'left_hip', 'right_hip', 'left_knee', 'right_knee', 'left_ankle', 'right_ankle'];
const M = 30;
const UPPER = [30, 55, 90];
const NECK = [10, 20];
const TRUNK = [10, 20, 60];
const CAPTURE = 5;
const TA = [[1, 2, 2, 3], [2, 2, 3, 3], [3, 3, 3, 4], [3, 3, 4, 4], [4, 4, 4, 5], [4, 4, 5, 5], [3, 3, 4, 4], [4, 4, 4, 5], [4, 4, 5, 5], [4, 4, 4, 5], [4, 4, 5, 5], [4, 4, 5, 5], [4, 4, 5, 6], [5, 5, 6, 7], [6, 6, 7, 7], [7, 7, 8, 9], [8, 8, 9, 9], [9, 9, 9, 9]];
const TB = [[1, 3, 2, 3, 3, 4, 5, 5, 6, 6, 7, 7], [2, 3, 2, 3, 4, 5, 5, 5, 6, 7, 7, 7], [3, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 7], [5, 5, 5, 6, 6, 7, 7, 7, 7, 7, 8, 8], [7, 7, 7, 7, 7, 8, 8, 8, 8, 8, 8, 8], [8, 8, 8, 8, 8, 8, 8, 9, 9, 9, 9, 9]];
const TC = [[1, 2, 3, 3, 4, 5, 5], [2, 2, 3, 4, 4, 5, 5], [3, 3, 3, 4, 5, 5, 6], [3, 3, 4, 5, 5, 6, 6], [4, 4, 5, 5, 6, 6, 7], [4, 5, 5, 6, 6, 7, 7], [5, 5, 6, 6, 7, 7, 7], [5, 5, 6, 7, 7, 7, 7]];

const add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k];
const mid = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
// 식 (1): 꼭짓점 b에서 a, c가 이루는 각
export function angle3(a, b, c) {
  const u = [b[0] - a[0], b[1] - a[1]];
  const v = [b[0] - c[0], b[1] - c[1]];
  const nu = Math.hypot(...u);
  const nv = Math.hypot(...v);
  if (!nu || !nv) return 0;
  return Math.acos(clamp((u[0] * v[0] + u[1] * v[1]) / (nu * nv), -1, 1)) / RAD;
}
// 식 (2)–(4): [위팔, 아래팔, 목, 몸통, 왼무릎, 오른무릎, 왼골반, 오른골반]
export function measure(k) {
  const side = (s) => ['ear', 'shoulder', 'elbow', 'wrist', 'hip', 'knee', 'ankle'].map((p) => k[`${s}_${p}`]);
  const [fl, sl, el, wl, hl, kl, al] = side('left');
  const [fr, sr, er, wr, hr, kr, ar] = side('right');
  const s = mid(sl, sr);
  return [
    (angle3(hl, sl, el) + angle3(hr, sr, er)) / 2,
    180 - (angle3(sl, el, wl) + angle3(sr, er, wr)) / 2,
    180 - angle3([s[0], s[1] + 100], s, mid(fl, fr)),
    180 - (angle3(sl, hl, al) + angle3(sr, hr, ar)) / 2,
    180 - angle3(hl, kl, al),
    180 - angle3(hr, kr, ar),
    angle3(kl, hl, hr) - 90,
    angle3(kr, hr, hl) - 90,
  ];
}
const down = (d) => [Math.sin(d * RAD), Math.cos(d * RAD)];
const up = (d) => [Math.sin(d * RAD), -Math.cos(d * RAD)];
// 합성 막대 인형(원본 synth_keypoints)
export function synth([trunk, neck, shoulder, elbow, knee]) {
  const hip = [300, 420];
  const sho = add(hip, up(trunk), 220);
  const arm = shoulder - trunk;
  const elb = add(sho, down(arm), 130);
  const wri = add(elb, down(arm + elbow), 115);
  const kne = add(hip, down(knee), 200);
  const ank = add(kne, down(0), 190);
  const ear = add(sho, up(neck), 70);
  const fwd = [Math.cos(neck * RAD), Math.sin(neck * RAD)];
  const left = { ear, shoulder: sho, elbow: elb, wrist: wri, hip, knee: kne, ankle: ank, eye: add(add(ear, fwd, 20), up(neck), 8) };
  const k = { nose: add(add(ear, fwd, 30), [12, 0]) };
  Object.entries(left).forEach(([p, v]) => {
    k[`left_${p}`] = v;
    k[`right_${p}`] = add(v, [24, 0]);
  });
  return k;
}
const band = (x, edges) => 1 + edges.filter((e) => e <= x).length;
// 식 (6) · (7): 평균 각도 → [위팔, 아래팔, 목, 몸통, 다리]
export const partScores = (a) => [band(a[0], UPPER), a[1] >= 60 && a[1] <= 100 ? 1 : 2, band(a[2], NECK), band(a[3], TRUNK), (a[4] + a[5]) / 2 < 30 || (a[6] + a[7]) / 2 < 30 ? 1 : 2];
const weight = (w) => (w >= 0 && w <= 2 ? 0 : w >= 3 && w <= 10 ? 1 : 3);
// 식 (8) · (9): 손목 1 · 비틀림 1은 앱의 고정값
export function tables([ua, la, n, t, l], w = 0) {
  const A = TA[Math.min((ua - 1) * 3 + la - 1, 17)][0] + 1 + weight(w);
  const B = TB[clamp(n - 1, 0, 5)][clamp((t - 1) * 2 + l - 1, 0, 11)];
  return [A, B, TC[clamp(A - 1, 0, 7)][clamp(B - 1, 0, 6)] + weight(w)];
}
export const grade = (c) => (c === 1 || c === 2 ? '수용 가능한 작업' : c === 3 || c === 4 ? '추적 관찰 필요한 작업' : c === 5 || c === 6 ? '빠른 작업 개선' : '즉각 개선');

export function run(id) {
  const P = D.poses.find((x) => x.id === id);
  const clean = synth(P.pose);
  const whole = Object.fromEntries(KEYS.map((k) => [k, clean[k].map(Math.round)]));
  const frames = Array.from({ length: M }, (_, n) => Object.fromEntries(KEYS.map((k, j) => [k, clean[k].map((v, c) => v + P.noise[(n * 17 + j) * 2 + c] / 100)])));
  const samples = frames.map(measure);
  const means = samples.map((_, n) => samples[0].map((_, j) => samples.slice(0, n + 1).reduce((s, x) => s + x[j], 0) / (n + 1)));
  const avg = means[M - 1];
  const parts = partScores(avg);
  const [A, B, CC] = tables(parts);
  return { whole, one: measure(whole), frames, samples, means, avg, parts, A, B, C: CC, grade: grade(CC), KEYS };
}

// ── 그림 ──
const ext = (a, b, k) => [b[0] + (b[0] - a[0]) * k, b[1] + (b[1] - a[1]) * k]; // a → b를 k배 더 뻗은 점
const NAMES = ['위팔', '아래팔', '목', '몸통', '다리'];
const SAY = ['위팔: 엉덩이 · 어깨 · 팔꿈치가 이루는 각', '아래팔: 위팔의 연장에서 팔꿈치가 굽은 각', '목: 어깨 중앙의 수직선에서 귀 중앙까지의 각', '몸통: 발목과 엉덩이를 이은 선에서 어깨까지의 각', '다리: 허벅지의 연장에서 무릎이 굽은 각'];
const MAX = 130;
const BANDS = [
  [[0, 30, 1], [30, 55, 2], [55, 90, 3], [90, MAX, 4]],
  [[0, 60, 2], [60, 100, 1], [100, MAX, 2]],
  [[0, 10, 1], [10, 20, 2], [20, MAX, 3]],
  [[0, 10, 1], [10, 20, 2], [20, 60, 3], [60, MAX, 4]],
  [[0, 30, 1], [30, MAX, 2]],
];
const PC = [, C.green, C.orange, C.orange, C.red]; // 부위 점수 색(글자로도 적는다)
const GC = (c) => (c <= 2 ? C.green : c <= 4 ? C.orange : C.red);
const LIMBS = [['shoulder', 'elbow'], ['elbow', 'wrist'], ['shoulder', 'hip'], ['hip', 'knee'], ['knee', 'ankle']];
// 시각표
const T = { kp: 0.06, ang: 0.4, buf: 0.56, score: 0.69, A: 0.77, B: 0.85, C: 0.93 };
const val = (a, j) => (j === 4 ? (a[4] + a[5]) / 2 : a[j]);
const fmt = (v) => `${v.toFixed(1).replace('-', '−')}°`;
// 이름표가 팔다리와 겹치지 않게 자세마다 정한 세로 자리(px) [위팔, 아래팔]
const DY = { P1: [-6, 34], P2: [-14, 40], P3: [-4, 2], P4: [22, 4] };

export default {
  ratio: 2.12,
  ratioSm: 0.64,
  seconds: 24,
  still: 1,
  choices: [{ key: 'pose', label: '자세', options: ['P3', 'P1', 'P2', 'P4'].map((id) => [id, D.poses.find((x) => x.id === id).name]) }],
  create({ pose = 'P3' } = {}) {
    const R = run(pose);
    const ANG = T.ang - T.kp;
    const k0 = (j) => T.kp + (ANG * j) / 5; // j번째 부위를 재기 시작하는 시각
    const frameAt = (p) => clamp(Math.floor(span(p, T.ang, T.buf - 0.015) * M), 0, M - 1);
    const valueAt = (p, j) => (p < T.ang ? val(R.one, j) : val(R.means[frameAt(p)], j));
    const scored = (j, p) => p > T.buf + ((T.score - T.buf) * (j + 0.6)) / 5;
    const tint = (j, p) => (scored(j, p) ? PC[R.parts[j]] : C.blue);
    function phrase(p) {
      if (p < T.kp) return '키포인트 17개를 받습니다';
      if (p < T.ang) return SAY[Math.min(4, Math.floor(((p - T.kp) / ANG) * 5))];
      if (p < T.buf) return `30프레임을 모아 각도를 평균합니다 (${String(frameAt(p) + 1).padStart(2, '0')}/30)`;
      if (p < T.score) return '평균 각도가 들어간 구간이 부위 점수입니다';
      if (p < T.A) return '위팔 · 아래팔 점수로 Table A를 찾습니다';
      if (p < T.B) return '목 · 몸통 · 다리 점수로 Table B를 찾습니다';
      if (p < T.C) return 'A와 B가 만나는 Table C의 칸이 RULA 점수입니다';
      return R.C >= CAPTURE ? '5점 이상이라 화면을 캡처해 남깁니다' : '5점 미만이라 캡처하지 않습니다';
    }

    function figure(g, z, sm, p) {
      const k = p < T.ang ? R.whole : R.frames[frameAt(p)];
      const s = z.h / 806; // 인형이 차지하는 y 28 ~ 834 px
      const pt = ([x, y]) => [z.x + (x - 268) * s, z.y + (y - 28) * s];
      const S = Object.fromEntries(KEYS.map((n) => [n, pt(k[n])]));
      const sMid = mid(S.left_shoulder, S.right_shoulder);
      const eMid = mid(S.left_ear, S.right_ear);
      const size = sm ? 12 : 13;
      const now = p >= T.kp && p < T.ang ? Math.min(4, Math.floor(((p - T.kp) / ANG) * 5)) : -1;
      const born = step(p, 0.005, T.kp * 0.9);
      // 몸: 오른쪽(뒤) → 왼쪽(앞)
      g.save();
      g.globalAlpha = born;
      const w = sm ? 5 : 8;
      LIMBS.forEach(([a, b]) => line(g, [S[`right_${a}`], S[`right_${b}`]], { color: '#1f2a3a', lw: w }));
      line(g, [S.left_shoulder, S.right_shoulder], { color: '#2a374a', lw: w });
      line(g, [S.left_hip, S.right_hip], { color: '#2a374a', lw: w });
      LIMBS.forEach(([a, b]) => line(g, [S[`left_${a}`], S[`left_${b}`]], { color: '#46566e', lw: w }));
      line(g, [sMid, eMid], { color: '#46566e', lw: w });
      dot(g, ...eMid, 27 * s, '#141d2b', '#46566e');
      g.restore();
      KEYS.forEach((n, i) => {
        const a = clamp(span(p, 0, T.kp * 0.8) * 17 - i);
        if (a > 0) dot(g, ...S[n], (sm ? 1.8 : 2.6) * a, /right|eye/.test(n) ? C.mute : C.fg);
      });
      // 원호: 기준 방향 → 잰 방향
      const J = [
        { at: S.left_shoulder, from: S.left_hip, to: S.left_elbow, pts: ['left_hip', 'left_shoulder', 'left_elbow'], r: 46 },
        { at: S.left_elbow, from: ext(S.left_shoulder, S.left_elbow, 0.55), to: S.left_wrist, ref: true, pts: ['left_shoulder', 'left_elbow', 'left_wrist'], r: 42 },
        { at: sMid, from: [sMid[0], sMid[1] - 100 * s], to: eMid, ref: true, v: true, r: 54 },
        { at: S.left_hip, from: ext(S.left_ankle, S.left_hip, 0.3), to: S.left_shoulder, ref: true, pts: ['left_ankle', 'left_hip', 'left_shoulder'], r: 62 },
        { at: S.left_knee, from: ext(S.left_hip, S.left_knee, 0.5), to: S.left_ankle, ref: true, pts: ['left_hip', 'left_knee', 'left_ankle'], r: 58 },
      ];
      const lab = [];
      J.forEach((q, j) => {
        if (p < k0(j)) return;
        const u = p < T.ang ? step(p, k0(j), k0(j) + (ANG / 5) * 0.62) : 1;
        const col = tint(j, p);
        const hot = j === now;
        const a0 = Math.atan2(q.from[1] - q.at[1], q.from[0] - q.at[0]);
        let d = Math.atan2(q.to[1] - q.at[1], q.to[0] - q.at[0]) - a0;
        d = Math.atan2(Math.sin(d), Math.cos(d)) * u;
        const r = q.r * s * (sm ? 1.25 : 1);
        if (hot) {
          if (q.pts) line(g, q.pts.map((n) => S[n]), { color: C.blue, lw: sm ? 2.5 : 3 });
          else line(g, [q.at, q.to], { color: C.blue, lw: sm ? 2.5 : 3 });
          if (q.v) {
            line(g, [q.from, [q.at[0], q.at[1] + 100 * s]], { color: C.fg2, lw: 1.5, dash: [4, 4] });
            dot(g, q.at[0], q.at[1] + 100 * s, 3, C.fg2);
          } else (q.pts || []).forEach((n) => dot(g, ...S[n], sm ? 3.5 : 4.5, C.blue));
        }
        if (q.ref && !q.v) line(g, [q.at, q.from], { color: hot ? C.fg2 : alpha(C.fg2, 0.4), lw: 1.5, dash: [4, 4] });
        if (q.v && !hot) line(g, [q.at, q.from], { color: alpha(C.fg2, 0.4), lw: 1.5, dash: [4, 4] });
        g.beginPath();
        g.moveTo(...q.at);
        g.arc(...q.at, r, a0, a0 + d, d < 0);
        g.closePath();
        g.fillStyle = alpha(col, hot ? 0.34 : 0.22);
        g.fill();
        g.beginPath();
        g.arc(...q.at, r, a0, a0 + d, d < 0);
        g.strokeStyle = col;
        g.lineWidth = 2;
        g.stroke();
        lab.push([j, q.at, r, u, hot, a0 + d / 2]);
      });
      // 이름표: 왼쪽 열(목 · 몸통 · 다리), 오른쪽 열(위팔 · 아래팔)
      lab.forEach(([j, at, r, u, hot, am]) => {
        const right = j < 2;
        const x = right ? z.r : z.l;
        const y = at[1] + (right ? (sm && pose === 'P4' ? [38, 0][j] : DY[pose][j] * (sm ? 0.8 : 1)) : j === 2 ? (pose === 'P3' ? 0 : -6) : 0);
        const col = tint(j, p);
        const tip = add(at, [Math.cos(am) * r, Math.sin(am) * r]);
        const nameW = widthOf(g, NAMES[j], { size, weight: 600 });
        const edge = right ? x - 5 : x + 58;
        line(g, [[edge, y], tip], { color: hot ? alpha(C.blue, 0.8) : C.line, lw: 1 });
        text(g, NAMES[j], x, y - 8, { size, weight: 600, color: hot ? C.fg : C.fg2, halo: 4 });
        if (scored(j, p)) text(g, `${R.parts[j]}점`, x + nameW + 5, y - 8, { size, weight: 700, color: col, halo: 4 });
        text(g, fmt(valueAt(p, j) * u), x, y + 9, { size: size + 1, weight: 600, color: hot ? C.blue : C.fg, halo: 4 });
      });
    }

    function gauges(g, z, sm, p) {
      const size = sm ? 11 : 12;
      const lw = sm ? 44 : 56;
      const rw = sm ? 26 : 44;
      const gx = z.x + lw;
      const gw = z.w - lw - rw;
      const X = (v) => gx + (clamp(v, 0, MAX) / MAX) * gw;
      const rh = z.h / 5;
      const bh = sm ? 16 : 18;
      BANDS.forEach((bs, j) => {
        const y = z.y + rh * j + (sm ? 13 : 14);
        const hit = scored(j, p);
        const on = p >= k0(j);
        text(g, NAMES[j], z.x, y + bh / 2, { size: size + 1, weight: 600, color: on ? C.fg : C.mute });
        bs.forEach(([a, b, s]) => {
          const pick = hit && s === R.parts[j] && val(R.avg, j) >= a && val(R.avg, j) <= b;
          box(g, X(a) + 0.75, y, X(b) - X(a) - 1.5, bh, { r: 3, fill: pick ? PC[s] : alpha(PC[s], hit ? 0.1 : 0.2) });
          text(g, `${s}`, (X(a) + X(b)) / 2, y + bh / 2 + 0.5, { size, weight: pick ? 700 : 600, color: pick ? '#1a1206' : hit ? C.mute : C.fg2, align: 'center' });
          if (a) text(g, `${a}°`, X(a), y + bh + (sm ? 7 : 8), { size: sm ? 11 : 12, color: C.mute, align: 'center' });
        });
        if (j === 4) text(g, sm ? '골반 각 30° 이상' : '2점은 골반 각도 30° 이상일 때만', X(MAX) - 2, y + bh + (sm ? 7 : 8), { size, color: C.mute, align: 'right' });
        if (!on) return;
        const u = p < T.ang ? step(p, k0(j), k0(j) + (ANG / 5) * 0.62) : 1;
        // 프레임마다 잰 각(가는 눈금) → 평균(세모)
        if (p >= T.ang) {
          g.fillStyle = alpha(C.fg2, 0.55);
          for (let n = 0; n <= frameAt(p); n++) g.fillRect(X(val(R.samples[n], j)) - 0.5, y - 9, 1, 8);
        }
        const mx = X(valueAt(p, j) * u);
        g.beginPath();
        g.moveTo(mx, y + 1);
        g.lineTo(mx - 6, y - 9);
        g.lineTo(mx + 6, y - 9);
        g.closePath();
        g.fillStyle = C.blue;
        g.fill();
        if (hit) text(g, `${R.parts[j]}점`, z.x + z.w, y + bh / 2, { size: size + 2, weight: 700, color: PC[R.parts[j]], align: 'right' });
      });
    }

    // 표 하나: 칸 · 고른 행 · 열 · 칸
    function grid(g, t, x, y, cw, ch, { row, col, on, hit, size, cap, side, top, tone = C.blue, lift = 0 }) {
      const w = cw * t[0].length;
      const h = ch * t.length;
      box(g, x - 1, y - 1, w + 2, h + 2, { r: 3, fill: C.panel, stroke: C.line });
      if (on > 0) {
        box(g, x, y + row * ch, w * on, ch, { r: 2, fill: alpha(C.blue, 0.2) });
        box(g, x + col * cw, y, cw, h * on, { r: 2, fill: alpha(C.blue, 0.2) });
      }
      t.forEach((r, i) =>
        r.forEach((v, j) => {
          const me = hit && i === row && j === col;
          if (me) box(g, x + j * cw - 1, y + i * ch - 1, cw + 2, ch + 2, { r: 3, fill: tone });
          text(g, `${v}`, x + (j + 0.5) * cw, y + (i + 0.5) * ch + 0.5, { size, mono: true, weight: me ? 700 : 500, color: me ? '#0a0f17' : on > 0 && (i === row || j === col) ? C.fg : alpha(C.mute, 0.7), align: 'center' });
        }),
      );
      text(g, cap, x - side, y - (sm(size) ? 26 : 28) - lift, { size: size + 1, weight: 600, color: C.fg });
      if (top) text(g, top, x + w / 2, y - 10, { size, color: C.mute, align: 'center' });
    }
    const sm = (size) => size < 12;
    const TA1 = Array.from({ length: 6 }, (_, i) => [0, 1, 2].map((j) => TA[i * 3 + j][0])); // 손목 1점 열만
    const [ua, la, n, t, l] = R.parts;
    const inA = { row: Math.min(ua - 1, 5), col: la - 1 };
    const inB = { row: n - 1, col: (t - 1) * 2 + l - 1 };
    const inC = { row: R.A - 1, col: R.B - 1 };
    const chip = (g, s, x, y, size, col = C.blue) => {
      const w = widthOf(g, s, { size, weight: 700 }) + 12;
      box(g, x - w / 2, y - size * 0.8, w, size * 1.6, { r: 5, fill: C.bg, stroke: col, lw: 1.5 });
      text(g, s, x, y + 0.5, { size, weight: 700, color: C.fg, align: 'center' });
    };

    function result(g, x, y, w, h, small, p) {
      const a = step(p, T.C - 0.02, T.C + 0.02);
      if (!a) return;
      const col = GC(R.C);
      g.save();
      g.globalAlpha = a;
      box(g, x, y, w, h, { r: 8, fill: C.panel, stroke: col, lw: 1.5 });
      const big = small ? 36 : 46;
      text(g, 'RULA 점수', x + 12, y + (small ? 16 : 20), { size: small ? 12 : 13, weight: 600, color: C.fg2 });
      text(g, `${R.C}점`, x + 12, y + h * 0.47, { size: big * 0.8, weight: 700, color: col });
      text(g, R.grade, x + 12, y + h - (small ? 30 : 37), { size: small ? 12 : 14, weight: 700, color: C.fg });
      text(g, R.C >= CAPTURE ? '5점 이상 · 캡처' : '5점 미만', x + 12, y + h - (small ? 13 : 16), { size: small ? 11 : 12, color: C.mute });
      g.restore();
    }

    function wide(g, W, H, p) {
      text(g, phrase(p), 18, 24, { size: 16, weight: 600, color: C.fg });
      const z = { x: 118, y: 46, h: H - 58, l: 18, r: 352 };
      figure(g, z, false, p);
      result(g, 292, H - 156, 150, 142, false, p);
      const gx = Math.max(478, W * 0.44);
      const gw = W - gx - 18;
      text(g, '각도 구간과 부위 점수', gx, 24, { size: 13, weight: 600, color: C.fg });
      gauges(g, { x: gx, y: 40, w: gw, h: 218 }, false, p);
      // 표 셋
      const c = Math.min(20, (gw - 128) / 22, (H - 322) / 8);
      const y = H - 14 - c * 8;
      const xa = gx + 34;
      const xc = W - 18 - c * 7;
      const xb = (xa + c * 3 + xc) / 2 - c * 6 + 2;
      const o = { size: 12, lift: 8 };
      const sA = step(p, T.score, T.score + 0.035);
      const sB = step(p, T.A, T.A + 0.035);
      const sC = step(p, T.B + 0.03, T.B + 0.055);
      const hA = p > T.score + 0.04;
      const hB = p > T.A + 0.04;
      const hC = p > T.B + 0.06;
      grid(g, TA1, xa, y, c, c, { ...inA, ...o, on: sA, hit: hA, cap: 'Table A', side: 34, top: '아래팔' });
      grid(g, TB, xb, y, c, c, { ...inB, ...o, on: sB, hit: hB, cap: 'Table B', side: 20, top: '몸통 1–6 × 다리 1 · 2' });
      grid(g, TC, xc, y, c, c, { ...inC, ...o, on: sC, hit: hC, cap: 'Table C', side: 20, lift: 8, tone: GC(R.C), top: p < T.B ? 'B' : '' });
      const side = (s, x, row, on) => text(g, s, x - 8, y + (row + 0.5) * c, { size: 12, weight: 600, color: on ? C.fg : C.mute, align: 'right' });
      side('위팔', xa, sA ? inA.row : 0, sA);
      side('목', xb, sB ? inB.row : 0, sB);
      if (p < T.B) side('A', xc, 0, 0);
      if (hA) text(g, `${TA1[inA.row][inA.col]} + 손목 비틀림 1 = ${R.A}`, xa, y + c * 6 + 14, { size: 12, color: C.fg2, align: 'left' });
      // A · B가 Table C의 행 · 열로 옮겨 간다
      const mv = step(p, T.B, T.B + 0.035);
      const from = [xa + c * 1.5, y + c * 6 + 34];
      const fb = [xb + c * 6, y + c * 6 + 34];
      const up = clamp((mv - 0.55) / 0.45); // A는 표 아래로 먼저 옮긴 뒤 올린다(합 글을 덮지 않게)
      if (hA) chip(g, `A ${R.A}`, lerp(from[0], xc - 22, clamp(mv / 0.55)), lerp(from[1], y + (inC.row + 0.5) * c, up), 13);
      if (hB) chip(g, `B ${R.B}`, lerp(fb[0], xc + (inC.col + 0.5) * c, mv), lerp(fb[1], y - 11, mv), 13);
    }

    function tall(g, W, H, p) {
      text(g, phrase(p), 12, 20, { size: 13, weight: 600, color: C.fg });
      const fh = H * 0.5;
      const z = { x: 92, y: 38, h: fh - 6, l: 12, r: W - 78 };
      figure(g, z, true, p);
      result(g, W - 152, 38 + fh * 0.6, 142, fh * 0.4 - 4, true, p);
      const y0 = 38 + fh + 10;
      const ph = H - y0 - 8;
      const show = (a, b, fn) => {
        const k = Math.min(step(p, a - 0.008, a + 0.008), 1 - step(p, b - 0.008, b + 0.008));
        if (k <= 0) return;
        g.save();
        g.globalAlpha = k;
        fn();
        g.restore();
      };
      line(g, [[12, y0 - 6], [W - 12, y0 - 6]], { color: C.line, lw: 1 });
      show(-1, T.score, () => gauges(g, { x: 12, y: y0 + 2, w: W - 24, h: ph }, true, p));
      show(T.score, T.B, () => {
        const c = Math.min(18, (W - 24 - 34 - 28) / 15, (ph - 70) / 6);
        const y = y0 + 44;
        const xa = 12 + 30;
        const xb = W - 12 - c * 12;
        const sA = step(p, T.score, T.score + 0.035);
        const sB = step(p, T.A, T.A + 0.035);
        const hA = p > T.score + 0.04;
        const hB = p > T.A + 0.04;
        const o = { size: 11 };
        grid(g, TA1, xa, y, c, c, { ...inA, ...o, on: sA, hit: hA, cap: 'Table A', side: 30, top: '아래팔' });
        grid(g, TB, xb, y, c, c, { ...inB, ...o, on: sB, hit: hB, cap: 'Table B', side: 0, top: '몸통 1–6 × 다리 1 · 2' });
        text(g, '위팔', xa - 5, y + (inA.row + 0.5) * c, { size: 11, weight: 600, color: C.fg2, align: 'right' });
        text(g, '목', xb - 6, y + (inB.row + 0.5) * c, { size: 11, weight: 600, color: C.fg2, align: 'right' });
        if (hA) text(g, `${TA1[inA.row][inA.col]} + 손목 비틀림 1 = A ${R.A}`, 12, y + c * 6 + 20, { size: 13, weight: 700, color: C.blue });
        if (hB) text(g, `B ${R.B}`, xb + c * 6, y + c * 6 + 20, { size: 13, weight: 700, color: C.blue, align: 'center' });
      });
      show(T.B, 9, () => {
        const c = Math.min(22, (ph - 56) / 8);
        const y = y0 + 46;
        const xc = W - 12 - c * 7;
        const sC = step(p, T.B + 0.02, T.B + 0.05);
        const hC = p > T.B + 0.055;
        grid(g, TC, xc, y, c, c, { ...inC, size: 12, on: sC, hit: hC, cap: 'Table C', side: 0, lift: 6, tone: GC(R.C) });
        chip(g, `A ${R.A}`, xc - 24, y + (inC.row + 0.5) * c, 12);
        chip(g, `B ${R.B}`, xc + (inC.col + 0.5) * c, y - 11, 12);
        text(g, '부위 점수', 12, y0 + 12, { size: 12, weight: 600, color: C.fg });
        NAMES.forEach((s, j) => {
          const yy = y + 4 + j * 22 + (j > 1 ? 12 : 0);
          text(g, s, 12, yy, { size: 12, color: C.fg2 });
          text(g, `${R.parts[j]}점`, 78, yy, { size: 13, weight: 700, color: PC[R.parts[j]], align: 'right' });
        });
      });
    }

    return {
      draw(g, { w: W, h: H, sm, p }) {
        const k = sm ? Math.max(1, W / 358) : Math.min(1, W / 980); // 좁은 태블릿에서는 통째로 줄이고, 넓은 휴대폰에서는 키운다
        g.save();
        g.scale(k, k);
        (sm ? tall : wide)(g, W / k, H / k, p);
        g.restore();
      },
      read(p) {
        const i = [T.kp, T.ang, T.buf, T.score, T.C].findIndex((x) => p < x);
        return [
          ['지금 단계', ['키포인트', '각도 재기', '30프레임 평균', '부위 점수', '표 찾기', '판정'][i < 0 ? 5 : i]],
          ['몸통 각', p < k0(4) ? '–' : fmt(valueAt(p, 3))],
          ['Table A · B', p > T.A + 0.04 ? `${R.A} · ${R.B}` : p > T.score + 0.04 ? `${R.A} · –` : '–'],
          ['RULA 점수', p > T.B + 0.06 ? `${R.C}점` : '–'],
        ];
      },
    };
  },
};
