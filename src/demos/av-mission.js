// 자율주행 경진대회 미션 A: 라이다 통로 여유로 차선을 고르고(Algorithm 3) → 미션 상태 기계 → 캐스케이드 조향(Algorithm 1) → 자전거 모형.
// public/code/av-competition/av_missions.py를 옮긴 폐루프를 브라우저에서 다시 돌린다. 난수가 섞인 합성 센서 측정값(차선 측정 잡음 ·
// 통로 여유 · 신호 라벨)만 원본이 만든 것을 받고(scripts/demos/av_competition.py → data/av-mission.json), 결과가 원본 주행과
// 같은지는 scripts/demos/check.mjs가 확인한다. 그림의 라이다 점은 같은 자세에서 잡음 없이 다시 쏜 것이다.
import D from './data/av-mission.json';
import { C, alpha, arrow, box, clamp, dot, lerp, line, text, widthOf } from './kit.js';

const RAD = Math.PI / 180;
// 원본의 상수 그대로 (mm, s, rad)
export const LANE_W = 850;
export const CAR_L = 1050;
export const CAR_W = 580;
export const WB = 700;
export const R_OH = 200;
export const F_OH = CAR_L - R_OH;
export const LIDAR_X = 750;
export const D_MAX = 30 * RAD;
export const DT = 0.1;
const V0 = 400;
const TAU_V = 0.25;
export const ODO_ERR = 0.02;
const K_E = 1 / 1000;
const K_H = 4 * K_E * V0;
const PSI_MAX = 20 * RAD;
export const P_C = 128;
export const P_SPAN = 60;
export const P_DB = 2;
const P_RATE = 12;
const L_MAX = 6000;
const HOME = 0;
const Y_LANE = [0, LANE_W];
const X_START = -F_OH - 50;
const X1 = 1200;
const X_SL = 20000;
const CW_D = 1000;
const X_LIGHT = X_SL + CW_D / 2;
const CAM_X = 600;
const M_LAT = 100;
const D_TRIG = 2400;
const D_RET = 2500;
const D_SAFE = 500;
const D_STOP = 1600;
const D_GO = 3000;
const T_REFEREE = 3;
const VOTE_N = 5;
const VOTE_M = 4;

