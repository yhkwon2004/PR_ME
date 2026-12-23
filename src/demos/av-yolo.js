// YOLOv2 신호등 인식: 13 × 13 × 5 출력 → 상자 복원 → 점수 문턱 τ → 같은 클래스 NMS → 최근 5프레임 투표.
// public/code/av-competition/av_missions.py의 decode · nms · vote · light_distance를 옮겨 브라우저에서 계산한다.
// 출력 텐서는 그 코드가 만든 합성 값(scripts/demos/av_competition.py → data/av-yolo.json)이고, 결과가 파이썬과 같은지는
// scripts/demos/check.mjs가 확인한다. 배경 그림은 원본의 카메라 치수로 그린 도형이다(사진 아님).
import D from './data/av-yolo.json';
import { C, alpha, box, clamp, dot, line, span, step, text, widthOf } from './kit.js';

// 원본의 상수 그대로
const S = 13;
const B = 5;
const STRIDE = 32;
const ANCHORS = [[0.5, 0.2], [1.0, 0.35], [1.6, 0.55], [2.6, 0.9], [4.2, 1.4]];
const TAU = 0.3;
const NMS_IOU = 0.45;
const VOTE_N = 5;
const VOTE_M = 4;
const F_PX = 300;
const H_BOX = 150;
const CAM_H = 650;
const LABEL = 'RYG';

const sig = (z) => 1 / (1 + Math.exp(-z));
// 식 (4) · (5): 칸 (cx, cy) · 앵커 b의 값 8개 → 상자 [x1 y1 x2 y2] px, 점수, 클래스
export function decodeOne(i, j, b, t) {
  const bx = (sig(t[0]) + j) * STRIDE;
  const by = (sig(t[1]) + i) * STRIDE;
  const bw = ANCHORS[b][0] * Math.exp(t[2]) * STRIDE;
  const bh = ANCHORS[b][1] * Math.exp(t[3]) * STRIDE;
  const m = Math.max(t[5], t[6], t[7]);
  const e = [t[5], t[6], t[7]].map((v) => Math.exp(v - m));
  const sum = e[0] + e[1] + e[2];
  const sc = e.map((v) => (sig(t[4]) * v) / sum);
  const score = Math.max(...sc);
  return { i, j, b, box: [bx - bw / 2, by - bh / 2, bx + bw / 2, by + bh / 2], score, cls: sc.indexOf(score) };
}
export function iou(a, b) {
  const w = Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0]));
  const h = Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1]));
  const n = w * h;
  return n > 0 ? n / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - n) : 0;
}
// 식 (6): 점수 순으로, 이미 남긴 같은 클래스 상자와 IoU가 λ보다 크면 지운다
export function nms(cands) {
  const keep = [];
  const drop = [];
  for (const c of [...cands].sort((a, b) => b.score - a.score)) {
    const hit = keep.find((k) => k.cls === c.cls && iou(k.box, c.box) > NMS_IOU);
    if (hit) drop.push({ ...c, over: iou(hit.box, c.box) });
    else keep.push(c);
  }
  return { keep, drop };
}
export function vote(hist, prev) {
  const last = hist.slice(-VOTE_N);
  if (last.filter((c) => c === 'G').length >= VOTE_M) return 'G';
  if (last.filter((c) => c === 'R' || c === 'Y').length >= VOTE_M) return 'R';
  return prev;
}
export const distance = (b) => (F_PX * H_BOX) / (b[3] - b[1]);

function one(cands) {
  const top = cands.filter((c) => c.score >= TAU).sort((a, b) => b.score - a.score);
  const r = nms(top);
  return { cands: top, ...r, lab: r.keep.length ? LABEL[r.keep[0].cls] : null };
}
export function run() {
  const all = [];
  for (let i = 0, n = 0; i < S; i++)
    for (let j = 0; j < S; j++)
      for (let b = 0; b < B; b++, n++) {
        const o = D.obj.find((x) => x[0] === i && x[1] === j && x[2] === b);
        const t = o ? o.slice(3) : Array.from({ length: 8 }, (_, k) => (parseInt(D.t.slice((n * 8 + k) * 2, (n * 8 + k) * 2 + 2), 36) - 648) / 100);
        all.push(decodeOne(i, j, b, t));
      }
  const first = one(all);
  const raw = [];
  const voted = [];
  const frames = D.frames.map((f) => {
    const r = one(f.map(([i, j, b, ...t]) => decodeOne(i, j, b, t)));
    raw.push(r.lab);
    voted.push(vote(raw, voted[voted.length - 1] ?? null));
    return r;
  });
  return { all, first, frames, raw, voted };
}

