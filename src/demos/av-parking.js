// 라이다 수직 주차: 점 간격으로 빈칸 찾기 → 최소 회전 반경만큼 지나치기 → 후진 원호 → 두 면으로 칸 중심선 정렬 → 정차 → 출차.
// public/code/av-competition/av_missions.py의 run_parking(단계 표 PARK_SEQ · 조향 · 추측 항법 · 자전거 모형)을 옮겨 브라우저에서
// 다시 돌린다. 잡음이 섞인 합성 라이다에서 나온 측정값(빈칸 · 줄 앞면 · 칸 자세)만 원본이 만든 것을 받고
// (scripts/demos/av_competition.py → data/av-parking.json), 궤적이 원본과 같은지는 scripts/demos/check.mjs가 확인한다.
import D from './data/av-parking.json';
import { CAR_L, CAR_W, DT, D_MAX, F_OH, LIDAR_X, ODO_ERR, P_C, P_DB, P_SPAN, R_OH, WB, bicycle, drawCar, edges, lidar, poly, potToDelta, rect, servo, speedLag, steerLaw } from './av-mission.js';
import { C, alpha, arrow, box, clamp, dot, lerp, line, plot, text } from './kit.js';

// 원본의 상수 그대로 (mm, s, rad)
const RAD = Math.PI / 180;
const SLOT_W = 950;
const SLOT_D = 1500;
const V_P = 300;
const TAU_V = 0.25;
const R_MIN = WB / Math.tan(D_MAX);
const X_P0 = 3000;
const SLOT_X = [0, 1, 2, 3].map((i) => X_P0 + SLOT_W * (i + 0.5));
const NEED = CAR_W + 2 * 150; // 빈 칸 판정: 차폭 + 여유 150 mm × 2
const N_SLOT = 3;
const X_VIEW = 2500;
const D_BRAKE = V_P * TAU_V;
const PSI_PRE = 4 * RAD;
const D_IN = 250;
const T_HOLD = 3;
const HOLD_MIN = 2;
const M_EXIT = 150;
const D_OUT = 2600;
const X_OUT = SLOT_X[3] + SLOT_W / 2 + 1000;
const SERVO_TOL = ((P_DB + 0.5) / P_SPAN) * D_MAX;
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));

const SEQ = [
  ['SEARCH', 1, 'line', (m) => m.slots.length >= N_SLOT],
  ['PASS', 1, 'line', (m) => m.p[0] >= m.slot + R_MIN - D_BRAKE],
  ['TURN', -1, 'lock', (m) => m.p[2] >= Math.PI / 2 - PSI_PRE],
  ['BACK', -1, 'slot', (m) => m.inside >= D_IN],
  ['HOLD', 0, 'keep', (m) => m.still >= T_HOLD],
  ['PULL', 1, 'line', (m) => m.p[1] - R_OH >= m.row + M_EXIT],
  ['EXIT', 1, 'lock', (m) => m.p[2] <= PSI_PRE],
  ['OUT', 1, 'line', (m) => m.travel >= D_OUT],
];
const mean = (a) => a.reduce((s, v) => s + v, 0) / a.length;

