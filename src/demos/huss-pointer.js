// HUSS 증거 정리: 라벨 붙은 낱말 → 인물 × 사건 × 시간 배열 → 포인터(칸 주소) → 타임라인 · 관계도.
// public/code/huss-evidence-ai/evidence_array.py의 store() · connect()를 그대로 옮긴 계산이다. 예시 문장 · 라벨은 그 코드의 DEMO
// (scripts/demos/huss_pointer.py → data/huss-pointer.json)이고, 결과가 파이썬과 같은지는 scripts/demos/check.mjs가 확인한다.
import D from './data/huss-pointer.json';
import { C, alpha, arrow, box, dot, ease, lerp, line, span, step, text, widthOf } from './kit.js';

const isPerson = (v) => v.label === '명사' && (v.role === '주체' || v.role === '대상');
const acts = (cell, role) => cell.some((v) => isPerson(v) && v.role === role);
// 낱말을 원문 위치에 맞춘다 — 원문에 없는 말은 거부
export function labelTokens(e, src, labelled) {
  let cur = 0;
  const out = labelled.map(([w, label, role], k) => {
    const a = src.indexOf(w, cur);
    if (!w || w !== w.trim() || a < 0 || src.slice(cur, a).trim()) throw new Error(`원문에 없는 토큰: ${w}`);
    cur = a + w.length;
    return { e, k, a, b: cur, w, label, role };
  });
  if (src.slice(cur).trim()) throw new Error('라벨이 붙지 않은 원문');
  return out;
}
function owners(toks) {
  const people = toks.filter(isPerson);
  const anchor = people.find((v) => v.role === '주체') || people[0];
  const last = {};
  return toks.map((v) => {
    if (isPerson(v)) last[v.role] = v;
    return (isPerson(v) ? v : last[v.role] || anchor).w;
  });
}
export function slots(sents) {
  let t = 0;
  const out = sents.map((toks, e) => {
    const c = toks.find((v) => v.w in D.delta);
    if (e > 0 && c) t += D.delta[c.w];
    return t;
  });
  const low = Math.min(...out);
  return out.map((x) => x - low);
}
export const render = (toks) => {
  let s = '';
  let prev = null;
  for (const v of [...toks].sort((x, y) => x.e - y.e || x.k - y.k)) {
    s += (prev && (v.e !== prev.e || v.a > prev.b) ? ' ' : '') + v.w;
    prev = v;
  }
  return s;
};
const judge = (a, b) => a[1] === b[1] && a[2] === b[2] && a[0] !== b[0]; // 연결 판단 J의 규칙 대역(예시)

export function run() {
  const sents = D.sents.map(([src, lab], e) => labelTokens(e, src, lab));
  const V = sents.flat();
  const P = [...new Set(V.filter(isPerson).map((v) => v.w))];
  const t = slots(sents);
  const shape = [P.length, sents.length, Math.max(...t) + 1];
  const A = new Map(); // 'p,e,t' → 낱말 객체들(복사 없음)
  sents.forEach((toks, e) => {
    const who = owners(toks);
    toks.forEach((v, i) => {
      const key = [P.indexOf(who[i]), e, t[e]].join();
      A.set(key, [...(A.get(key) || []), v]);
    });
  });
  const at = (q) => A.get(q.join()) || [];
  const G = [];
  const L = [];
  for (let s = 0; s < shape[2]; s++)
    for (let e = 0; e < shape[1]; e++) {
      const ptrs = P.map((_, p) => [p, e, s]).filter((q) => at(q).length);
      if (!ptrs.length) continue;
      L.push(ptrs);
      const O = ptrs.filter((q) => acts(at(q), '대상'));
      for (const a of ptrs.filter((q) => acts(at(q), '주체'))) {
        const N = O.filter((b) => judge(a, b));
        G.push(...(N.length ? N.map((b) => [a, b]) : [[a, null]]));
      }
    }
  const out = new Set([...G.flat().filter(Boolean), ...L.flat()].flatMap(at));
  const cells = [...A].map(([k, c]) => [k.split(',').map(Number), c]).sort(([a], [b]) => a[0] - b[0] || a[1] - b[1] || a[2] - b[2]);
  return {
    sents, V, P, t, shape, A, at, G, L, cells,
    acts: G.map(([a]) => render(at(a).filter((v) => v.role === '행위'))),
    lines: L.map((ptrs) => render(ptrs.flatMap(at))),
    used: out.size,
    outside: [...out].filter((v) => !V.includes(v)).length,
  };
}

