// FACTLINE: 사건 블록의 육하원칙 빈 칸 → 시각순 정렬 → 이웃한 두 기록의 모순 점검.
// public/code/factline/fact_checks.py의 missing_info() · timeline() · check_consistency()를 그대로 옮긴 계산이다.
// 사건 E1–E6은 그 코드의 합성 예시(scripts/demos/fact_timeline.py → data/fact-timeline.json)이고,
// 결과가 파이썬과 같은지는 scripts/demos/check.mjs가 확인한다.
import D from './data/fact-timeline.json';
import { C, alpha, box, dot, ease, lerp, line, span, step, text, widthOf } from './kit.js';

const minutes = (s) => {
  if (!s) return null;
  const [y, mo, d, h, m] = s.match(/\d+/g).map(Number);
  return Date.UTC(y, mo - 1, d, h, m) / 60000;
};
export const load = (events) => events.map((e) => ({ ...e, t: minutes(e.when), c: minutes(e.created) }));
// 식 (2) 빈 칸 조건 — 대략 시간 글도 시점으로 친다
const BLANK = {
  when: (e) => e.t == null && !e.approxText,
  where: (e) => !e.location,
  who: (e) => !e.actor,
  action: (e) => !e.action,
  damage: (e) => !e.damage,
  evidence: (e) => !e.evidence.length,
};
export const missingInfo = (E, sixw = D.sixw) => E.flatMap((e) => sixw.filter(([f]) => BLANK[f](e)).map(([f]) => [e.id, f]));
// 식 (5) 정렬 키 (시각, 대략 여부, 적은 시각) — depth는 앞에서 몇 항목까지 견줄지(설명용)
export function timeline(E, depth = 3) {
  const key = (e) => [e.t == null ? 1 : 0, e.t ?? 0, ...[e.approx ? 1 : 0, e.c].slice(0, depth - 1)];
  return [...E].sort((a, b) => {
    const [x, y] = [key(a), key(b)];
    const i = x.findIndex((v, k) => v !== y[k]);
    return i < 0 ? 0 : x[i] - y[i];
  });
}
export function checkConsistency(E, tau = D.window) {
  const S = E.filter((e) => e.t != null).sort((a, b) => a.t - b.t);
  const pairs = S.slice(1).map((b, k) => {
    const a = S[k];
    const gap = b.t - a.t;
    const who = !!a.actor && a.actor === b.actor;
    const where = !!a.location && !!b.location && a.location !== b.location;
    return { a, b, gap, who, where, hit: who && where && gap <= tau }; // 식 (6)
  });
  const conflicts = [
    ...pairs.filter((x) => x.hit).map((x) => ['LOCATION', [x.a.id, x.b.id], x.gap]),
    ...E.filter((e) => !e.actor).map((e) => ['ACTOR', [e.id], null]),
  ];
  return { pairs, conflicts };
}

const SHORT = { when: '언제', where: '어디서', who: '누가', action: '무엇을', damage: '피해', evidence: '증거' };
const SCAN = [0.07, 0.27];
const SORT = [[0.31, 0.4], [0.44, 0.52]];
const PAIR = [[0.56, 0.68], [0.68, 0.75], [0.75, 0.82]];
const WHO = [0.82, 0.9];
const CAP = [
  [0, '행위 하나마다 사건 블록 하나, 적은 순서대로', '적기'],
  [SCAN[0], '육하원칙 여섯 항목에서 빈 칸을 찾습니다', '빈 칸 찾기'],
  [0.3, '시각순으로 놓고, 시각이 없으면 맨 뒤로', '정렬'],
  [0.43, '같은 시각이면 정확한 기록을 대략보다 앞에', '정렬'],
  [0.55, '이웃한 두 기록이 서로 맞는지 견줍니다', '모순 점검'],
  [WHO[0], '누가 했는지 빈 블록도 짚습니다', '모순 점검'],
  [WHO[1], '고치지 않고 확인할 곳만 드러냅니다', '확인할 곳'],
];
const NUM = [1, 2, 3, 3, 4, 4, 5];
const stageOf = (p) => CAP.reduce((k, [a], i) => (p >= a ? i : k), 0);
const FULL = 1080; // 데스크톱 배치에 드는 가장 좁은 폭 — 더 좁은 태블릿에서는 통째로 줄인다
const PHONE = 358; // 휴대폰 배치의 폭 — 다른 폭에서는 통째로 맞춘다
const hm = (t) => `${String(Math.floor((t % 1440) / 60)).padStart(2, '0')}:${String(t % 60).padStart(2, '0')}`;