export function simulate(c) {
  const target = SLOT_X[c.slot];
  let pose = [0, c.y_in, 0];
  let [p, v, cmd, t, tStill] = [P_C, 0, 0, 0, null];
  const m = { p: [0, 0, 0], slots: [], widths: [], rows: [], slot: null, row: null, inside: -Infinity, mark: null, s: 0, still: 0, travel: 0, ref: [0, 0, 0] };
  let ph = 0;
  const F = [];
  const log = [[0, 'SEARCH', 0]];
  const rec = {};
  for (let k = 0; ph < SEQ.length || Math.abs(v) >= 1; k++) {
    if (k > 1200) throw new Error('주차 시간 초과');
    const [name, sgn, mode, done] = SEQ[ph] || ['END', 0, 'keep', null];
    let found = null;
    let sp = null;
    if (name === 'SEARCH') {
      found = c.found[k];
      if (found && Math.abs(found[0]) <= 1500) {
        m.slots.push(m.p[0] + LIDAR_X + found[0]);
        m.widths.push(found[1]);
      }
      if (c.near[k] != null) m.rows.push(m.p[1] + c.near[k]);
    }
    if (name === 'BACK') {
      sp = c.sp[k - c.from];
      if (c.both[k - c.from] === '1' && m.mark == null) m.mark = m.s;
      m.inside = m.mark != null ? Math.abs(m.s - m.mark) : -Infinity;
    }
    if (mode === 'lock') cmd = -D_MAX;
    else if (mode === 'line') {
      const [xr, yr, phi] = m.ref;
      cmd = steerLaw(-(m.p[0] - xr) * Math.sin(phi) + (m.p[1] - yr) * Math.cos(phi), wrap(m.p[2] - phi), sgn * V_P);
    } else if (mode === 'slot') {
      const [e, psi] = sp ? [sp[0], sp[1] * RAD] : [-(m.p[0] - m.ref[0]), wrap(m.p[2] - Math.PI / 2)];
      cmd = steerLaw(e, psi, -V_P);
    }
    let vCmd = sgn * V_P;
    if (mode === 'lock' && Math.abs(potToDelta(p) - cmd) > SERVO_TOL) vCmd = 0;
    if (vCmd * v < 0 && Math.abs(v) > 5) vCmd = 0;
    p = servo(p, cmd);
    const delta = potToDelta(p);
    v = speedLag(v, vCmd);
    F.push({ t, pose, delta, v, ph: Math.min(ph, 7), found, sp, still: m.still, width: m.widths.length ? mean(m.widths) : null });
    pose = bicycle(pose, v, delta);
    const vHat = v * (1 + ODO_ERR);
    m.p = bicycle(m.p, vHat, delta);
    m.s += vHat * DT;
    m.travel += Math.abs(vHat) * DT;
    t = (k + 1) * DT;
    if (name === 'HOLD' && Math.abs(v) < 1) {
      tStill ??= t;
      m.still = t - tStill;
    }
    if (done?.(m)) {
      if (name === 'SEARCH') [m.slot, m.row] = [mean(m.slots), mean(m.rows)];
      if (name === 'TURN') rec.lat0 = pose[0] - target;
      if (name === 'HOLD') Object.assign(rec, { lat: pose[0] - target, head: wrap(pose[2] - Math.PI / 2) / RAD, hold: m.still, front: pose[1] + F_OH * Math.sin(pose[2]) });
      ph++;
      Object.assign(m, { travel: 0, mark: null, inside: -Infinity, ref: [m.p[0], m.p[1], Math.round(m.p[2] / (Math.PI / 2)) * (Math.PI / 2)] });
      if (ph < SEQ.length) log.push([t, SEQ[ph][0], k + 1]);
    }
  }
  F.push({ ...F[F.length - 1], t, pose });
  return { F, log, ...rec, width: mean(m.widths), out: pose[0] + WB * Math.cos(pose[2]) >= X_OUT };
}

// ── 그림 ──
const STEPS = [
  ['SEARCH', '빈칸 찾기', '찾기', 4],
  ['PASS', '지나치기', '지나침', 3],
  ['TURN', '후진 원호', '원호', 4],
  ['BACK', '칸 정렬', '정렬', 5],
  ['HOLD', '정차', '정차', 2.6],
  ['PULL', '빼기', '빼기', 1.9],
  ['EXIT', '돌아 나가기', '회전', 2.1],
  ['OUT', '라인 통과', '통과', 2.4],
];
const TOTAL = STEPS.reduce((s, x) => s + x[3], 0);