const HUE = [C.blue, C.violet, C.orange]; // 칸(인물 행)마다 한 색 — 문장 · 배열 · 결과에서 같은 색
const CAP = [
  [0, '문장을 낱말로 나누고 라벨을 붙입니다'],
  [0.2, '낱말을 인물 × 사건 × 시간 칸에 그대로 넣습니다'],
  [0.47, '포인터는 글이 아니라 칸의 주소만 가집니다'],
  [0.655, '주소가 가리키는 칸에서 원문을 꺼내 놓습니다'],
  [0.9, '새로 쓰지 않고 꺼냈습니다'],
];
const STAGE = ['라벨 붙이기', '칸에 넣기', '주소 잇기', '꺼내 놓기', '확인'];
const stageOf = (p) => CAP.reduce((k, [a], i) => (p >= a ? i : k), 0);
const FLY = [[0.21, 0.32], [0.345, 0.455]]; // 문장별로 낱말이 칸에 들어가는 구간
const TAG = [0.49, 0.64];
const OUT = [[0.665, 0.735], [0.735, 0.81]];
const GR = [0.81, 0.885];
const addr = (q) => `(${q.join(',')})`;
const FULL = 1040; // 데스크톱 배치에 드는 가장 좁은 폭 — 더 좁은 태블릿에서는 통째로 줄인다
const PHONE = 358; // 휴대폰 배치의 폭 — 다른 폭에서는 통째로 맞춘다(높이가 비율로 정해져 잘리거나 비지 않게)