// ── 그림 ──
const TRUE = [208, 86.125, 84.375, 28.125]; // 참값 신호등 상자 (u, v, w, h): 신호등 1600 mm 앞
const P = { grid: [0.0, 0.08], boxes: [0.08, 0.25], cut: [0.25, 0.35], nms: [0.35, 0.5], done: [0.5, 0.56], vote: [0.56, 0.97] };
const INK = { R: C.red, Y: C.orange, G: C.green };
const KO = { R: '빨강', Y: '노랑', G: '초록' };
const ACT = { R: '정지', G: '출발' };

function scene(g, x, y, s, green) {
  const k = s / 416;
  const U = (X, Z) => x + (208 + (F_PX * X) / Z) * k;
  const V = (h, Z) => y + (208 + (F_PX * (CAM_H - h)) / Z) * k;
  const quad = (a, fill) => {
    g.beginPath();
    a.forEach(([X, Z], i) => (i ? g.lineTo(U(X, Z), V(0, Z)) : g.moveTo(U(X, Z), V(0, Z))));
    g.closePath();
    g.fillStyle = fill;
    g.fill();
  };
  g.fillStyle = '#111b2a';
  g.fillRect(x, y, s, s);
  g.fillStyle = '#0c131d';
  g.fillRect(x, V(0, 12000), s, s);
  quad([[-850, 900], [850, 900], [850, 12000], [-850, 12000]], '#1c2735');
  for (const e of [-850, 850]) line(g, [[U(e, 900), V(0, 900)], [U(e, 12000), V(0, 12000)]], { color: alpha(C.fg2, 0.6), lw: 1.5, cap: 'butt' });
  for (let Z = 2300; Z < 9000; Z += 1000) quad([[-22, Z], [22, Z], [22, Z + 500], [-22, Z + 500]], alpha(C.fg2, 0.5));
  for (let X = -800; X < 780; X += 190) quad([[X, 1160], [X + 95, 1160], [X + 95, 2040], [X, 2040]], alpha(C.fg2, 0.42));
  quad([[-850, 1060], [850, 1060], [850, 1120], [-850, 1120]], alpha(C.fg, 0.8));
  // 신호등: 길 위 가로대에 달린 가로형 3구
  for (const e of [-1020, 1020]) line(g, [[U(e, 1600), V(0, 1600)], [U(e, 1600), V(1300, 1600)]], { color: '#4a586d', lw: 5 * k, cap: 'butt' });
  line(g, [[U(-1020, 1600), V(1300, 1600)], [U(1020, 1600), V(1300, 1600)]], { color: '#4a586d', lw: 5 * k });
  const [u, v, w, h] = TRUE.map((a) => a * k);
  box(g, x + u - w / 2, y + v - h / 2, w, h, { r: h * 0.3, fill: '#05080d', stroke: '#6b7a90', lw: 1 });
  [C.red, C.orange, C.green].forEach((c, i) => dot(g, x + u + (i - 1) * w * 0.31, y + v, h * 0.33, i === (green ? 2 : 0) ? c : alpha(c, 0.16)));
}