// ── 조향 · 서보 · 운동 모형 (Algorithm 1, 식 1 ~ 3) — av-parking도 같이 쓴다 ──
export function steerLaw(e, psi, v) {
  const psiD = -Math.sign(v) * clamp(Math.atan(K_E * e), -PSI_MAX, PSI_MAX);
  return clamp(Math.atan((-WB * K_H * (psi - psiD)) / v), -D_MAX, D_MAX);
}
export function servo(p, cmd) {
  const err = P_C + P_SPAN * clamp(cmd / D_MAX, -1, 1) - p;
  if (Math.abs(err) <= P_DB) return p;
  return clamp(p + Math.sign(err) * Math.min(P_RATE, Math.round(Math.abs(err))), 0, 255);
}
export const potToDelta = (p) => ((p - P_C) / P_SPAN) * D_MAX;
export const speedLag = (v, cmd) => v + (cmd - v) * (1 - Math.exp(-DT / TAU_V));
export function bicycle([x, y, th], v, delta) {
  const ds = v * DT;
  const k = Math.tan(delta) / WB;
  if (Math.abs(k) < 1e-12) return [x + ds * Math.cos(th), y + ds * Math.sin(th), th];
  const t2 = th + k * ds;
  return [x + (Math.sin(t2) - Math.sin(th)) / k, y - (Math.cos(t2) - Math.cos(th)) / k, t2];
}
export function missionStep(st, lane, light, z, gone) {
  if (st === 'LANE' || st === 'AVOID') {
    if (light === 'R' && z != null && z <= D_STOP) return 'STOP';
    return lane === HOME ? 'LANE' : 'AVOID';
  }
  if (st === 'STOP') return light === 'G' ? 'GO' : 'STOP';
  if (st === 'GO') return gone >= D_GO ? 'DONE' : 'GO';
  return 'DONE';
}
// 식 (11): ahead[j] = c_j(0), back[j] = c_j(X_b)
export function chooseLane(ahead, back, cur) {
  if (cur !== HOME && back[HOME] >= D_RET) return HOME;
  if (ahead[cur] >= D_TRIG) return cur;
  return back[1 - cur] > ahead[cur] ? 1 - cur : cur;
}
export function vote(hist, prev) {
  const last = hist.slice(-VOTE_N);
  if (last.filter((c) => c === 'G').length >= VOTE_M) return 'G';
  if (last.filter((c) => c === 'R' || c === 'Y').length >= VOTE_M) return 'R';
  return prev;
}
// ── 라이다: 1° 간격 360빔이 사각형 변에 처음 닿는 점 (원본 raycast) ──
export const rect = (cx, cy, th, L, W) => [[1, 1], [1, -1], [-1, -1], [-1, 1]].map(([a, b]) => [cx + ((a * L) / 2) * Math.cos(th) - ((b * W) / 2) * Math.sin(th), cy + ((a * L) / 2) * Math.sin(th) + ((b * W) / 2) * Math.cos(th)]);
export const edges = (polys) => polys.flatMap((q) => q.map((a, i) => [a[0], a[1], q[(i + 1) % 4][0] - a[0], q[(i + 1) % 4][1] - a[1]]));
export function lidar([x, y, th], segs) {
  const ox = x + LIDAR_X * Math.cos(th);
  const oy = y + LIDAR_X * Math.sin(th);
  const hits = [];
  for (let a = 0; a < 360; a++) {
    const dx = Math.cos(th - a * RAD);
    const dy = Math.sin(th - a * RAD);
    let r = Infinity;
    for (const [px, py, ex, ey] of segs) {
      const den = dy * ex - dx * ey;
      if (Math.abs(den) < 1e-12) continue;
      const wx = px - ox;
      const wy = py - oy;
      const t = (ex * wy - ey * wx) / den;
      const s = (dx * wy - dy * wx) / den;
      if (t > 0 && s >= 0 && s <= 1 && t < r) r = t;
    }
    if (r <= L_MAX) hits.push([ox + r * dx, oy + r * dy]);
  }
  return { ox, oy, hits };
}

const dec = (s, off = 0) => Array.from({ length: s.length / 2 }, (_, i) => parseInt(s.slice(i * 2, i * 2 + 2), 36) - off);
function unrun(list, n) {
  const a = new Array(n).fill(Infinity);
  list.forEach(([k, s]) => dec(s).forEach((v, i) => (a[k + i] = v * 10)));
  return a;
}