export default {
  ratio: 2.36,
  ratioSm: 0.52,
  seconds: 24,
  still: 1,
  create() {
    const R = run();
    const hue = (v) => HUE[R.cells.findIndex(([, c]) => c.includes(v))];
    const cellOf = (v) => R.cells.find(([, c]) => c.includes(v))[0];
    const filledAt = (q) => { // 칸마다 마지막 낱말이 도착하는 시각
      const toks = R.at(q);
      const [a, b] = FLY[toks[0].e];
      return [a, b, toks];
    };
    // 글자 폭은 매번 잰다 — 글꼴이 나눠 받아져 뒤늦게 바뀔 수 있다
    function layout(g, W, H, sm) {
      const fs = sm ? 13 : 15;
      const ls = sm ? 11 : 12;
      const sx = sm ? 12 : 20;
      const chips = R.sents.map((toks) => {
        const src = D.sents[toks[0].e][0];
        const opt = { size: fs, weight: 600 };
        let x = sx;
        const ws = toks.map((v) => Math.max(widthOf(g, v.w, opt), widthOf(g, v.label, { size: ls })) + (sm ? 6 : 12));
        const pad = sm ? Math.min(9, (W - 24 - 3 * (toks.length - 1) - ws.reduce((a, b) => a + b)) / toks.length) : 0;
        return toks.map((v, i) => {
          const w = ws[i] + pad;
          const c = { v, x, w, nx: sx + widthOf(g, src.slice(0, v.a), opt), nw: widthOf(g, v.w, opt) };
          x += w + (sm ? 3 : 5);
          return c;
        });
      });
      const flow = (toks, x0, size) => {
        const src = D.sents[toks[0].e][0];
        return toks.map((v) => ({ v, x: x0 + widthOf(g, src.slice(0, v.a), { size, weight: 600 }) }));
      };
      const ox = sm ? 12 : W - 362;
      const cube = sm ? { cx: 172, y: 190, a: 41, b: 14, c: 12, pitch: 73 } : { cx: W * 0.518, y: 74, a: 60, b: 23.5, c: 20, pitch: (H - 74 - 158) / 2 };
      const oy = sm ? cube.y + cube.pitch * 2 + cube.b * 4 + cube.c + 40 : 74;
      return { fs, ls, sx, sy: sm ? [58, 122] : [100, 236], chips, ox, oy, cube, rows: sm ? [oy + 24, oy + 67] : [oy + 36, oy + 99], lines: R.sents.map((toks) => flow(toks, ox + (sm ? 52 : 56), fs)), gy: sm ? oy + 112 : oy + 176 };
    }
    const pt = (K, p, e, t, z = 0) => [K.cx + (t - e) * K.a, K.y + p * K.pitch + (t + e) * K.b + z];
    const mid = (K, [p, e, t]) => pt(K, p, e + 0.5, t + 0.5);
    function face(g, pts, fill, stroke, lw = 1) {
      g.beginPath();
      pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y)));
      g.closePath();
      if (fill) {
        g.fillStyle = fill;
        g.fill();
      }
      g.lineWidth = lw;
      g.lineJoin = 'round';
      g.strokeStyle = stroke;
      g.stroke();
    }
    function cuboid(g, K, [p, e, t], col, on) {
      const s = on > 0.02 ? alpha(col, 0.35 + 0.6 * on) : 'rgba(232,237,244,0.24)';
      const f = (a) => (on > 0.02 ? alpha(col, a * on) : null);
      const lw = on > 0.02 ? 1.4 : 1;
      face(g, [pt(K, p, e + 1, t), pt(K, p, e + 1, t + 1), pt(K, p, e + 1, t + 1, K.c), pt(K, p, e + 1, t, K.c)], f(0.18), s, lw);
      face(g, [pt(K, p, e, t + 1), pt(K, p, e + 1, t + 1), pt(K, p, e + 1, t + 1, K.c), pt(K, p, e, t + 1, K.c)], f(0.1), s, lw);
      face(g, [pt(K, p, e, t), pt(K, p, e, t + 1), pt(K, p, e + 1, t + 1), pt(K, p, e + 1, t)], f(0.32), s, lw);
    }
    const tagW = (sm) => (sm ? 48 : 54);
    function tag(g, q, x, y, col, sm, a = 1) {
      const w = tagW(sm);
      box(g, x, y - 9, w, 18, { r: 5, fill: C.bg });
      box(g, x, y - 9, w, 18, { r: 5, fill: alpha(col, 0.16 * a), stroke: alpha(col, 0.75 * a) });
      text(g, addr(q), x + w / 2, y + 0.5, { size: sm ? 11 : 12, color: alpha(col, a), align: 'center', mono: true, weight: 600 });
    }
    return {
      draw(g, { w, h, sm, p }) {
        const z = sm ? w / PHONE : Math.min(1, w / FULL);
        const [W, H] = [w / z, h / z];
        g.scale(z, z);
        const L = layout(g, W, H, sm);
        const K = L.cube;
        const st = stageOf(p);
        // 지금 하는 일
        dot(g, L.sx + 10, 26, 10, st === 4 ? C.green : C.blue);
        text(g, String(st + 1), L.sx + 10, 26.5, { size: 12, color: '#08111c', weight: 700, align: 'center' });
        text(g, CAP[st][1], L.sx + 28, 26.5, { size: sm ? 14 : 17, color: C.fg, weight: 700 });
        if (!sm && st === 4) text(g, `꺼낸 낱말 ${R.used}개 모두 입력 문장에 있던 말 · 새로 쓴 말 ${R.outside}개`, L.sx + 28 + widthOf(g, CAP[4][1], { size: 17, weight: 700 }) + 20, 27, { size: 14, color: C.green, weight: 600 });

        // 1) 문장 → 낱말 · 라벨 · 역할
        const t1 = [[0.03, 0.09], [0.1, 0.17]];
        R.sents.forEach((toks, e) => {
          const y = L.sy[e];
          const [a, b] = t1[e];
          const s = step(p, a - 0.02, a + 0.02);
          if (!sm) text(g, `입력 문장 ${e} · ${e ? '합성 예문' : '예문'}`, L.sx, y - 27, { size: 12, color: C.mute });
          const cs = L.chips[e];
          cs.forEach((c, k) => {
            const on = step(p, a + ((b - a) * k) / cs.length, a + ((b - a) * (k + 1.4)) / cs.length);
            const col = hue(c.v);
            const [fa, fb] = FLY[e];
            const gone = step(p, fa + ((fb - fa) * k * 0.7) / cs.length, fa + ((fb - fa) * k * 0.7) / cs.length + 0.02);
            const x = lerp(c.nx + c.nw / 2, c.x + c.w / 2, s);
            if (on > 0) box(g, c.x, y - (sm ? 12 : 14), c.w, sm ? 24 : 28, { r: 6, fill: alpha(col, 0.15 * on * (1 - 0.6 * gone)), stroke: alpha(col, 0.65 * on * (1 - 0.55 * gone)) });
            text(g, c.v.w, x, y + 0.5, { size: L.fs, weight: 600, color: gone > 0.5 ? C.mute : C.fg, align: 'center' });
            if (on > 0) text(g, c.v.label, c.x + c.w / 2, y + (sm ? 21 : 25), { size: L.ls, color: alpha(C.fg2, on), align: 'center' });
          });
          // 역할 묶음
          const r = step(p, b, b + 0.025);
          for (let i = 0; r > 0 && i < cs.length; ) {
            let j = i;
            while (j + 1 < cs.length && cs[j + 1].v.role === cs[i].v.role) j++;
            const [x0, x1] = [cs[i].x + 2, cs[j].x + cs[j].w - 2];
            const y0 = y + (sm ? 30 : 37);
            line(g, [[x0, y0], [x1, y0]], { color: alpha(C.mute, 0.7 * r), lw: 1.5 });
            text(g, cs[i].v.role, (x0 + x1) / 2, y0 + (sm ? 9 : 12), { size: L.ls, color: alpha(C.mute, r), align: 'center', weight: 600 });
            i = j + 1;
          }
        });
        const d = step(p, 0.322, 0.345);
        if (!sm && d > 0) text(g, `‘다음 날’이 있어 시간 칸 +${D.delta['다음 날']}`, L.sx, L.sy[1] + 76, { size: 13, color: alpha(C.fg2, d), weight: 600 });
        if (!sm) {
          const y = H - 66;
          text(g, '같은 색 = 같은 칸', L.sx, y, { size: 12, color: C.mute });
          text(g, '칸 주소 = (인물, 사건, 시간)', L.sx, y + 21, { size: 12, color: C.mute });
          text(g, `칸 ${R.shape.join(' × ')} = ${R.shape.reduce((a, b) => a * b)}개, 낱말이 든 칸 ${R.cells.length}개`, L.sx, y + 42, { size: 12, color: C.mute });
        }

        // 2) 인물 × 사건 × 시간 배열
        const [np, ne, nt] = R.shape;
        for (let q = np - 1; q >= 0; q--) {
          for (let e = 0; e < ne; e++)
            for (let t = 0; t < nt; t++) {
              const c = [q, e, t];
              if (!R.at(c).length) {
                cuboid(g, K, c, C.mute, 0);
                continue;
              }
              const [a, b, toks] = filledAt(c);
              const n = toks.filter((v) => p >= a + (b - a) * ((v.k * 0.7) / R.sents[v.e].length + 0.3)).length;
              const on = step(p, a + (b - a) * ((toks[0].k * 0.7) / R.sents[toks[0].e].length + 0.2), a + (b - a) * ((toks[0].k * 0.7) / R.sents[toks[0].e].length + 0.34));
              cuboid(g, K, c, HUE[q], on);
              const [x, y] = mid(K, c);
              const sw = step(p, TAG[0], TAG[0] + 0.03);
              if (n && sw < 1) text(g, `낱말 ${n}`, x, y + 0.5, { size: sm ? 11 : 13, color: alpha(C.fg, 1 - sw), weight: 700, align: 'center' });
              if (sw > 0) text(g, addr(c), x, y + 0.5, { size: sm ? 11 : 13, color: alpha(C.fg, sw), weight: 700, align: 'center', mono: true });
            }
          const [lx, ly] = pt(K, q, ne, 0);
          text(g, R.P[q], lx - 9, ly - (sm ? 4 : 5), { size: sm ? 12 : 14, color: HUE[q], weight: 700, align: 'right' });
          text(g, `인물 ${q}`, lx - 9, ly + (sm ? 10 : 13), { size: L.ls, color: C.mute, align: 'right' });
        }
        for (let i = 0; i < 2; i++) {
          const [ax, ay] = pt(K, np - 1, ne, i + 0.5, K.c);
          text(g, `시간 ${i}`, ax - 8, ay + (sm ? 9 : 11), { size: L.ls, color: C.fg2, align: 'right', weight: 600 });
          const [bx, by] = pt(K, np - 1, i + 0.5, nt, K.c);
          text(g, `사건 ${i}`, bx + 8, by + (sm ? 9 : 11), { size: L.ls, color: C.fg2, weight: 600 });
        }
        if (sm && d > 0) {
          const x = K.cx + K.a * 2 + 12;
          ['‘다음 날’', '시간 칸', `+${D.delta['다음 날']}`].forEach((s, i) => text(g, s, x, K.y + K.pitch + 12 + i * 15, { size: 11, color: alpha(C.fg2, d), weight: 600 }));
        }
        // 낱말이 칸으로 날아간다
        R.sents.forEach((toks, e) => {
          const [a, b] = FLY[e];
          if (p < a || p > b + 0.01) return;
          L.chips[e].forEach((c, k) => {
            const u = span(p, a + ((b - a) * k * 0.7) / toks.length, a + (b - a) * ((k * 0.7) / toks.length + 0.3));
            if (u <= 0 || u >= 1) return;
            const [x1, y1] = mid(K, cellOf(c.v));
            const m = ease(u);
            const y0 = L.sy[e];
            text(g, c.v.w, lerp(c.x + c.w / 2, x1, m), lerp(y0, y1, m) - Math.sin(Math.PI * m) * (sm ? 0 : 26), { size: L.fs, weight: 700, color: alpha(hue(c.v), 1 - span(u, 0.72, 0.95)), align: 'center', halo: u < 0.72 ? 4 : 0 });
          });
        });

        // 3) 결과 자리: 처음에는 주소만, 그다음 원문
        const rs = step(p, TAG[0], TAG[0] + 0.03);
        const on = 0.35 + 0.65 * rs;
        const head = (s, y, sub) => {
          text(g, s, L.ox, y, { size: sm ? 13 : 15, color: alpha(C.fg, on), weight: 700 });
          if (sub) text(g, sub, L.ox + widthOf(g, s, { size: sm ? 13 : 15, weight: 700 }) + 10, y + 0.5, { size: L.ls, color: alpha(C.mute, on) });
        };
        head('타임라인', L.oy, '시간 칸 순서로 꺼내기');
        line(g, [[L.ox + 5, L.rows[0]], [L.ox + 5, L.rows[1]]], { color: C.line, lw: 2 });
        const fly = []; // 움직이는 주소표 — 맨 위에 그린다
        const place = (q, x, y, k) => {
          const a = TAG[0] + 0.03 + k * 0.012;
          const u = step(p, a, a + 0.05);
          if (u <= 0) return;
          const [x0, y0] = mid(K, q);
          const v = sm ? Math.max(0, u - 0.12) : 0; // 휴대폰에서는 글을 가로지르지 않게 꼬리만
          if (u < 1) line(g, [[lerp(x0, x + tagW(sm) / 2, v), lerp(y0, y, v)], [lerp(x0, x + tagW(sm) / 2, u), lerp(y0, y, u)]], { color: alpha(HUE[q[0]], 0.5), lw: 1.5, dash: [4, 4] });
          fly.push([q, lerp(x0 - tagW(sm) / 2, x, u), lerp(y0, y, u), HUE[q[0]]]);
        };
        let kth = 0;
        R.L.forEach((ptrs, i) => {
          const y = L.rows[i];
          dot(g, L.ox + 5, y, 5, p >= OUT[i][0] ? C.fg : C.off);
          text(g, `시간 ${ptrs[0][2]}`, L.ox + 15, y + 0.5, { size: L.ls, color: alpha(C.fg2, on), weight: 600 });
          const tx = L.lines[i][0].x;
          ptrs.forEach((q, j) => place(q, tx + j * (tagW(sm) + 6), y + (sm ? 19 : 23), kth++));
          const [a, b] = OUT[i];
          if (p < a) text(g, p > TAG[0] + 0.1 ? '아직 글 없이 주소만' : '', tx, y + 0.5, { size: L.ls, color: C.mute });
          L.lines[i].forEach((c, k) => {
            const s = a + ((b - a) * k * 0.6) / L.lines[i].length;
            const u = step(p, s, s + (b - a) * 0.4);
            if (u <= 0) return;
            const [x0, y0] = mid(K, cellOf(c.v));
            text(g, c.v.w, lerp(x0, c.x, u), lerp(y0, y + 0.5, u), { size: L.fs, weight: 600, color: hue(c.v), halo: u < 1 ? 4 : 0 });
          });
        });
        // 4) 관계도: 주체 → 대상, 없으면 ∅
        head('관계도', L.gy, '이을지 말지만 참 · 거짓으로 판단');
        const pw = (s) => widthOf(g, s, { size: L.fs, weight: 700 }) + (sm ? 16 : 22);
        const ph = sm ? 24 : 28;
        const right = L.ox + (sm ? W - 24 : 342);
        R.G.forEach(([a, b], i) => {
          const y = L.gy + (sm ? 30 : 40) + i * (sm ? 54 : 68);
          const u = step(p, GR[0] + i * 0.03, GR[0] + i * 0.03 + 0.03);
          const na = R.at(a).find(isPerson).w;
          const nb = b ? R.at(b).find(isPerson).w : '대상 없음 ∅';
          const wa = Math.max(tagW(sm), pw(na));
          const wb = Math.max(tagW(sm), pw(nb));
          const node = (x, w, s, col, dash) => {
            box(g, x, y - ph / 2, w, ph, { r: ph / 2, fill: alpha(col, u > 0.5 && !dash ? 0.16 : 0.04), stroke: alpha(col, dash ? 0.6 : 0.3 + 0.6 * u), dash: dash ? [4, 4] : null });
            if (u > 0) text(g, s, x + w / 2, y + 0.5, { size: dash ? L.ls : L.fs, weight: dash ? 600 : 700, color: alpha(dash ? C.mute : col, u), align: 'center' });
          };
          if (rs <= 0) return;
          const e = step(p, TAG[0] + 0.1, TAG[1]);
          node(L.ox, wa, na, HUE[a[0]]);
          if (e > 0) {
            node(right - wb, wb, nb, b ? HUE[b[0]] : C.mute, !b);
            arrow(g, L.ox + wa + 6, y, lerp(L.ox + wa + 16, right - wb - 6, e), y, { color: b ? C.fg2 : C.mute, lw: 1.6, dash: b ? null : [4, 4] });
          }
          if (u > 0) text(g, R.acts[i], (L.ox + wa + right - wb) / 2, y - (sm ? 10 : 12), { size: L.fs - 1, weight: 600, color: alpha(HUE[a[0]], u), align: 'center', halo: 4 });
          place(a, L.ox + (wa - tagW(sm)) / 2, y + ph / 2 + (sm ? 12 : 13), kth++);
          if (b) place(b, right - wb + (wb - tagW(sm)) / 2, y + ph / 2 + (sm ? 12 : 13), kth++);
        });
        fly.forEach(([q, x, y, col]) => tag(g, q, x, y, col, sm));
        // 5) 확인
        if (sm && st === 4) text(g, `꺼낸 낱말 ${R.used}개 · 새로 쓴 말 ${R.outside}개`, W - 12, 26.5, { size: 11, color: C.green, weight: 600, align: 'right' });
      },
      read(p) {
        const st = stageOf(p);
        const stored = R.V.filter((v) => {
          const [a, b] = FLY[v.e];
          return p >= a + (b - a) * ((v.k * 0.7) / R.sents[v.e].length + 0.3);
        }).length;
        const out = R.V.filter((v) => {
          const [a, b] = OUT[v.e];
          return p >= a + ((b - a) * v.k * 0.6) / R.sents[v.e].length + (b - a) * 0.4;
        }).length;
        return [
          ['지금 단계', `${st + 1}. ${STAGE[st]}`],
          ['칸에 넣은 낱말', `${stored} / ${R.V.length}개`],
          ['꺼내 놓은 낱말', `${out} / ${R.V.length}개`],
          ['새로 쓴 낱말', `${R.outside}개`],
        ];
      },
    };
  },
};