export default {
  ratio: 2.46,
  ratioSm: 0.63,
  seconds: 25,
  still: 0.86,
  create() {
    const { all, first, frames, raw, voted } = run();
    const N = frames.length;
    const rank = [...all].sort((a, b) => b.score - a.score);
    const best = first.keep[0];
    const dup = first.drop[0];
    const at = (p) => (p < P.vote[0] ? -1 : Math.min(N - 1, Math.floor(span(p, ...P.vote) * N)));
    const name = (p) => (p < P.boxes[0] ? '격자' : p < P.cut[0] ? '상자 복원' : p < P.nms[0] ? '점수 문턱' : p < P.done[0] ? '겹침 지우기' : p < P.vote[0] ? '인식 결과' : '프레임 투표');
    const gs = (k) => raw.slice(Math.max(0, k - VOTE_N + 1), k + 1).filter((c) => c === 'G').length;
    const say = (p, k, sm) => {
      if (p < P.boxes[0]) return '영상을 13 × 13칸으로 나눕니다';
      if (p < P.cut[0]) return sm ? '칸마다 앵커 5개, 상자 845개를 복원합니다' : '칸마다 앵커 5개로 상자를 그려 모두 845개를 복원합니다';
      if (p < P.nms[0]) return `점수 0.30보다 낮은 상자 ${all.length - first.cands.length}개를 거릅니다`;
      if (p < P.done[0]) return sm ? `겹침 ${dup.over.toFixed(2)} > 0.45, 낮은 쪽을 지웁니다` : `두 상자의 겹침(IoU) ${dup.over.toFixed(2)}가 0.45보다 커서 점수가 낮은 쪽을 지웁니다`;
      if (p < P.vote[0]) return `빨간불, 상자 높이로 잰 거리 ${(distance(best.box) / 1000).toFixed(2)} m`;
      if (!raw[k]) return '놓친 프레임, 판단은 그대로 둡니다';
      if (k < 10 && raw[k] === 'G') return '초록으로 잘못 읽었지만 정지를 지킵니다';
      if (!voted[k]) return '프레임마다 라벨 하나, 4개가 모이면 정합니다';
      if (voted[k] === 'G') return '최근 5개 중 4개 이상이 초록이라 출발합니다';
      if (k >= 10) return `초록으로 바뀜, 최근 5개 중 초록 ${gs(k)}개`;
      const rs = raw.slice(Math.max(0, k - VOTE_N + 1), k + 1).filter((c) => c === 'R' || c === 'Y').length;
      if (rs < VOTE_M) return `빨강이 최근 5개 중 ${rs}개뿐이라 앞선 정지를 지킵니다`;
      return '최근 5개 중 4개 이상이 빨강이라 정지합니다';
    };

    function view(g, x, y, s, p, k, sm) {
      const z = s / 416;
      const R = (b, o) => box(g, x + b[0] * z, y + b[1] * z, (b[2] - b[0]) * z, (b[3] - b[1]) * z, { r: 2, ...o });
      const size = sm ? 11 : 12;
      g.save();
      g.beginPath();
      g.roundRect(x, y, s, s, 8);
      g.clip();
      scene(g, x, y, s, k >= 10);
      const early = 1 - step(p, P.done[0], P.vote[0]);
      if (early > 0) {
        // 13 × 13 격자
        const a = step(p, 0.005, P.grid[1] * 0.7);
        const n = S * a;
        for (let i = 1; i < S; i++) {
          line(g, [[x + i * STRIDE * z, y], [x + i * STRIDE * z, y + s * Math.min(1, n / S)]], { color: alpha(C.blue, 0.26 * early), lw: 1, cap: 'butt' });
          line(g, [[x, y + i * STRIDE * z], [x + s * Math.min(1, n / S), y + i * STRIDE * z]], { color: alpha(C.blue, 0.26 * early), lw: 1, cap: 'butt' });
        }
        // 상자 845개: 윗줄부터 복원 → 문턱에서 걸러짐
        const rows = span(p, P.boxes[0], P.boxes[1] - 0.04) * S;
        const left = 1 - step(p, P.cut[0] + 0.01, P.cut[1] - 0.03);
        if (rows > 0 && left > 0) {
          g.beginPath();
          for (const c of all) if (c.i < rows && c.score < TAU) g.rect(x + c.box[0] * z, y + c.box[1] * z, (c.box[2] - c.box[0]) * z, (c.box[3] - c.box[1]) * z);
          g.strokeStyle = alpha(C.fg2, 0.3 * left);
          g.lineWidth = 1;
          g.stroke();
        }
        if (rows > 2 && p < P.done[0]) {
          box(g, x + best.j * STRIDE * z, y + best.i * STRIDE * z, STRIDE * z, STRIDE * z, { r: 2, fill: alpha(C.blue, 0.22), stroke: C.blue, lw: 1.5 });
          text(g, sm ? `칸 ${best.j},${best.i}` : `칸 (${best.j}, ${best.i})`, x + (best.j + 0.5) * STRIDE * z, y + best.i * STRIDE * z - (sm ? 9 : 11), { size, color: C.blue, weight: 600, align: 'center', halo: 4 });
          const kill = step(p, P.nms[0] + 0.07, P.nms[0] + 0.1);
          if (kill < 1) R(dup.box, { stroke: alpha(p < P.nms[0] ? C.blue : C.red, 1 - kill), lw: 1.8, dash: p < P.nms[0] ? null : [4, 3] });
          R(best.box, { stroke: p < P.nms[0] ? C.blue : C.green, lw: 2.2 });
        }
        // 확대: 겹친 두 상자
        const inset = step(p, P.cut[1] - 0.02, P.nms[0] + 0.02) * (1 - step(p, P.done[0], P.done[0] + 0.03));
        if (inset > 0) {
          g.globalAlpha = inset;
          const iw = s * 0.9;
          const ih = s * 0.36;
          const ix = x + s * 0.05;
          const iy = y + s * 0.59;
          const q = iw / 134;
          const X = (u) => ix + iw / 2 + (u - 208) * q;
          const Y = (v) => iy + ih / 2 + (v - 86.1) * q;
          box(g, ix, iy, iw, ih, { r: 6, fill: '#0b1119', stroke: C.line });
          text(g, '확대', ix + 10, iy + 13, { size, color: C.mute });
          box(g, X(TRUE[0] - TRUE[2] / 2), Y(TRUE[1] - TRUE[3] / 2), TRUE[2] * q, TRUE[3] * q, { r: 8, fill: '#05080d' });
          [C.red, C.orange, C.green].forEach((c, i) => dot(g, X(208 + (i - 1) * TRUE[2] * 0.31), Y(86.1), TRUE[3] * 0.3 * q, alpha(c, i ? 0.14 : 0.75)));
          const kill = step(p, P.nms[0] + 0.07, P.nms[0] + 0.1);
          const Q = (b, o) => box(g, X(b[0]), Y(b[1]), (b[2] - b[0]) * q, (b[3] - b[1]) * q, { r: 2, ...o });
          if (kill < 1) {
            Q(dup.box, { stroke: alpha(C.red, 1 - kill), lw: 2, dash: [6, 4] });
            text(g, dup.score.toFixed(2), X(dup.box[2]), Y(dup.box[3]) + 9, { size, color: alpha(C.red, 1 - kill), weight: 700, align: 'right' });
          }
          Q(best.box, { stroke: C.green, lw: 2.4 });
          text(g, best.score.toFixed(2), X(best.box[0]) + 1, Y(dup.box[3]) + 9, { size, color: C.green, weight: 700 });
          g.globalAlpha = 1;
        }
      }
      // 인식 결과: 상자 하나와 라벨
      const r = k < 0 ? (p >= P.done[0] ? first : null) : frames[k];
      if (r) {
        const c = r.keep[0];
        if (c) {
          const col = INK[LABEL[c.cls]];
          R(c.box, { stroke: col, lw: 2.6 });
          const s1 = `${KO[LABEL[c.cls]]} ${c.score.toFixed(2)}`;
          const tw = widthOf(g, s1, { size: size + 1, weight: 700 }) + 14;
          box(g, x + c.box[0] * z - 1, y + c.box[1] * z - 25, tw, 21, { r: 5, fill: col });
          text(g, s1, x + c.box[0] * z + 6, y + c.box[1] * z - 14, { size: size + 1, color: '#0a0f17', weight: 700 });
        } else {
          const m = x + s / 2;
          box(g, m - 42, y + 34 * z, 84, 22, { r: 5, fill: '#0b1119', stroke: C.mute });
          text(g, '상자 없음', m, y + 34 * z + 11.5, { size, color: C.fg2, weight: 600, align: 'center' });
        }
        if (k >= 0) text(g, `프레임 ${k}`, x + 12, y + 16, { size: size + 1, color: C.fg, weight: 700, halo: 4 });
      }
      g.restore();
      box(g, x, y, s, s, { r: 8, stroke: C.line });
    }

    // 점수 순 상자: τ를 넘은 것과 아닌 것, NMS가 남긴 것과 지운 것
    function list(g, x, y, w, p, k, sm) {
      const size = sm ? 11 : 12;
      const rh = sm ? 25 : 32;
      const bx = x + (sm ? 92 : 150);
      const bw = w - (sm ? 92 + 92 : 150 + 210);
      text(g, sm ? '점수 순 상자' : k < 0 ? '점수 순 상자(845개 중 위에서 셋)' : `프레임 ${k}의 점수 순 상자`, x, y, { size: size + 1, color: C.fg, weight: 600 });
      const live = k >= 0 || p >= P.cut[0] - 0.05;
      const grow = k >= 0 ? 1 : step(p, P.cut[0] - 0.05, P.cut[0] + 0.02);
      const rows = !live ? [] : k < 0 ? rank.slice(0, 3) : frames[k].cands;
      const top = y + (sm ? 15 : 20);
      const tx = bx + bw * TAU;
      rows.forEach((c, i) => {
        const cy = top + rh * i + rh / 2;
        const low = c.score < TAU;
        const judged = k >= 0 || p >= P.nms[0] + 0.05;
        const kept = i === 0;
        const col = low ? C.mute : !judged ? C.blue : kept ? C.green : C.red;
        text(g, sm ? `칸 ${c.j},${c.i} 앵커 ${c.b + 1}` : `칸 (${c.j}, ${c.i}) · 앵커 ${c.b + 1}`, x, cy, { size, color: low ? C.mute : C.fg2 });
        box(g, bx, cy - 6, bw, 12, { r: 4, fill: C.panel });
        box(g, bx, cy - 6, Math.max(3, bw * c.score * grow), 12, { r: 4, fill: col });
        text(g, c.score.toFixed(2), bx + bw + 8, cy, { size: size + 1, color: low ? C.mute : C.fg, weight: 700 });
        const over = first.drop[0]?.over;
        const d = k < 0 ? over : frames[k].drop[0]?.over;
        const why = low ? (p >= P.cut[0] + 0.02 || k >= 0 ? '0.30 미만' : '') : !judged ? '' : kept ? '남김' : sm ? '겹쳐 지움' : `겹침 ${d.toFixed(2)} > 0.45 지움`;
        text(g, why, x + w, cy, { size, color: low ? C.mute : col, weight: 600, align: 'right' });
      });
      if (live) {
        const n = rows.length;
        const ty = top + rh * (k < 0 ? 3 : Math.max(n, 0)) + (sm ? 10 : 14);
        const s1 = k < 0 ? '나머지 842개도 모두 0.30 미만' : n ? '나머지 상자는 모두 0.30 미만' : '0.30을 넘은 상자가 없습니다';
        text(g, s1, x, ty, { size, color: n ? C.mute : C.fg2 });
        if (n) {
          line(g, [[tx, top + 1], [tx, top + rh * n - 1]], { color: C.orange, lw: 1.5, dash: [3, 3], cap: 'butt' });
          text(g, '문턱 0.30', tx, y, { size, color: C.orange, weight: 600, align: 'center', halo: 3 });
        }
      } else text(g, '상자를 모두 복원하면 점수 순으로 세웁니다', x, top + rh * 0.5, { size, color: C.mute });
    }

    // 20프레임: 실제 불빛 · 프레임 라벨 · 투표 결과
    function votes(g, x, y, w, k, sm) {
      const size = sm ? 11 : 12;
      const lw = sm ? 40 : 78;
      const cw = (w - lw) / N;
      const rh = sm ? 21 : 30;
      text(g, sm ? '20프레임 투표' : '20프레임 투표(최근 5개 중 4개가 같아야 바뀜)', x, y, { size: size + 1, color: C.fg, weight: 600 });
      const now = k < 0 ? null : voted[k];
      const s1 = k < 0 ? '' : now ? `투표 신호 ${ACT[now]}` : '아직 정하지 않음';
      if (s1) {
        const tw = widthOf(g, s1, { size: size + 1, weight: 700 }) + 20;
        box(g, x + w - tw, y - 12, tw, 24, { r: 12, fill: alpha(now ? INK[now] : C.off, 0.2), stroke: now ? INK[now] : C.line, lw: 1.4 });
        text(g, s1, x + w - tw / 2, y + 0.5, { size: size + 1, color: now ? INK[now] : C.fg2, weight: 700, align: 'center' });
      }
      const y0 = y + (sm ? 20 : 26);
      [[sm ? '실제' : '실제 불빛', (i) => (i < 10 ? 'R' : 'G')], [sm ? '라벨' : '프레임 라벨', (i) => raw[i]], [sm ? '투표' : '투표 신호', (i) => voted[i]]].forEach(([nm, of], r) => {
        const cy = y0 + r * rh;
        text(g, nm, x, cy + rh / 2 - 1, { size, color: C.mute });
        for (let i = 0; i < N; i++) {
          const show = i <= k;
          const v = show ? of(i) : null;
          const c = v ? INK[v] : C.off;
          const wrong = r === 1 && show && v !== (i < 10 ? 'R' : 'G');
          box(g, x + lw + i * cw + 1, cy + 1, cw - 2, rh - 4, { r: 3, fill: v ? alpha(c, r === 0 ? 0.3 : 0.8) : C.panel, stroke: wrong ? C.fg : show ? null : C.line, lw: wrong ? 1.6 : 1 });
          if (show) text(g, v ? (r === 2 ? ACT[v][0] : KO[v][0]) : r === 1 ? '없' : '–', x + lw + (i + 0.5) * cw, cy + rh / 2 - 0.5, { size, color: v ? (r === 0 ? c : '#0a0f17') : C.mute, weight: 700, align: 'center' });
        }
      });
      if (k >= 0) {
        const a = Math.max(0, k - VOTE_N + 1);
        box(g, x + lw + a * cw - 1, y0 + rh - 2, (k + 1 - a) * cw + 2, rh + 2, { r: 5, stroke: C.fg, lw: 1.8 });
      }
      for (const i of [0, 5, 10, 15, 19]) text(g, `${i}`, x + lw + (i + 0.5) * cw, y0 + rh * 3 + (sm ? 7 : 9), { size, color: C.mute, align: 'center' });
      return y0 + rh * 3;
    }

    return {
      draw(g, { w: W, h: H, sm, p }) {
        const k = at(p);
        text(g, say(p, k, sm), sm ? 14 : 16, 23, { size: sm ? 13 : 15, color: C.fg, weight: 700, max: W - 28 });
        if (sm) {
          const s = Math.min(W - 60, H - 288);
          view(g, (W - s) / 2, 42, s, p, k, sm);
          list(g, 14, 42 + s + 20, W - 28, p, k, sm);
          votes(g, 14, H - 98, W - 28, k, sm);
          return;
        }
        const s = H - 60;
        view(g, 16, 44, s, p, k, sm);
        const x = s + 48;
        list(g, x, 58, W - x - 18, p, k, sm);
        votes(g, x, 250, W - x - 18, k, sm);
        const n = k < 0 ? 0 : raw.slice(Math.max(0, k - 4), k + 1);
        text(g, k < 0 ? '한 프레임의 인식이 끝나면 20프레임을 이어서 봅니다' : `최근 ${n.length}개: 빨강 ${n.filter((c) => c === 'R').length} · 초록 ${n.filter((c) => c === 'G').length} · 놓침 ${n.filter((c) => !c).length}`, x, H - 28, { size: 13, color: k < 0 ? C.mute : C.fg2 });
        if (k >= 0) text(g, '빨 빨강 · 초 초록 · 없 놓침 · 정 정지 · 출 출발', W - 18, H - 28, { size: 12, color: C.mute, align: 'right' });
      },
      read(p) {
        const k = at(p);
        const left = k >= 0 ? frames[k].keep.length : p < P.cut[0] ? Math.round(span(p, P.boxes[0], P.boxes[1] - 0.04) * S) * S * B : p < P.nms[0] + 0.08 ? first.cands.length : first.keep.length;
        const lab = k >= 0 ? raw[k] : p >= P.done[0] ? first.lab : undefined;
        return [
          ['단계', name(p)],
          ['남은 상자', left ? `${left}개` : k >= 0 ? '없음' : '–'],
          ['이 프레임 라벨', lab === undefined ? '–' : lab ? KO[lab] : '놓침'],
          ['투표 신호', k < 0 || !voted[k] ? '–' : ACT[voted[k]]],
        ];
      },
    };
  },
};