// 미션 A 한 번: 원본 run_mission_a의 순서 그대로
export function simulate(c) {
  const n = c.n;
  const ny = dec(c.ny, 648);
  const np = dec(c.np, 648);
  const ahead = [unrun(c.c0, n), unrun(c.c1, n)];
  const zs = unrun(c.z, n);
  const flag = new Array(n).fill(0);
  c.side.forEach(([k, f]) => flag.fill(f, k));
  let pose = [X_START, 0, 0];
  let [p, v, cmd, st, lane, light, gone] = [P_C, 0, 0, 'LANE', HOME, null, 0];
  let [tStop, tGreen, tGo, stopGap, changes] = [null, null, null, null, 0];
  const hist = [];
  const F = [];
  const events = [[0, X_START + F_OH, 'LANE']];
  for (let k = 0; k < n; k++) {
    const [x, y, th] = pose;
    const yHat = y + ny[k] / 10;
    const psi = th + (np[k] / 200) * RAD;
    const A = [ahead[0][k], ahead[1][k]];
    const B = A.map((a, j) => ((flag[k] >> j) & 1 ? 0 : a)); // 옆(차 뒤 끝 ~ 라이다)이 막혔으면 0
    const next = chooseLane(A, B, lane);
    if (next !== lane) changes++;
    lane = next;
    const ch = c.lab[1][k - c.lab[0]];
    const lab = !ch || ch === '-' ? null : ch;
    const z = zs[k] < Infinity ? zs[k] : null;
    hist.push(lab);
    light = vote(hist, light);
    const to = missionStep(st, lane, light, z, gone);
    if (to !== st) events.push([k * DT, x + F_OH * Math.cos(th), to]);
    st = to;
    const vCmd = (st === 'LANE' || st === 'AVOID' || st === 'GO') && A[lane] >= D_SAFE ? V0 : 0;
    if (vCmd) cmd = steerLaw(yHat - Y_LANE[lane], psi, vCmd);
    p = servo(p, cmd);
    v = speedLag(v, vCmd);
    const t0 = k * DT;
    F.push({ t: t0, pose, delta: potToDelta(p), v, lane, st, A, side: flag[k], lab, light, z, green: tGreen != null && t0 >= tGreen, votes: st === 'GO' && F[k - 1].st === 'GO' ? F[k - 1].votes : hist.slice(-VOTE_N) }); // 출발한 뒤에는 출발을 정한 5프레임을 그대로 보인다
    pose = bicycle(pose, v, potToDelta(p));
    if (st === 'GO') gone += v * DT * (1 + ODO_ERR);
    const t = t0 + DT;
    if (st === 'STOP' && tStop == null && Math.abs(v) < 1) {
      tStop = t;
      tGreen = t + T_REFEREE;
      stopGap = X_SL - (pose[0] + F_OH * Math.cos(pose[2]));
    }
    if (tGreen != null && tGo == null && t >= tGreen && v > 20) tGo = t;
  }
  F.push({ ...F[n - 1], t: n * DT, pose });
  // 화면에 적는 조향각은 측정 잡음에 숫자가 떨리지 않게 최근 0.5초 평균(계산에는 쓰지 않음)
  F.forEach((f, k) => (f.shown = F.slice(Math.max(0, k - 4), k + 1).reduce((a, x, _, l) => a + x.delta / l.length, 0)));
  return { F, events, stopGap, tGreen, tGo, changes };
}

// ── 그림 ──
const STATES = [
  ['LANE', '차선 주행', C.blue],
  ['AVOID', '장애물 회피', C.orange],
  ['STOP', '정지', C.red],
  ['GO', '출발', C.green],
  ['DONE', '완료', C.fg2],
];
const COL = Object.fromEntries(STATES.map(([k, , c]) => [k, c]));
const KO = Object.fromEntries(STATES.map(([k, n]) => [k, n]));
const m2 = (v) => (v === Infinity ? '비어 있음' : `${(v / 1000).toFixed(2)} m`);
const room = (f, j) => ((f.side >> j) & 1 ? '옆에 장애물' : m2(f.A[j]));
export const steerText = (d) => (Math.abs(d) < 1 * RAD ? '곧게 0°' : `${d > 0 ? '왼쪽' : '오른쪽'} ${Math.abs(d / RAD).toFixed(0)}°`);

export const poly = (g, pts, { fill, stroke, lw = 1.5, dash } = {}) => {
  g.beginPath();
  pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y)));
  g.closePath();
  if (fill) (g.fillStyle = fill), g.fill();
  if (stroke) {
    g.setLineDash(dash || []);
    g.lineJoin = 'round';
    g.lineWidth = lw;
    g.strokeStyle = stroke;
    g.stroke();
    g.setLineDash([]);
  }
};
// 위에서 본 차: M은 세계 좌표(mm) → 화면. 앞바퀴는 조향각만큼 돈다
export function drawCar(g, M, [x, y, th], delta, { color = C.blue, wheels = true } = {}) {
  const at = (a, b) => M(x + a * Math.cos(th) - b * Math.sin(th), y + a * Math.sin(th) + b * Math.cos(th));
  if (wheels)
    for (const [ax, d] of [[0, 0], [WB, delta]])
      for (const s of [-1, 1]) {
        const w = [[95, 34], [95, -34], [-95, -34], [-95, 34]].map(([a, b]) => at(ax + a * Math.cos(d) - b * Math.sin(d), s * 262 + a * Math.sin(d) + b * Math.cos(d)));
        poly(g, w, { fill: d ? C.fg : C.fg2 });
      }
  const W = CAR_W / 2 - (wheels ? 36 : 0);
  poly(g, [at(-R_OH, W), at(F_OH - 130, W), at(F_OH, W - 110), at(F_OH, 110 - W), at(F_OH - 130, -W), at(-R_OH, -W)], { fill: '#16304a', stroke: color, lw: wheels ? 1.8 : 1.2 });
  if (wheels) poly(g, [at(330, W - 60), at(520, W - 90), at(520, 90 - W), at(330, 60 - W)], { fill: alpha(color, 0.35) });
}