export default {
  ratio: 2.24,
  ratioSm: 0.575,
  seconds: 25,
  still: 1,
  create() {
    const E = load(D.events);
    const gaps = missingInfo(E);
    const { pairs, conflicts } = checkConsistency(E);
    const pos = [E, timeline(E, 1), timeline(E)].map((o) => E.map((e) => o.indexOf(e)));
    const lanes = ['동료 A', '나', '동료 B', null];
    const day = Math.floor(E[0].t / 1440) * 1440;
    const nPair = (p) => PAIR.filter(([a, b]) => p >= a + (b - a) * 0.55).length;
    function wrap(g, s, w, size) {
      const out = [''];
      for (const x of s.split(' ')) {
        const n = out.at(-1) ? `${out.at(-1)} ${x}` : x;
        if (widthOf(g, n, { size }) > w && out.at(-1)) out.push(x);
        else out[out.length - 1] = n;
      }
      return out;
    }
    return {
      draw(g, { w, h, sm, p }) {
        const z = sm ? w / PHONE : Math.min(1, w / FULL);
        const [W, H] = [w / z, h / z];
        g.scale(z, z);
        const st = stageOf(p);
        const fs = sm ? 11 : 12;
        const sx = sm ? 12 : 20;
        const end = st === 6;
        dot(g, sx + 10, 26, 10, end ? C.green : C.blue);
        text(g, String(NUM[st]), sx + 10, 26.5, { size: 12, color: '#08111c', weight: 700, align: 'center' });
        text(g, CAP[st][1], sx + 28, 26.5, { size: sm ? 14 : 17, color: C.fg, weight: 700 });

        // 지금 견주는 쌍 · 짚은 블록
        const cur = PAIR.findIndex(([a, b]) => p >= a && p < b);
        const hot = new Map();
        pairs.forEach((x, k) => {
          const u = step(p, PAIR[k][0], PAIR[k][0] + 0.02);
          if (k === cur) [x.a, x.b].forEach((e) => hot.set(e, C.blue));
          if (x.hit && p >= lerp(...PAIR[k], 0.55)) [x.a, x.b].forEach((e) => (cur <= k || u) && hot.get(e) !== C.blue && hot.set(e, C.red));
          if (x.hit && k === cur && p >= lerp(...PAIR[k], 0.55)) [x.a, x.b].forEach((e) => hot.set(e, C.red));
        });
        E.forEach((e) => !e.actor && p >= WHO[0] && hot.set(e, C.orange));

        // 1) 사건 블록
        const n = E.length;
        const gap = sm ? 6 : 10;
        const cw = sm ? W - 24 : (W - 40 - gap * (n - 1)) / n;
        const ch = sm ? 44 : 158;
        const y0 = sm ? 50 : 58;
        const m1 = step(p, ...SORT[0]);
        const m2 = step(p, ...SORT[1]);
        const slot = (k) => (sm ? [sx, y0 + k * (ch + gap)] : [sx + k * (cw + gap), y0]);
        const at = E.map((_, i) => {
          const [a, b, c] = [slot(pos[0][i]), slot(pos[1][i]), slot(pos[2][i])];
          const u = m2 > 0 ? m2 : m1;
          const [s, t] = m2 > 0 ? [b, c] : [a, b];
          const dir = sm ? Math.sign(t[1] - s[1]) : Math.sign(t[0] - s[0]);
          const lift = Math.sin(Math.PI * u) * dir;
          return { x: lerp(s[0], t[0], u) + (sm ? lift * 10 : 0), y: lerp(s[1], t[1], u) + (sm ? 0 : lift * -11), z: Math.abs(lift) };
        });
        // 빈 칸 표시 여섯 개(데스크톱 3 × 2): 글자 폭에 맞춰 열을 나눈다
        const mw = D.sixw.map(([f]) => 13 + widthOf(g, SHORT[f], { size: fs, weight: 600 }));
        const col3 = [0, 1, 2].map((k) => Math.max(mw[k], mw[k + 3]));
        const colGap = (cw - 24 - col3[0] - col3[1] - col3[2]) / 2;
        const colX = [0, col3[0] + colGap, col3[0] + col3[1] + colGap * 2];
        const drawOrder = E.map((_, i) => i).sort((a, b) => at[a].z - at[b].z || b - a);
        for (const i of drawOrder) {
          const e = E[i];
          const { x, y } = at[i];
          const h = hot.get(e);
          box(g, x, y, cw, ch, { r: 8, fill: C.panel, stroke: h || C.line, lw: h ? 2 : 1 });
          const time = e.t == null ? '시각 없음' : hm(e.t);
          const sub = e.t == null ? (e.approxText ? `‘${e.approxText}’` : '') : e.approx ? '대략' : '';
          const who = e.actor || '행위자 빈 칸';
          const scan = SCAN[0] + ((SCAN[1] - SCAN[0]) * i) / n;
          const mark = (mx, my, [f], k) => {
            const on = p >= scan + ((SCAN[1] - SCAN[0]) / n / 6) * k;
            const no = BLANK[f](e);
            const s = 9;
            const strong = f === 'who' && no && p >= WHO[0];
            if (!on) box(g, mx, my - s / 2, s, s, { r: 2, fill: C.off });
            else if (no) box(g, mx + 0.75, my - s / 2 + 0.75, s - 1.5, s - 1.5, { r: 2, stroke: C.orange, lw: 1.5 });
            else box(g, mx, my - s / 2, s, s, { r: 2, fill: C.green });
            text(g, SHORT[f], mx + s + 4, my + 0.5, { size: fs, color: on && no ? C.orange : on ? C.fg2 : C.mute, weight: strong ? 700 : on && no ? 600 : 500 });
          };
          if (sm) {
            const ty = y + 14;
            const time = e.t == null ? sub || '시각 없음' : hm(e.t);
            text(g, e.id, x + 10, ty, { size: 12, color: h || C.fg, weight: 700, mono: true });
            text(g, time, x + 32, ty, { size: 12, color: e.t == null ? C.mute : C.fg, weight: 600 });
            const tx = x + 32 + Math.max(36, widthOf(g, time, { size: 12, weight: 600 }) + 6);
            const nx = sub && e.t != null ? tx + widthOf(g, sub, { size: 11 }) + 8 : tx + (e.t == null ? 2 : 0);
            if (sub && e.t != null) text(g, sub, tx, ty, { size: 11, color: C.mute });
            const body = [who, e.location || '장소 빈 칸', e.action].filter(Boolean).join(' · ');
            text(g, body, nx, ty, { size: 12, color: C.fg2, weight: 600, max: x + cw - 8 - nx });
            const ws = D.sixw.map(([f]) => 13 + widthOf(g, SHORT[f], { size: fs }));
            const free = (cw - 20 - ws.reduce((a, b) => a + b)) / 5;
            let mx = x + 10;
            D.sixw.forEach((f, k) => {
              mark(mx, y + 32, f, k);
              mx += ws[k] + free;
            });
          } else {
            text(g, e.id, x + 12, y + 18, { size: 14, color: h || C.fg, weight: 700, mono: true });
            text(g, time, x + 38, y + 18, { size: 14, color: e.t == null ? C.mute : C.fg, weight: 600 });
            if (sub) text(g, sub, x + cw - 10, y + 18, { size: 12, color: C.mute, align: 'right' });
            text(g, `${who} · ${e.location || '장소 빈 칸'}`, x + 12, y + 43, { size: 14, color: C.fg, weight: 700 });
            wrap(g, e.summary, cw - 22, 12).slice(0, 2).forEach((s, k) => text(g, s, x + 12, y + 66 + k * 17, { size: 12, color: C.fg2 }));
            line(g, [[x + 12, y + 101], [x + cw - 12, y + 101]], { color: C.grid, lw: 1 });
            D.sixw.forEach((f, k) => mark(x + 12 + colX[k % 3], y + 118 + Math.floor(k / 3) * 22, f, k));
          }
        }

        // 2) 인물별 시간 띠: 점이 정렬과 함께 놓인다
        const top = sm ? y0 + n * (ch + gap) + 28 : y0 + ch + 54;
        const lx = sm ? 62 : 104;
        const lw = sm ? W - 12 - lx : W * 0.6 - lx;
        const none = sm ? 74 : 128; // '시각 없음' 자리
        const lh = sm ? 26 : (H - top - 40) / 4;
        const X = (t) => lx + ((t - day - 540) / 180) * (lw - none - (sm ? 26 : 34)) + 8;
        const on = lerp(0.35, 1, step(p, 0.29, 0.32));
        if (sm) text(g, '누가 언제', sx, top - 14, { size: 13, color: alpha(C.fg, on), weight: 700 });
        if (sm) text(g, '빈 원은 대략 시각', W - 12, top - 14, { size: 11, color: alpha(C.mute, on), align: 'right' });
        if (!sm) text(g, '누가 언제 어디에', sx, top - 20, { size: 14, color: alpha(C.fg, on), weight: 700 });
        if (!sm) text(g, '2026년 3월 2일 · 합성 예시 · 빈 원은 대략 시각', sx + 112, top - 19.5, { size: 12, color: alpha(C.mute, on) });
        const nx = lx + lw - none;
        box(g, nx, top - 4, none, lh * 4 + 4, { r: 6, fill: alpha(C.fg2, 0.05) });
        lanes.forEach((who, k) => {
          const y = top + lh * (k + 0.5);
          line(g, [[lx, y], [lx + lw, y]], { color: C.line, lw: 1 });
          text(g, who || (sm ? '빈 칸' : '행위자 빈 칸'), lx - (sm ? 8 : 12), y + 0.5, { size: sm ? 11 : 13, color: alpha(who ? C.fg2 : C.orange, on), weight: 600, align: 'right' });
        });
        const by = top + lh * 4 + (sm ? 10 : 16);
        for (let h = 9; h <= 12; h++) {
          const x = X(day + h * 60);
          line(g, [[x, top - 2], [x, top + lh * 4]], { color: C.grid, lw: 1 });
          text(g, sm ? `${h}시` : `${h}:00`, x, by, { size: fs, color: C.mute, align: 'center' });
        }
        text(g, '시각 없음', nx + none / 2, by, { size: fs, color: C.mute, align: 'center' });
        const spot = (e) => {
          const y = top + lh * (lanes.indexOf(e.actor) + 0.5);
          return [e.t == null ? nx + (sm ? 14 : 22) : X(e.t), y];
        };
        // 60분 창
        const hit = pairs.findIndex((x) => x.hit);
        const u0 = step(p, PAIR[hit][0] + 0.015, PAIR[hit][0] + 0.055);
        if (u0 > 0) {
          const [x, y] = spot(pairs[hit].a);
          const x1 = lerp(x, X(pairs[hit].a.t + D.window), u0);
          const col = p >= lerp(...PAIR[hit], 0.55) ? C.red : C.blue;
          box(g, x, y - (sm ? 5 : 6), x1 - x, sm ? 10 : 12, { r: 4, fill: alpha(col, 0.14), stroke: alpha(col, 0.6), dash: [4, 3] });
          if (u0 > 0.9) text(g, `${D.window}분`, x1 + 6, y + 0.5, { size: fs, color: col, weight: 600, halo: 3 });
        }
        if (cur >= 0) line(g, [spot(pairs[cur].a), spot(pairs[cur].b)], { color: hot.get(pairs[cur].a), lw: 2, dash: [5, 4] });
        E.forEach((e, i) => {
          const u = ease(span(p, SORT[0][0] + i * 0.012, SORT[0][0] + i * 0.012 + 0.05));
          if (u <= 0) return;
          const [x, y1] = spot(e);
          const y = lerp(y1 - lh * 0.5, y1, u);
          const col = hot.get(e) || C.blue;
          const s = sm ? e.id : `${e.id} ${e.location || '장소 빈 칸'}`;
          if (e.approx) {
            dot(g, x, y, sm ? 4 : 5, C.bg);
            g.beginPath();
            g.arc(x, y, sm ? 4 : 5, 0, 7);
            g.lineWidth = 2;
            g.strokeStyle = alpha(col, u);
            g.stroke();
          } else dot(g, x, y, sm ? 4.5 : 5.5, alpha(col, u));
          text(g, s, x + (sm ? 1 : 0), y - (sm ? 11 : 16), { size: fs, color: alpha(hot.has(e) ? col : C.fg2, u), weight: 600, align: sm ? 'left' : e.t == null ? 'left' : 'center', halo: 3 });
        });

        // 3) 점검 결과
        const rx = sm ? 12 : W * 0.655;
        const rw = W - rx - sx;
        const ry = sm ? by + 26 : top - 20;
        const on2 = lerp(0.35, 1, step(p, 0.54, 0.57));
        text(g, sm ? `이웃한 두 기록 · 기준 ${D.window}분` : '이웃한 두 기록 비교', rx, ry, { size: sm ? 13 : 14, color: alpha(C.fg, on2), weight: 700 });
        if (!sm) text(g, `같은 사람이 ${D.window}분 안에 다른 장소인가`, rx + 136, ry + 0.5, { size: 12, color: alpha(C.mute, on2) });
        const rh = sm ? 21 : (H - 24 - ry - 22) / 4;
        const row = (k, id, a, b, col, tag, u, active) => {
          const y = ry + (sm ? 20 : 22) + rh * (k + 0.5) - (sm ? 6 : 0);
          if (!sm) box(g, rx, y - rh / 2 + 3, rw, rh - 6, { r: 7, fill: C.panel, stroke: active && u <= 0 ? C.blue : u > 0 && col !== C.green ? alpha(col, 0.8) : C.line });
          const ink = u > 0 || active ? C.fg : C.mute;
          const px = sm ? 0 : 12;
          text(g, id, rx + px, y + 0.5, { size: sm ? 12 : 13, color: ink, weight: 700, mono: true });
          if (u > 0 || active) {
            text(g, a, rx + px + (sm ? 58 : 74), y + 0.5, { size: sm ? 12 : 13, color: C.fg2, weight: 600 });
            text(g, b, rx + px + (sm ? 106 : 132), y + 0.5, { size: sm ? 12 : 13, color: C.fg2 });
          }
          if (u > 0) text(g, tag, rx + rw - px, y + 0.5, { size: sm ? 12 : 13, color: alpha(col, u), weight: 700, align: 'right' });
        };
        const known = p >= CAP[4][0]; // 이웃은 정렬이 끝나야 정해진다
        pairs.forEach((x, k) => {
          const u = step(p, lerp(...PAIR[k], 0.55), lerp(...PAIR[k], 0.75));
          const why = x.who ? (x.where ? '같은 사람, 다른 장소' : '같은 사람, 같은 장소') : '다른 사람';
          row(k, known ? `${x.a.id}–${x.b.id}` : `이웃 ${k + 1}`, `${x.gap}분`, why, x.hit ? C.red : C.green, x.hit ? '확인 필요' : '통과', u, k === cur);
        });
        const blank = E.filter((e) => !e.actor);
        row(3, known ? blank.map((e) => e.id).join(' ') : '행위자', '누가', '행위자 빈 칸', C.orange, '확인 필요', step(p, WHO[0] + 0.03, WHO[0] + 0.05), p >= WHO[0] && p < WHO[1]);
      },
      read(p) {
        const st = stageOf(p);
        const seen = gaps.filter(([id, f]) => {
          const i = E.findIndex((e) => e.id === id);
          const s = (SCAN[1] - SCAN[0]) / E.length;
          return p >= SCAN[0] + s * i + (s / 6) * D.sixw.findIndex(([k]) => k === f);
        }).length;
        const found = pairs.slice(0, nPair(p)).filter((x) => x.hit).length + (p >= WHO[0] + 0.03 ? conflicts.filter(([k]) => k === 'ACTOR').length : 0);
        const order = [...E].sort((a, b) => {
          const o = p >= SORT[1][1] ? pos[2] : p >= SORT[0][1] ? pos[1] : pos[0];
          return o[E.indexOf(a)] - o[E.indexOf(b)];
        });
        return [
          ['지금 단계', `${NUM[st]}. ${CAP[st][2]}`],
          ['빈 칸', `${seen}개`],
          ['블록 순서', order.map((e) => e.id.slice(1)).join(' · ')],
          ['확인할 곳', `${found}곳`],
        ];
      },
    };
  },
};