export default {
  ratio: 2.34,
  ratioSm: 0.665,
  seconds: 25,
  still: 0.6,
  choices: [{ key: 's', label: '빈 칸', options: [['1', '둘째 칸'], ['2', '셋째 칸']] }],
  create({ s = '1' } = {}) {
    const K = D.cases[s];
    const sim = simulate(K);
    const { F, log } = sim;
    const N = F.length - 1;
    const slotX = SLOT_X[K.slot];
    const cars = SLOT_X.flatMap((x, i) => (i === K.slot ? [] : [rect(x, -SLOT_D / 2, Math.PI / 2, CAR_L, CAR_W)]));
    const segs = edges(cars);
    const starts = log.map((l) => l[2]).concat(N);
    // 재생 속도는 단계마다 다르게(중요한 단계를 천천히) — 화면 시각 p → 시뮬레이션 주기
    const cut = STEPS.reduce((a, x) => a.concat(a[a.length - 1] + x[3] / TOTAL), [0]);
    const at = (p) => {
      const q = clamp(p);
      const i = Math.min(7, Math.max(0, cut.findIndex((c) => c > q) - 1 < 0 ? 7 : cut.findIndex((c) => c > q) - 1));
      const u = lerp(starts[i], starts[i + 1], clamp((q - cut[i]) / (cut[i + 1] - cut[i])));
      const k = Math.min(N - 1, starts[i + 1] - 1, Math.floor(u)); // 단계의 끝에서 다음 단계의 첫 칸으로 넘어가지 않게
      const b = F[k + 1].pose;
      return { f: F[q >= 1 ? N : k], k, i, part: clamp((q - cut[i]) / (cut[i + 1] - cut[i])), pose: F[k].pose.map((v, j) => lerp(v, b[j], u - k)) };
    };
    const turn = F[starts[2]].pose;
    const errs = F.slice(starts[3], starts[4]).map((f) => f.sp);
    const real = F.slice(starts[3], starts[4]).map((f) => Math.abs(f.pose[0] - slotX)); // 시뮬레이터만 아는 참값(제어에는 쓰지 않음)
    // 빈칸을 처음 확정한 때까지의 옆 점들(그림용: 같은 자세에서 잡음 없이 다시 쏜 라이다)
    const sideOf = (pose) => {
      const L = lidar(pose, segs);
      return L.hits.map(([x, y]) => [x - L.ox, y - L.oy]).filter(([x, y]) => y < -500 && Math.abs(x) < X_VIEW).map(([x]) => x);
    };
    const last = sideOf(F[starts[1] - 1].pose);
    const lastFound = F[starts[1] - 1].found;

    const say = (f, i, sm) => {
      const w = f.found ? (f.found[1] / 1000).toFixed(2) : '';
      const e = f.sp ? Math.abs(f.sp[0]).toFixed(0) : '';
      return [
        f.found ? (sm ? `점 사이 ${w} m, 0.88 m보다 넓은 빈칸` : `라이다 점 사이가 ${w} m로 0.88 m보다 넓어 빈칸으로 봅니다`) : '옆으로 지나가며 라이다로 점 간격을 잽니다',
        sm ? '회전 반경만큼 지나친 뒤 멈춥니다' : '빈칸 가운데에서 최소 회전 반경 1.21 m만큼 지나친 뒤 멈춥니다',
        Math.abs(f.v) < 5 ? '멈춘 채 조향을 오른쪽 끝까지 돌립니다' : '오른쪽 끝 조향으로 후진해 90° 돕니다',
        sm ? `칸 가운데로 맞춥니다, 횡오차 ${e} mm` : `양옆 차의 안쪽 면으로 칸 가운데를 맞춥니다, 남은 횡오차 ${e} mm`,
        `칸 안에서 ${f.still.toFixed(1)}초째 정차(규정 2초 이상)`,
        '차 뒤 끝이 옆 차 앞면보다 0.15 m 나올 때까지 나갑니다',
        '오른쪽 끝 조향으로 돌아 나갑니다',
        F[N] === f || f.pose[0] + WB > X_OUT ? 'OUT 라인을 지났습니다' : 'OUT 라인으로 곧게 나갑니다',
      ][i];
    };

    function stepper(g, W, i, part, sm) {
      const x0 = sm ? 14 : 16;
      const gap = sm ? 4 : 6;
      const w = (W - x0 * 2 - gap * 7) / 8;
      STEPS.forEach(([key, ko, short], n) => {
        const x = x0 + n * (w + gap);
        const on = n === i;
        box(g, x, 12, w, 5, { r: 2.5, fill: C.off });
        const q = n < i ? 1 : on ? part : 0;
        if (q > 0.02) box(g, x, 12, Math.max(5, w * q), 5, { r: 2.5, fill: on ? C.blue : alpha(C.blue, 0.55) });
        if (sm) text(g, short, x + w / 2, 28, { size: 11, color: on ? C.fg : C.mute, weight: on ? 700 : 500, align: 'center' });
        else {
          text(g, key, x, 31, { size: 12, mono: true, weight: 700, color: on ? C.blue : C.mute });
          text(g, ko, x + key.length * 7.3 + 6, 31, { size: 12, weight: on ? 700 : 500, color: on ? C.fg : C.mute });
        }
      });
    }

    // 보조 1: 오른쪽 점을 앞뒤로 줄 세워 간격 재기 (식 12)
    function gapPanel(g, x, y, w, k, i, pose, sm) {
      const size = sm ? 11 : 12;
      const xs = i ? last : sideOf(pose);
      const fd = i ? lastFound : F[k].found;
      const X = (v) => x + w / 2 + (v / X_VIEW) * (w / 2);
      text(g, sm ? '옆 라이다 점을 앞뒤로 세우기' : '옆 라이다 점을 앞뒤로 세워 간격 재기', x, y, { size: size + 1, color: C.fg, weight: 600 });
      const cy = y + (sm ? 40 : 58);
      if (fd) {
        const a = X(fd[0] - fd[1] / 2);
        const b = X(fd[0] + fd[1] / 2);
        box(g, a, cy - 13, b - a, 26, { r: 3, fill: alpha(C.green, 0.16) });
        arrow(g, (a + b) / 2, cy, a + 2, cy, { color: C.green, lw: 1.6, head: 6 });
        arrow(g, (a + b) / 2, cy, b - 2, cy, { color: C.green, lw: 1.6, head: 6 });
        text(g, `간격 ${((i ? sim.width : fd[1]) / 1000).toFixed(2)} m`, clamp((a + b) / 2, x + 46, x + w - 46), cy - 23, { size: size + 1, color: C.green, weight: 700, align: 'center' });
      } else if (!xs.length) text(g, '아직 옆에 걸린 점이 없습니다', x + w / 2, cy - 18, { size, color: C.mute, align: 'center' });
      line(g, [[x, cy + 14], [x + w, cy + 14]], { color: C.line, lw: 1, cap: 'butt' });
      xs.forEach((v) => dot(g, X(v), cy, 2.4, C.blue));
      text(g, '뒤 2.5 m', x, cy + 27, { size, color: C.mute });
      text(g, '라이다', x + w / 2, cy + 27, { size, color: C.mute, align: 'center' });
      text(g, '앞 2.5 m', x + w, cy + 27, { size, color: C.mute, align: 'right' });
      if (!sm) {
        const n = X(-X_VIEW + NEED) - x;
        line(g, [[x, cy + 51], [x + n, cy + 51]], { color: C.orange, lw: 3, cap: 'butt' });
        text(g, `필요한 간격 0.88 m(차폭 0.58 + 여유 0.30)`, x + n + 8, cy + 51, { size, color: C.fg2 });
      }
    }
    // 보조 2: 후진하는 동안 라이다로 잰 횡오차 (식 14)
    function errPanel(g, x, y, w, h, k, i, sm) {
      const size = sm ? 11 : 12;
      const n = i < 3 ? 0 : i > 3 ? errs.length : k - starts[3] + 1;
      const A = plot(g, { x: x + 30, y: y + 14, w: w - 34, h: h - 14, x0: 0, x1: errs.length - 1, y0: 0, y1: 150, yt: [0, 50, 100, 150], title: '', size });
      text(g, '칸 중심선 횡오차 mm', x, y - 4, { size: size + 1, color: C.fg, weight: 600 });
      const kx = x + w - (sm ? 128 : 136);
      line(g, [[kx, y - 4], [kx + 14, y - 4]], { color: C.blue, lw: 2.4, cap: 'butt' });
      text(g, '라이다로 잼', kx + 19, y - 4, { size, color: C.fg2 });
      line(g, [[kx + (sm ? 85 : 89), y - 4], [kx + (sm ? 102 : 106), y - 4]], { color: C.fg2, lw: 1.6, dash: [4, 3], cap: 'butt' });
      text(g, '참값', x + w, y - 4, { size, color: C.fg2, align: 'right' });
      text(g, '정렬 시작', A.X(0), y + h + (sm ? 10 : 13), { size, color: C.mute });
      text(g, '정차', A.X(errs.length - 1), y + h + (sm ? 10 : 13), { size, color: C.mute, align: 'right' });
      if (!n) return text(g, '칸으로 들어가며 잽니다', x + w / 2 + 10, y + h / 2 + 4, { size, color: C.mute, align: 'center', halo: 3 });
      const pts = errs.slice(0, n).flatMap((e, j) => (e ? [[A.X(j), A.Y(Math.abs(e[0]))]] : []));
      line(g, real.slice(0, n).map((e, j) => [A.X(j), A.Y(e)]), { color: C.fg2, lw: 1.6, dash: [4, 3], cap: 'butt' });
      line(g, pts, { color: C.blue, lw: 2.2 });
      const [ex, ey] = pts[pts.length - 1];
      dot(g, ex, ey, 4, C.fg);
      text(g, `${Math.abs(errs[n - 1][0]).toFixed(0)}`, clamp(ex, x + 44, x + w - 12), ey - 13, { size: size + 1, color: C.fg, weight: 700, align: 'center', halo: 3 });
    }

    return {
      draw(g, { w: W, h: H, sm, p }) {
        const { f, k, i, part, pose } = at(p);
        const [x, y, th] = pose;
        const size = sm ? 11 : 12;
        stepper(g, W, i, part, sm);
        text(g, say(f, i, sm), sm ? 14 : 16, sm ? 50 : 56, { size: sm ? 13 : 15, color: C.fg, weight: 700, max: W - 28 });
        // 큰 그림: 위에서 본 주차장(휴대폰은 차를 따라 옆으로 움직이는 창)
        const V = sm ? { x: 14, y: 64, w: W - 28, h: 250 } : { x: 14, y: 70, w: W - 28, h: H - 84 };
        const sc = sm ? 0.0628 : (W - 28) / 11150;
        const span = V.w / sc;
        const x0 = sm ? clamp(x + 350 - span / 2, -500, 10300 - span) : -650;
        const yT = 2250;
        const M = (X, Y) => [V.x + (X - x0) * sc, V.y + (yT - Y) * sc];
        g.save();
        g.beginPath();
        g.roundRect(V.x, V.y, V.w, V.h, 8);
        g.clip();
        g.fillStyle = '#0c131e';
        g.fillRect(V.x, V.y, V.w, V.h);
        poly(g, [M(-3000, yT + 200), M(14000, yT + 200), M(14000, 0), M(-3000, 0)], { fill: '#111a27' });
        // 칸 4개, 빈칸 강조
        for (let n = 0; n <= 4; n++) line(g, [M(X_P0 + n * SLOT_W, 0), M(X_P0 + n * SLOT_W, -SLOT_D)], { color: alpha(C.fg2, 0.6), lw: 2, cap: 'butt' });
        line(g, [M(X_P0, -SLOT_D), M(X_P0 + 4 * SLOT_W, -SLOT_D)], { color: alpha(C.fg2, 0.6), lw: 2, cap: 'butt' });
        const known = i > 0 || f.found;
        const [ax, ay] = M(slotX - SLOT_W / 2 + 25, -25);
        if (known) box(g, ax, ay, (SLOT_W - 50) * sc, (SLOT_D - 50) * sc, { r: 3, fill: alpha(C.green, 0.1), stroke: alpha(C.green, 0.75), lw: 1.4, dash: [5, 4] });
        cars.forEach((q) => poly(g, q.map(([a, b]) => M(a, b)), { fill: '#2a3444', stroke: C.mute, lw: 1.2 }));
        SLOT_X.forEach((c, n) => n !== K.slot && text(g, '차', ...M(c, -SLOT_D / 2), { size, color: C.fg2, weight: 600, align: 'center' }));
        // OUT 라인
        line(g, [M(X_OUT, yT), M(X_OUT, 60)], { color: C.orange, lw: 2, dash: [7, 6], cap: 'butt' });
        if (M(X_OUT, 0)[0] < V.x + V.w) text(g, 'OUT 라인', M(X_OUT, 0)[0] - 7, V.y + 13, { size, color: C.orange, weight: 600, align: 'right', halo: 3 });
        // 계획한 후진 원호: 반경 R = L / tan(30°)
        if (i >= 1 && i <= 3) {
          const [tx, ty] = i === 1 ? [slotX + R_MIN, K.y_in] : turn;
          const arc = Array.from({ length: 25 }, (_, n) => (n / 24) * (Math.PI / 2)).map((a) => M(tx - R_MIN * Math.sin(a), ty - R_MIN + R_MIN * Math.cos(a)));
          line(g, arc, { color: alpha(C.orange, 0.85), lw: 1.8, dash: [5, 5] });
          const ctr = M(tx, ty - R_MIN);
          if (i === 2) {
            line(g, [ctr, M(x, y)], { color: alpha(C.orange, 0.55), lw: 1.2 });
            dot(g, ...ctr, 3.5, C.orange);
            text(g, sm ? '반경 1.21 m' : '최소 회전 반경 1.21 m', ctr[0], ctr[1] + 15, { size, color: C.orange, weight: 600, align: 'center', halo: 4 });
          }
        }
        // 지나온 길(뒷바퀴 축): 전진 파랑, 후진 주황
        for (let a = 0; a < k; ) {
          const back = F[a].v < -1;
          const pts = [];
          let b = a;
          for (; b <= k && F[b].v < -1 === back; b++) if ((b - a) % 3 === 0) pts.push(M(F[b].pose[0], F[b].pose[1]));
          pts.push(M(...(b > k ? pose : F[b].pose)));
          line(g, pts, { color: alpha(back ? C.orange : C.blue, 0.85), lw: 2.4 });
          a = b;
        }
        // 라이다 빔과 점
        const L = lidar(pose, segs);
        const o = M(L.ox, L.oy);
        g.beginPath();
        L.hits.forEach(([a, b], n) => n % 3 === 0 && (g.moveTo(...o), g.lineTo(...M(a, b))));
        g.strokeStyle = alpha(C.blue, 0.13);
        g.lineWidth = 1;
        g.stroke();
        g.fillStyle = C.blue;
        L.hits.forEach(([a, b]) => {
          const [u, v] = M(a, b);
          g.fillRect(u - 1.3, v - 1.3, 2.6, 2.6);
        });
        // 재고 있는 빈칸 폭
        if (f.found || i === 1) {
          const w2 = (i ? sim.width : f.found[1]) / 2;
          const c = i ? slotX : L.ox + f.found[0];
          const [a, yy] = M(c - w2, 130);
          const [b] = M(c + w2, 130);
          arrow(g, (a + b) / 2, yy, a, yy, { color: C.green, lw: 2, head: 7 });
          arrow(g, (a + b) / 2, yy, b, yy, { color: C.green, lw: 2, head: 7 });
          text(g, `${((2 * w2) / 1000).toFixed(2)} m`, (a + b) / 2, yy - 12, { size: size + 2, color: C.green, weight: 700, align: 'center', halo: 4 });
        }
        // 칸 중심선과 두 면
        if (i === 3 || i === 4) {
          line(g, [M(slotX, 500), M(slotX, -SLOT_D)], { color: C.green, lw: 1.6, dash: [6, 5] });
          for (const sd of [-1, 1]) line(g, [M(slotX + sd * (SLOT_W - CAR_W / 2), -225), M(slotX + sd * (SLOT_W - CAR_W / 2), -1275)], { color: C.blue, lw: 3 });
        }
        drawCar(g, M, pose, f.delta, { color: i === 4 ? C.green : C.blue });
        dot(g, ...o, 3, C.fg);
        if (i === 4) {
          const [u, v] = M(slotX, 260);
          text(g, f.still >= HOLD_MIN ? `정차 ${f.still.toFixed(1)}초, 2초 넘김` : `정차 ${f.still.toFixed(1)}초`, u, v, { size: size + 2, color: f.still >= HOLD_MIN ? C.green : C.fg, weight: 700, align: 'center', halo: 4 });
        }
        if (i === 0 && x < 900) text(g, 'IN 출발', ...M(-R_OH, K.y_in - 480), { size, color: C.mute, halo: 3 });
        if (!sm) text(g, '파란 선은 전진, 주황 선은 후진한 길', V.x + 12, V.y + 14, { size, color: C.mute });
        g.restore();
        box(g, V.x, V.y, V.w, V.h, { r: 8, stroke: C.line });
        if (sm) {
          gapPanel(g, 14, V.y + V.h + 20, W - 28, k, i, pose, sm);
          errPanel(g, 14, H - 102, W - 28, 78, k, i, sm);
          return;
        }
        const top = M(0, 0)[1] + 16;
        gapPanel(g, V.x + 14, top + 8, M(X_P0, 0)[0] - V.x - 38, k, i, pose, sm);
        const ex = M(X_P0 + 4 * SLOT_W, 0)[0] + 20;
        errPanel(g, ex, top + 12, V.x + V.w - 16 - ex, V.y + V.h - top - 40, k, i, sm);
      },
      read(p) {
        const { f, i, k } = at(p);
        const e = i === 3 ? errs[Math.min(errs.length - 1, k - starts[3])] : i > 3 ? errs[errs.length - 1] : null;
        return [
          ['시각 · 단계', `${f.t.toFixed(1)}초 ${STEPS[i][1]}`],
          ['빈칸 폭', f.width ? `${(f.width / 1000).toFixed(2)} m` : '재는 중'],
          ['횡오차(라이다로 잼)', e ? `${Math.abs(e[0]).toFixed(0)} mm` : '–'],
          ['정차 시간', i < 4 ? '–' : `${(i > 4 ? sim.hold : f.still).toFixed(1)}초`],
        ];
      },
    };
  },
};