const say = (f, y) => {
  const [a0, a1] = f.A;
  if (f.st === 'AVOID') return Math.abs(y - LANE_W) > 90 && !(f.side & 1) ? '앞이 2.4 m보다 가까워 빈 1차선으로 옮깁니다' : '장애물이 차 뒤로 빠질 때까지 1차선을 지킵니다';
  if (f.st === 'STOP') return f.green ? '초록불로 바뀌어 최근 5프레임을 셉니다' : '빨간불이라 정지선 앞에서 기다립니다';
  if (f.st === 'GO') return '초록이 5프레임 중 4번이라 출발합니다';
  if (f.st === 'DONE') return '출발한 뒤 3 m를 달려 횡단보도를 건너고 멈췄습니다';
  if (y > 60) return '옆이 비어 2차선으로 돌아옵니다';
  if (f.light === 'R' && f.z != null) return '빨간불입니다, 신호등까지 1.6 m가 되면 멈춥니다';
  if (a0 < Infinity) return '앞 장애물까지 거리를 재며 다가갑니다';
  if (a1 < Infinity || f.side & 2) return '1차선 장애물은 차선을 지켜 옆으로 지납니다';
  return '2차선 가운데를 따라 달립니다';
};

export default {
  ratio: 2.42,
  ratioSm: 0.76,
  seconds: 25,
  still: 0.19,
  choices: [{ key: 'c', label: '장애물 2 · 3', options: Object.keys(D.cases).map((k) => [k, `${k.replace('-', ' · ')} m`]) }],
  create({ c = '7-14' } = {}) {
    const K = D.cases[c];
    const { F } = simulate(K);
    const N = F.length - 1;
    const cars = [[X1, LANE_W], [K.x2, 0], [K.x3, LANE_W]].map(([x, y]) => rect(x, y, 0, CAR_L, CAR_W));
    const mids = [[X1, LANE_W], [K.x2, 0], [K.x3, LANE_W]];
    const segs = edges(cars);
    const at = (p) => {
      const u = clamp(p) * N;
      const k = Math.min(N - 1, Math.floor(u));
      const a = F[k].pose;
      const b = F[k + 1].pose;
      return { f: F[p >= 1 ? N : k], k, pose: a.map((v, i) => lerp(v, b[i], u - k)) };
    };
    const X_A = -1600;
    const X_B = 23400;

    // 길 · 정지선 · 횡단보도 · 신호등 (M: 세계 → 화면, up: 휴대폰은 앞이 위쪽)
    function road(g, M, x0, x1, px, f, small) {
      const yR = -LANE_W / 2;
      const yL = LANE_W * 1.5;
      poly(g, [M(x0, yR), M(x1, yR), M(x1, yL), M(x0, yL)], { fill: '#111a27' });
      for (const y of [yR, yL]) line(g, [M(x0, y), M(x1, y)], { color: alpha(C.fg2, 0.55), lw: small ? 1 : 2, cap: 'butt' });
      const gap = small ? 1000 : 500;
      for (let x = Math.ceil(x0 / gap) * gap; x < Math.min(x1, X_SL); x += gap) line(g, [M(x, LANE_W / 2), M(Math.min(x1, x + gap * 0.5), LANE_W / 2)], { color: alpha(C.fg2, 0.4), lw: small ? 1 : 2, cap: 'butt' });
      if (x1 > X_SL) {
        line(g, [M(X_SL - 60, yR), M(X_SL - 60, yL)], { color: C.fg, lw: Math.max(2, 90 * px), cap: 'butt' });
        for (let y = yR + 90; y < yL - 60; y += 190) poly(g, [M(X_SL + 130, y), M(X_SL + CW_D - 60, y), M(X_SL + CW_D - 60, y + 95), M(X_SL + 130, y + 95)], { fill: alpha(C.fg2, 0.38) });
      }
    }

    function draw(g, { w: W, h: H, sm, p }) {
      const { f, k, pose } = at(p);
      const [x, y] = pose;
      const size = sm ? 11 : 12;
      const col = COL[f.st];
      // 큰 그림: 차를 따라가는 화면
      const V = sm ? { x: 56, y: 44, w: 150, h: H - 70, s: 0.082 } : { x: 14, y: 80, w: W - 28, h: 232, s: 0.112 };
      const X0 = x - (sm ? 1250 : 1500);
      const span = (sm ? V.h : V.w) / V.s;
      const mid = LANE_W / 2;
      const M = sm ? (X, Y) => [V.x + V.w / 2 - (Y - mid) * V.s, V.y + V.h - (X - X0) * V.s] : (X, Y) => [V.x + (X - X0) * V.s, V.y + V.h / 2 - (Y - mid) * V.s];

      // 지금 하는 일
      if (sm) text(g, say(f, y), 14, 24, { size: 13, color: C.fg, weight: 700, max: W - 28 });
      else {
        text(g, say(f, y), 16, 62, { size: 15, color: C.fg, weight: 700 });
        // 상태 기계
        let sx = 16;
        STATES.forEach(([key, name, c1], i) => {
          const on = key === f.st;
          const w1 = widthOf(g, key, { size: 12, weight: 700, mono: true });
          const w2 = widthOf(g, name, { size: 12, weight: on ? 700 : 500 });
          const bw = w1 + w2 + 28;
          box(g, sx, 14, bw, 28, { r: 14, fill: on ? alpha(c1, 0.2) : C.panel, stroke: on ? c1 : C.line, lw: on ? 1.8 : 1 });
          text(g, key, sx + 11, 28.5, { size: 12, weight: 700, mono: true, color: on ? c1 : C.mute });
          text(g, name, sx + 17 + w1, 28.5, { size: 12, weight: on ? 700 : 500, color: on ? C.fg : C.mute });
          sx += bw;
          if (i < 4) {
            if (!i) {
              arrow(g, sx + 4, 25, sx + 22, 25, { color: C.mute, lw: 1.2, head: 5 });
              arrow(g, sx + 22, 32, sx + 4, 32, { color: C.mute, lw: 1.2, head: 5 });
            } else arrow(g, sx + 4, 28, sx + 22, 28, { color: C.mute, lw: 1.2, head: 5 });
            sx += 26;
          }
        });
      }
      gauge(g, sm ? { x: V.x + V.w + 16, y: H - 60, w: W - V.x - V.w - 30 } : { x: W - 236, y: 32, w: 220 }, f.shown, size, sm);

      g.save();
      g.beginPath();
      g.roundRect(V.x, V.y, V.w, V.h, 8);
      g.clip();
      g.fillStyle = '#0c131e';
      g.fillRect(V.x, V.y, V.w, V.h);
      road(g, M, X0 - 100, X0 + span + 100, V.s, f);
      // 차선 통로 여유: 라이다 앞에서 가장 가까운 장애물까지
      const L = lidar(pose, segs);
      const near = X0 + span;
      Y_LANE.forEach((yl, j) => {
        const c1 = f.A[j];
        const cur = j === f.lane;
        const hw = CAR_W / 2 + M_LAT;
        const end = L.ox + Math.min(c1, L_MAX);
        const tone = cur ? (c1 < D_TRIG ? C.orange : C.blue) : C.fg2;
        poly(g, [M(L.ox, yl - hw), M(end, yl - hw), M(end, yl + hw), M(L.ox, yl + hw)], { fill: alpha(tone, cur ? 0.15 : 0.06) });
        if (cur) line(g, [M(L.ox + 100, yl), M(c1 < Infinity ? end : near + 200, yl)], { color: alpha(tone, 0.65), lw: 1.5, dash: [7, 6] });
        if (c1 < Infinity && !((f.side >> j) & 1)) line(g, [M(end, yl - hw), M(end, yl + hw)], { color: tone, lw: 3, cap: 'butt' });
      });
      // 회피 판단 거리
      if (f.st === 'LANE' && f.A[0] < Infinity && y < 60) {
        line(g, [M(L.ox + D_TRIG, -LANE_W / 2), M(L.ox + D_TRIG, LANE_W / 2)], { color: C.orange, lw: 1.5, dash: [4, 4] });
      }
      // 장애물과 라이다 점
      cars.forEach((q, i) => {
        if (mids[i][0] < X0 - 800 || mids[i][0] > near + 800) return;
        poly(g, q.map(([a, b]) => M(a, b)), { fill: '#2a3444', stroke: C.mute, lw: 1.2 });
        const [tx, ty] = M(...mids[i]);
        text(g, `장애물 ${i + 1}`, tx, ty, { size, color: C.fg, weight: 600, align: 'center' });
      });
      const [lx, ly] = M(L.ox, L.oy);
      g.beginPath();
      L.hits.forEach(([a, b], i) => i % 3 === 0 && (g.moveTo(lx, ly), g.lineTo(...M(a, b))));
      g.strokeStyle = alpha(C.blue, 0.13);
      g.lineWidth = 1;
      g.stroke();
      g.fillStyle = C.blue;
      L.hits.forEach(([a, b]) => {
        const [u, v] = M(a, b);
        g.fillRect(u - 1.3, v - 1.3, 2.6, 2.6);
      });
      // 신호등과 카메라가 본 값
      if (near > X_LIGHT - 900) {
        const [qx, qy] = M(X_LIGHT, mid);
        if (f.lab || f.st === 'STOP') {
          const [cx, cy] = M(x + CAM_X * Math.cos(pose[2]), y + CAM_X * Math.sin(pose[2]));
          line(g, [[cx, cy], [qx, qy]], { color: alpha(f.lab === 'G' ? C.green : C.red, 0.55), lw: 1.5, dash: [3, 5] });
        }
        const [bw, bh] = sm ? [66, 24] : [26, 74];
        box(g, qx - bw / 2, qy - bh / 2, bw, bh, { r: 7, fill: '#05080d', stroke: C.fg2, lw: 1.4 });
        const on = f.green ? 2 : 0;
        [C.red, C.orange, C.green].forEach((c1, i) => dot(g, qx + (sm ? (i - 1) * 20 : 0), qy + (sm ? 0 : (i - 1) * 22), 7.5, i === on ? c1 : alpha(c1, 0.16)));
      }
      drawCar(g, M, pose, f.shown);
      dot(g, lx, ly, 3, C.fg);
      // 여유 거리 숫자
      Y_LANE.forEach((yl, j) => {
        const c1 = f.A[j];
        const cur = j === f.lane;
        const tone = cur ? (c1 < D_TRIG ? C.orange : C.blue) : C.fg2;
        if (c1 < 6000 && c1 > (sm ? 380 : 700)) {
          const back = sm ? 260 : 120;
          const seen = L.ox + c1 < near - 60;
          if (!seen) return;
          const [tx, ty] = M(L.ox + c1 - back, yl);
          text(g, `${cur && !sm ? '앞 여유 ' : ''}${m2(c1)}`, tx, sm ? ty + 4 : ty - (cur ? 13 : 0), { size: size + 1, color: tone, weight: 700, align: sm ? 'center' : 'right', halo: 4 });
        }
      });
      if (f.st === 'LANE' && f.A[0] < Infinity && y < 60) {
        const [tx, ty] = M(L.ox + D_TRIG, sm ? mid : -LANE_W / 2);
        if (sm) text(g, '회피 2.4 m', tx - 5, ty, { size, color: C.orange, weight: 600, align: 'right', halo: 3 });
        else text(g, '회피 기준 2.4 m', tx - 6, ty - 11, { size, color: C.orange, weight: 600, align: 'right', halo: 3 });
      }
      if (f.A[f.lane] === Infinity && near < X_SL + 600) {
        const [tx, ty] = sm ? M(L.ox + 2300, Y_LANE[f.lane]) : M(L.ox + 3000, Y_LANE[f.lane]);
        text(g, sm ? '비어 있음' : '6 m 안 비어 있음', tx, sm ? ty : ty - 13, { size, color: C.blue, weight: 600, align: 'center', halo: 4 });
      }
      if (!sm) {
        text(g, '1차선', V.x + 10, V.y + 10, { size, color: f.lane === 1 ? C.fg : C.mute, weight: 600 });
        text(g, '2차선(출발 차선)', V.x + 10, V.y + V.h - 9, { size, color: f.lane === 0 ? C.fg : C.mute, weight: 600 });
      }
      // 신호 인식: 최근 5프레임 라벨
      if (f.light && f.st !== 'DONE' && near > X_LIGHT + (sm ? 800 : -900) && x + F_OH < X_LIGHT) {
        const bx = sm ? V.x + V.w / 2 - 62 : V.x + V.w - 186;
        const by = V.y + (sm ? 8 : 26);
        box(g, bx, by, sm ? 124 : 172, sm ? 42 : 48, { r: 8, fill: alpha('#05080d', 0.86), stroke: C.line });
        text(g, f.st === 'GO' ? '출발을 정한 5프레임' : sm ? '최근 5프레임' : `최근 5프레임${f.z ? ` · 추정 ${(f.z / 1000).toFixed(1)} m` : ''}`, bx + 10, by + 13, { size, color: C.fg2 });
        f.votes.forEach((l, i) => {
          const c1 = l === 'G' ? C.green : l ? C.red : C.off;
          box(g, bx + 10 + i * (sm ? 21 : 30), by + (sm ? 23 : 25), sm ? 18 : 26, sm ? 14 : 16, { r: 4, fill: alpha(c1, l ? 0.28 : 1) });
          text(g, l === 'G' ? '초' : l ? '빨' : '없', bx + (sm ? 19 : 23) + i * (sm ? 21 : 30), by + (sm ? 30.5 : 33.5), { size: 11, color: l ? c1 : C.mute, weight: 700, align: 'center' });
        });
      }
      g.restore();
      box(g, V.x, V.y, V.w, V.h, { r: 8, stroke: C.line });

      // 보조 그림: 코스 전체와 지나온 길(색 = 상태)
      const s2 = sm ? (H - 70) / (X_B - X_A) : (W - 28) / (X_B - X_A);
      const R = sm ? { x: 14, y: 44, h: H - 70 } : { x: 14, y: H - 30 };
      const m = sm ? (X, Y) => [R.x + 14 - (Y - mid) * s2, R.y + R.h - (X - X_A) * s2] : (X, Y) => [R.x + (X - X_A) * s2, R.y - 36 - (Y - mid) * s2];
      road(g, m, X_A, X_B, s2, f, true);
      cars.forEach((q) => poly(g, q.map(([a, b]) => m(a, b)), { fill: '#3a475b' }));
      for (let a = 0; a < k; ) {
        let b = a;
        const pts = [];
        while (b <= k && F[b].st === F[a].st) {
          if ((b - a) % 3 === 0) pts.push(m(F[b].pose[0], F[b].pose[1]));
          b++;
        }
        pts.push(m(...(b > k ? pose : F[b].pose)));
        line(g, pts, { color: COL[F[a].st], lw: sm ? 2 : 2.5 });
        a = b;
      }
      dot(g, ...m(X_LIGHT, LANE_W * 0.5), sm ? 3 : 4.5, f.green ? C.green : C.red);
      drawCar(g, m, pose, 0, { color: C.fg, wheels: false });
      if (!sm) {
        for (const v of [0, 5, 10, 15, 20]) text(g, v ? `${v}` : '0 m', m(v * 1000, 0)[0], H - 16, { size, color: C.mute, align: 'center' });
        cars.forEach((_, i) => {
          const [tx, ty] = m(...mids[i]);
          text(g, `${i + 1}`, tx, ty + 0.5, { size, color: C.fg, weight: 700, align: 'center' });
        });
        text(g, '정지선', m(X_SL, 0)[0] - 6, m(0, LANE_W)[1], { size, color: C.fg2, align: 'right', halo: 3 });
        text(g, '코스 전체 · 선은 지나온 길, 색은 그때의 상태', 16, m(0, LANE_W * 1.5)[1] - 11, { size, color: C.mute });
        return;
      }
      // 휴대폰: 오른쪽에 상태 · 여유 · 조향
      text(g, '코스', R.x + 14, H - 14, { size, color: C.mute, align: 'center' });
      text(g, '차 주변', V.x + V.w / 2, H - 14, { size, color: C.mute, align: 'center' });
      const rx = V.x + V.w + 16;
      const rw = W - rx - 14;
      STATES.forEach(([key, name, c1], i) => {
        const on = key === f.st;
        const by = 44 + i * 40;
        box(g, rx, by, rw, 31, { r: 9, fill: on ? alpha(c1, 0.2) : C.panel, stroke: on ? c1 : C.line, lw: on ? 1.6 : 1 });
        text(g, name, rx + rw / 2, by + 16, { size: 12, weight: on ? 700 : 500, color: on ? C.fg : C.mute, align: 'center' });
      });
      [1, 0].forEach((j, i) => {
        const by = 266 + i * 48;
        const cur = j === f.lane;
        text(g, `${j ? 1 : 2}차선 앞 여유`, rx, by, { size: 11, color: C.mute });
        text(g, room(f, j), rx, by + 18, { size: 14, weight: 700, color: cur ? (f.A[j] < D_TRIG ? C.orange : C.blue) : C.fg2 });
      });
    }

    function gauge(g, { x, y, w }, d, size, sm) {
      const cx = x + w / 2;
      text(g, '조향각', x, y - 14 + (sm ? -8 : 0), { size, color: C.mute });
      text(g, steerText(d), x + w, y - 14 + (sm ? -8 : 0), { size: sm ? 11 : 13, color: C.fg, weight: 700, align: 'right' });
      box(g, x, y, w, 8, { r: 4, fill: C.off });
      const e = cx - (d / D_MAX) * (w / 2);
      if (Math.abs(e - cx) > 1) box(g, Math.min(e, cx), y, Math.abs(e - cx), 8, { r: 3, fill: C.blue });
      line(g, [[cx, y - 3], [cx, y + 11]], { color: C.fg2, lw: 1.5, cap: 'butt' });
      dot(g, e, y + 4, 5, C.fg);
      text(g, '왼쪽 30°', x, y + 22, { size, color: C.mute });
      text(g, '오른쪽 30°', x + w, y + 22, { size, color: C.mute, align: 'right' });
    }

    return {
      draw,
      read(p) {
        const { f } = at(p);
        return [
          ['시각 · 상태', `${f.t.toFixed(1)}초 ${KO[f.st]}`],
          ['1차선 앞 여유', room(f, 1)],
          ['2차선 앞 여유', room(f, 0)],
          ['조향각', steerText(f.shown)],
        ];
      },
    };
  },
};
