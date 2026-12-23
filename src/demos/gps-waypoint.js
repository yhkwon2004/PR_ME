// Pixhawk 드론: GPS 웨이포인트 추종 — 남은 거리(haversine) · 목표 방위 · 방위 오차 정리(wrap) · 수용 반경.
// public/code/pixhawk-drone/gps_waypoint.py의 follow_mission을 그대로 옮긴 계산을 브라우저에서 돌린다(합성 임무 · 예시 값).
// 전환 시각 · 궤적이 파이썬과 같은지는 scripts/demos/check.mjs가 확인한다(답: scripts/demos/gps_waypoint.py → data/gps-waypoint.json).
import D from './data/gps-waypoint.json';
import { C, alpha, box, clamp, dot, lerp, line, plot, span, text, widthOf } from './kit.js';

const R_E = 6371000;
const { v: V, dt: DT, k_psi: K_PSI, r_max: R_MAX, r_acc: R_ACC, t_max: T_MAX } = D.cfg;
const rad = (x) => (x * Math.PI) / 180;
const deg = (x) => (x * 180) / Math.PI;
const mod360 = (x) => {
  const y = ((x % 360) + 360) % 360;
  return y === 360 ? 0 : y;
};
// 식 (3): (−180°, 180°]로 — 짧은 쪽 회전
export function wrap180(x) {
  let k = Math.round(x / 360);
  if (Math.abs(x / 360 - Math.trunc(x / 360)) === 0.5) k = 2 * Math.round(x / 720);
  const e = x - 360 * k;
  return e === -180 ? 180 : e;
}
// 식 (1) · (2): 거리와 초기 방위각
export function navTo([a, b], [c, d]) {
  const [p1, l1, p2, l2] = [a, b, c, d].map(rad);
  const h = clamp(Math.sin((p2 - p1) / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin((l2 - l1) / 2) ** 2);
  const y = Math.sin(l2 - l1) * Math.cos(p2);
  const x = Math.cos(p1) * Math.sin(p2) - Math.sin(p1) * Math.cos(p2) * Math.cos(l2 - l1);
  return [2 * R_E * Math.atan2(Math.sqrt(h), Math.sqrt(1 - h)), mod360(deg(Math.atan2(y, x)))];
}
// 식 (5): 방위 psi로 s [m] 전진
export function destination([a, b], psi, s) {
  const [phi, lam, th] = [a, b, psi].map(rad);
  const dl = s / R_E;
  const sp = Math.sin(phi) * Math.cos(dl) + Math.cos(phi) * Math.sin(dl) * Math.cos(th);
  const p2 = Math.asin(clamp(sp, -1, 1));
  return [deg(p2), wrap180(deg(lam + Math.atan2(Math.sin(th) * Math.sin(dl) * Math.cos(phi), Math.cos(dl) - Math.sin(phi) * Math.sin(p2))))];
}
export function follow(wrap = true) {
  let p = D.home;
  let psi = mod360(D.psi0);
  let i = 0;
  const switches = [];
  const tr = []; // [t, φ, λ, ψ, e, r, 목표 번호, d, β]
  const end = (done, t) => ({ done, t_end: t, switches, tr, p_end: p, flown: tr.reduce((s, x, k) => s + navTo([x[1], x[2]], k + 1 < tr.length ? tr[k + 1].slice(1, 3) : p)[0], 0), maxR: tr.reduce((m, x) => Math.max(m, Math.abs(x[5])), 0) });
  const N = Math.round(T_MAX / DT);
  for (let n = 0; n < N; n++) {
    const t = n * DT;
    let [d, beta] = navTo(p, D.mission[i]);
    while (d < R_ACC) {
      switches.push([i + 1, t, d]);
      i++;
      if (i === D.mission.length) return end(true, t);
      [d, beta] = navTo(p, D.mission[i]);
    }
    const e = wrap ? wrap180(beta - psi) : beta - psi;
    const r = Math.min(Math.max(K_PSI * e, -R_MAX), R_MAX);
    tr.push([t, p[0], p[1], psi, e, r, i, d, beta]);
    psi = mod360(psi + r * DT);
    p = destination(p, psi, V * DT);
  }
  return end(false, T_MAX);
}

const M = rad(1) * R_E; // 1° → m (적도 부근)
const sign = (v) => (Math.round(v) ? `${v < 0 ? '−' : '+'}${Math.abs(Math.round(v))}` : '0');
const WP = D.mission.map(([a, b]) => [b * M, a * M]);
const K = WP.length;
const T0 = 0.05;
const T1 = 0.9;
const SLOW = 18; // wrap 없음: 처음 18초는 천천히, 그 뒤는 빠르게

export default {
  ratio: 2.2,
  ratioSm: 0.63,
  seconds: 22,
  still: 0.45,
  choices: [{ key: 'wrap', label: '방위 오차 정리(wrap)', options: [['on', '있음'], ['off', '없음']] }],
  create({ wrap = 'on' } = {}) {
    const on = wrap === 'on';
    const me = follow(on);
    const { tr } = me;
    const N = tr.length;
    const xy = [...tr.map((s) => [s[2] * M, s[1] * M]), [me.p_end[1] * M, me.p_end[0] * M]];
    const dEnd = on ? me.switches[K - 1][2] : navTo(me.p_end, WP[0].map((v) => v / M).reverse())[0];
    const time = (p) => {
      if (on) return me.t_end * span(p, T0, T1);
      return p < 0.6 ? SLOW * span(p, T0, 0.6) : SLOW * (T_MAX / SLOW) ** span(p, 0.6, T1);
    };
    const TOP = on ? 56 : T_MAX;
    const YMAX = on ? 55 : 1250;
    const say = (p, s, t) => {
      if (p <= T0) return ['웨이포인트 5개를 차례로 돕니다', '출발할 때 기수는 서쪽(270°), 첫 목표 W1은 북쪽입니다'];
      if (on) {
        if (p >= T1) return ['5개를 모두 지나 임무를 마쳤습니다', `${me.t_end.toFixed(1)}초 동안 ${me.flown.toFixed(1)} m를 날았습니다`];
        const last = me.switches.filter(([, a]) => a <= t).pop();
        if (last && t - last[1] < 1) return [`W${last[0]} 도착, 다음 목표는 W${last[0] + 1}`, `남은 거리 ${last[2].toFixed(2)} m가 수용 반경 ${R_ACC} m보다 작습니다`];
        if (Math.abs(s[4]) > 12) return [`기수를 W${s[6] + 1} 쪽으로 돌립니다`, `방위 오차 e에 비례해 돌되 1초에 ${R_MAX}°를 넘지 않습니다`];
        return [`W${s[6] + 1} 쪽으로 곧게 갑니다`, `남은 거리가 ${R_ACC} m보다 작아지면 다음으로 넘어갑니다`];
      }
      if (p >= T1) return ['300초가 지나도 W1에 못 갔습니다', `W1까지 ${dEnd.toFixed(1)} m가 남았습니다`];
      if (t < 1.6) return ['오차를 −270°로 보고 먼 쪽으로 돕니다', '정리했다면 +90°, 오른쪽으로 90°만 돌면 됩니다'];
      if (p < 0.6) return ['W1을 등진 채 좌우로 흔들립니다', '방위가 0°와 360°를 넘나들어 도는 쪽이 뒤집힙니다'];
      return ['W1에서 계속 멀어집니다', '여기부터는 300초까지 빠르게 보여 줍니다'];
    };
    const left = (p, s) => (p >= T1 ? dEnd : s[7]);
    const at = (t) => {
      const f = Math.min(N, t / DT);
      const n = Math.min(N - 1, Math.floor(f + 1e-9));
      const u = clamp(f - n);
      const s = tr[n];
      const psi1 = n + 1 < N ? tr[n + 1][3] : s[3];
      return { n, s, pos: [0, 1].map((k) => lerp(xy[n][k], xy[n + 1][k], u)), psi: mod360(s[3] + wrap180(psi1 - s[3]) * u) };
    };
    return {
      draw(g, { w: W, h: H, sm, p }) {
        const size = sm ? 11 : 12;
        const pad = sm ? 10 : 14;
        const t = time(p);
        const { n, s, pos, psi } = at(t);
        const done = on && p >= T1;
        const cur = done ? K : s[6];
        const trailC = on ? C.green : C.red;
        // 1) 위에서 본 임무
        const vw = sm ? W - pad * 2 : Math.round(W * 0.53);
        const vh = sm ? Math.round(H * 0.45) : H - pad * 2;
        const edge = sm ? 46 : 80; // W1 위 · 드론 아래로 남기는 자리(px)
        const k = (vh - edge * 2) / (50 - Math.min(0, pos[1]));
        const y1 = 50 + edge / k;
        const y0 = y1 - vh / k;
        const cx = 25;
        const X = (x) => pad + vw / 2 + (x - cx) * k;
        const Y = (y) => pad + (y1 - y) * k;
        box(g, pad, pad, vw, vh, { r: 10, fill: C.panel });
        g.save();
        g.beginPath();
        g.roundRect(pad, pad, vw, vh, 10);
        g.clip();
        for (const u of [10, 50, 250]) {
          const a = clamp((u * k - 14) / 26) * (u === 10 ? 0.06 : 0.09);
          if (a <= 0) continue;
          const c = `rgba(232,237,244,${a.toFixed(3)})`;
          const hw = vw / 2 / k;
          for (let x = Math.ceil((cx - hw) / u) * u; x <= cx + hw; x += u) line(g, [[X(x), pad], [X(x), pad + vh]], { color: c, lw: 1, cap: 'butt' });
          for (let y = Math.ceil(y0 / u) * u; y <= y1; y += u) line(g, [[pad, Y(y)], [pad + vw, Y(y)]], { color: c, lw: 1, cap: 'butt' });
        }
        line(g, [[0, 0], ...WP].map(([x, y]) => [X(x), Y(y)]), { color: alpha(C.blue, 0.75), lw: 1.8, dash: [6, 6], cap: 'butt' });
        const near = k > 2;
        WP.forEach(([x, y], i) => {
          const col = i < cur ? C.green : i === cur ? C.orange : C.mute;
          const r = R_ACC * k;
          if (near || i === cur) {
            g.beginPath();
            g.arc(X(x), Y(y), Math.max(r, 5), 0, 7);
            g.fillStyle = alpha(col, i === cur ? 0.2 : 0.1);
            g.fill();
            g.lineWidth = i === cur ? 2 : 1.2;
            g.strokeStyle = col;
            g.setLineDash([4, 4]);
            g.stroke();
            g.setLineDash([]);
          }
          dot(g, X(x), Y(y), near ? 4 : 2.5, col);
          if (!near && i) return;
          const [dx, dy, al] = near ? [[-1, -1, 'right'], [1, -1, 'left'], [1, 1, 'left'], [1, 0, 'left'], [-1, 1, 'right']][i].map((v, j) => (sm && j === 1 ? 0 : v)) : [1, 0, 'left'];
          const off = near ? r * (dy ? 0.8 : 1) : 6;
          const name = `W${i + 1}`;
          text(g, i < cur ? `${name} 통과` : i === cur ? `${name} 목표` : i === K - 1 ? `${name}(출발점)` : name, X(x) + dx * (off + 4), Y(y) + dy * (off + 6), { size: size + 1, color: col, weight: i === cur ? 700 : 600, align: al, halo: 4 });
        });
        if (!done) {
          // 목표까지의 직선 = 남은 거리와 목표 방위
          const w = WP[cur];
          line(g, [[X(pos[0]), Y(pos[1])], [X(w[0]), Y(w[1])]], { color: C.orange, lw: 1.8, dash: [3, 5] });
          const L = Math.hypot(w[0] - pos[0], w[1] - pos[1]);
          if (L * k > (sm ? 60 : 84)) {
            const nx = (w[1] - pos[1]) / L;
            const ny = (w[0] - pos[0]) / L;
            const at1 = on ? 0.45 : 0.62;
            const mx = X(lerp(pos[0], w[0], at1));
            const my = Y(lerp(pos[1], w[1], at1));
            // 임무 안쪽 대신 바깥쪽 · 오른쪽에 적는다
            text(g, `${left(p, s).toFixed(1)} m`, mx + Math.abs(nx) * 12, my + (Math.abs(ny) > 0.7 ? 16 : 0), { size: size + 1, color: C.orange, weight: 700, align: Math.abs(nx) > 0.5 ? 'left' : 'center', halo: 4 });
          }
        }
        line(g, [...xy.slice(0, n + 1), pos].map(([x, y]) => [X(x), Y(y)]), { color: trailC, lw: near ? 3 : 2.2 });
        drone(g, X(pos[0]), Y(pos[1]), psi, sm ? 8 : 11);
        // 북쪽 · 축척
        const nx = pad + vw - (sm ? 18 : 24);
        text(g, 'N', nx, pad + (sm ? 13 : 20), { size: size + 1, color: C.fg2, weight: 700, align: 'center' });
        line(g, [[nx, pad + (sm ? 34 : 50)], [nx, pad + (sm ? 22 : 32)]], { color: C.fg2, lw: 1.5 });
        line(g, [[nx - 4, pad + (sm ? 26 : 37)], [nx, pad + (sm ? 21 : 31)], [nx + 4, pad + (sm ? 26 : 37)]], { color: C.fg2, lw: 1.5 });
        const unit = [10, 50, 250].find((u) => u * k > 28) || 250;
        const bx = pad + vw - 14;
        const by = pad + vh - 14;
        line(g, [[bx - unit * k, by - 4], [bx - unit * k, by], [bx, by], [bx, by - 4]], { color: C.fg2, lw: 1.5 });
        text(g, `${unit} m`, bx - (unit * k) / 2, by - 11, { size, color: C.fg2, align: 'center', halo: 3 });
        const lx = pad + 14;
        const ly = pad + vh - 14;
        [[C.blue, '계획한 길', [5, 4]], [trailC, '날아간 길']].reduce((a, [col, name, dash]) => {
          line(g, [[a, ly], [a + 16, ly]], { color: col, lw: 2.5, dash, cap: 'butt' });
          text(g, name, a + 21, ly, { size, color: C.fg2, halo: 3 });
          return a + 21 + widthOf(g, name, { size }) + 14;
        }, lx);
        g.restore();
        box(g, pad, pad, vw, vh, { r: 10, stroke: C.line });
        // 2) 지금 하는 일
        const x0 = sm ? pad : pad + vw + 30;
        const pw = W - x0 - (sm ? pad : 22);
        const [head, sub] = say(p, s, t);
        const ty = sm ? pad + vh + 22 : 46;
        text(g, head, x0, ty, { size: sm ? 14 : 18, color: C.fg, weight: 700, max: pw });
        text(g, sub, x0, ty + (sm ? 20 : 29), { size: sm ? 11.5 : 13, color: C.fg2, max: pw });
        // 3) 나침반: 기수 → 목표 방위, 그 사이가 오차 e
        const r = sm ? 42 : 60;
        const dx = x0 + r + (sm ? 36 : 34);
        const dy = ty + (sm ? 48 : 64) + r + 6;
        const fast = !on && p >= 0.6;
        const psiD = fast ? 180 : p <= T0 ? D.psi0 : psi;
        const e = done ? 0 : s[4];
        const beta = done ? psi : s[8];
        const eC = on ? C.green : C.red;
        const A = (a) => rad(a - 90);
        g.beginPath();
        g.arc(dx, dy, r, 0, 7);
        g.fillStyle = C.panel;
        g.fill();
        g.lineWidth = 1.2;
        g.strokeStyle = C.line;
        g.stroke();
        for (let a = 0; a < 360; a += 30) line(g, [[dx + Math.cos(A(a)) * r, dy + Math.sin(A(a)) * r], [dx + Math.cos(A(a)) * (r - (a % 90 ? 4 : 7)), dy + Math.sin(A(a)) * (r - (a % 90 ? 4 : 7))]], { color: C.mute, lw: 1.2 });
        [['0°', 0], ['90°', 90], ['180°', 180], ['270°', 270]].forEach(([q, a]) => text(g, q, dx + Math.cos(A(a)) * (r + (a % 180 ? 6 : 10)), dy + Math.sin(A(a)) * (r + 10), { size: sm ? 11 : 12, color: C.mute, align: a === 90 ? 'left' : a === 270 ? 'right' : 'center' }));
        const wedge = (e0, al) => {
          if (Math.abs(e0) < 1) return;
          g.beginPath();
          g.moveTo(dx, dy);
          g.arc(dx, dy, r * 0.62, A(psiD), A(psiD + e0), e0 < 0);
          g.closePath();
          g.fillStyle = alpha(eC, 0.16 * al);
          g.fill();
          g.beginPath();
          g.arc(dx, dy, r * 0.62, A(psiD), A(psiD + e0), e0 < 0);
          g.lineWidth = 3;
          g.strokeStyle = alpha(eC, al);
          g.stroke();
          const a = A(psiD + e0);
          const q = [dx + Math.cos(a) * r * 0.62, dy + Math.sin(a) * r * 0.62];
          const tq = a + (e0 > 0 ? 1 : -1) * (Math.PI / 2 - 0.18);
          if (Math.abs(e0) > 18) tip(g, q[0], q[1], tq, 9, alpha(eC, al));
        };
        if (fast) [180, -180].forEach((x) => wedge(x, 0.6));
        else wedge(e, 1);
        const hand = (a, col, len, lw) => line(g, [[dx, dy], [dx + Math.cos(A(a)) * r * len, dy + Math.sin(A(a)) * r * len]], { color: col, lw });
        hand(fast ? 0 : beta, C.orange, 0.92, 3);
        hand(psiD, C.fg, 0.92, 3);
        dot(g, dx, dy, 4, C.fg);
        const rx = dx + r + (sm ? 38 : 54);
        const rw = x0 + pw - rx;
        const rh = sm ? 24 : 32;
        const rows = [
          ['목표 방위 β', done ? '–' : fast ? '0° / 360°' : `${Math.round(beta)}°`, C.orange],
          ['기수 ψ', fast ? '180° 부근' : `${Math.round(psiD) % 360}°`, C.fg],
          ['방위 오차 e', done ? '–' : fast ? '±180° 부근' : `${sign(e)}°`, eC],
          ['요 각속도 r', done ? '–' : fast ? `±${R_MAX}°/s` : `${sign(s[5])}°/s`, C.fg2],
        ];
        rows.forEach(([name, val, col], i) => {
          const y = dy + (i - 1.5) * rh;
          if (i) line(g, [[rx, y - rh / 2], [rx + rw, y - rh / 2]], { color: C.grid, lw: 1, cap: 'butt' });
          text(g, name, rx, y, { size: size + 1, color: col, weight: 600 });
          text(g, val, rx + rw, y, { size: sm ? 13 : 15, color: C.fg, weight: 700, align: 'right' });
        });
        // 4) 남은 거리
        const gx = x0 + (sm ? (on ? 26 : 34) : 34);
        const gy = dy + r + (sm ? 46 : 66);
        const gh = H - gy - (sm ? 30 : 36);
        const P = plot(g, { x: gx, y: gy, w: x0 + pw - gx - 4, h: gh, x0: 0, x1: TOP, y0: 0, y1: YMAX, yt: on ? [0, 25, 50] : [0, 500, 1000], xt: on ? [0, 20, [40, '40 s']] : [0, 100, 200, [290, '300 s']], title: on ? `목표까지 남은 거리(m) · 점선은 수용 반경 ${R_ACC} m` : 'W1까지 남은 거리(m)', size });
        if (on) line(g, [[P.X(0), P.Y(R_ACC)], [P.X(TOP), P.Y(R_ACC)]], { color: C.orange, lw: 1.5, dash: [4, 4] });
        const m = done ? N - 1 : n;
        let seg = [];
        for (let i = 0; i <= m; i++) {
          if (i && tr[i][6] !== tr[i - 1][6]) {
            line(g, seg, { color: C.blue, lw: 2 });
            seg = [];
          }
          if (on || i % 5 === 0 || i === m) seg.push([P.X(tr[i][0]), P.Y(tr[i][7])]);
        }
        if (seg.length > 1) line(g, seg, { color: on ? C.blue : C.red, lw: 2 });
        me.switches.forEach(([i, a, d]) => {
          if (a > t + 1e-6) return;
          dot(g, P.X(a), P.Y(d), 3.5, C.green);
          text(g, `W${i}`, P.X(a) + 5, P.Y(d) - (sm ? 10 : 12), { size, color: C.green, weight: 700, halo: 3 });
        });
        if (!done) dot(g, P.X(Math.min(t, tr[m][0])), P.Y(tr[m][7]), 3.5, C.fg);
      },
      read(p) {
        const t = time(p);
        const { s } = at(t);
        const done = on && p >= T1;
        const got = me.switches.filter(([, a]) => a <= t + 1e-6).length;
        return [
          ['시각', `${t.toFixed(1)}초`],
          ['지금 목표', done ? '임무 완료' : `W${s[6] + 1}`],
          ['남은 거리 d', `${left(p, s).toFixed(1)} m`],
          ['지나간 웨이포인트', `${got} / ${K}`],
        ];
      },
    };
  },
};
function tip(g, x, y, a, r, col) {
  g.beginPath();
  g.moveTo(x + Math.cos(a) * 2, y + Math.sin(a) * 2);
  g.lineTo(x - Math.cos(a - 0.5) * r, y - Math.sin(a - 0.5) * r);
  g.lineTo(x - Math.cos(a + 0.5) * r, y - Math.sin(a + 0.5) * r);
  g.closePath();
  g.fillStyle = col;
  g.fill();
}
// 위에서 본 쿼드콥터: 날개 넷과 기수(앞쪽 삼각형)
function drone(g, x, y, psi, r) {
  const a = rad(psi - 90);
  const at = (b, d) => [x + Math.cos(a + b) * d, y + Math.sin(a + b) * d];
  dot(g, x, y, r * 1.75, alpha(C.bg, 0.7));
  [0.8, 2.34].forEach((b) => line(g, [at(b, r * 1.1), at(b + Math.PI, r * 1.1)], { color: C.fg, lw: 2.5 }));
  [0.8, 2.34, 3.94, 5.48].forEach((b) => dot(g, ...at(b, r * 1.1), r * 0.42, C.bg, C.fg));
  g.beginPath();
  [at(0, r * 2.1), at(0.45, r * 1.15), at(-0.45, r * 1.15)].forEach(([u, v], i) => (i ? g.lineTo(u, v) : g.moveTo(u, v)));
  g.closePath();
  g.fillStyle = C.fg;
  g.fill();
  dot(g, x, y, r * 0.38, C.fg);
}
