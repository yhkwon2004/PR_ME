#!/usr/bin/env python3
"""ROS 2 Nav2 자율주행 — 점유 격자 지도 · 전역 경로 계획 · Pure Pursuit 추종.

포트폴리오 TECH NOTES(ros2-nav2)에 적힌 흐름 — LiDAR로 만든 2D 점유 격자
지도(map.pgm) → 장애물과 거리를 두게 하는 비용지도 → 전역 경로 → 경로 추종
(스터디에서 정리한 Pure Pursuit, k = 1/R = 2·sin α / l_d) — 을 Python 3 +
NumPy로 다시 구현한 코드입니다. 포트폴리오를 위해 새로 쓴 구현이며, 프로젝트
에서 실행한 ROS 2 Humble · Nav2(nav2_bringup) 패키지의 코드가 아닙니다.

    python3 -I nav_grid.py          # 데모 (같은 폴더의 실제 map.pgm 사용)
    python3 -I test_nav_grid.py     # 단위 테스트

처리 흐름 (식 번호는 포트폴리오 페이지의 번호)
    map.pgm ─ 254 / 205 / 0 분류 → m(x) ∈ {free, unknown, occupied}  식 (1)
    m(x) ─ 통행 불가 집합 B까지 거리 d(x) → 팽창 비용 c(x)     식 (2) · (3)
    c(x) ─ 8-이웃 A* (octile 휴리스틱) → 전역 경로 P            식 (4) · (5)
    P ─ Pure Pursuit (전방 주시점 · 곡률 k) → 궤적 · 횡방향 오차 식 (6) ~ (8)

자료에 있는 것: map.pgm 자체(P5 352×296, 값 254 · 205 · 0 세 가지), 비용지도가
로봇이 장애물과 거리를 두게 한다는 점, Pure Pursuit 곡률 식 k = 2·sin α / l_d.
자료에 없는 것: 지도 해상도(map.yaml 없음), Nav2가 쓴 전역 플래너 · 지역
컨트롤러 플러그인과 파라미터. 그래서 모든 거리는 미터가 아니라 셀 단위이고,
A*는 실제 지도 위에서 전역 경로 계획의 원리를 재현한 것입니다.
예시 값(코드를 돌리려고 고른 값): 지수 감쇠 꼴의 비용 식과 팽창 반경 r_ins ·
r_inf, 감쇠율 γ, 가중치 η, 미확인 셀도 통행 불가 집합 B에 넣는 선택, 8-이웃 ·
모서리 자르기 금지 · 간선 비용 식, 시작 · 목표 셀, 전방 주시 거리 l_d, 속도 v,
적분 간격 Δt, 도달 판정 ε, 탐색 창 n_w, 최대 주기 N_max, 운동 모델(unicycle).
Pure Pursuit 주행은 이 코드 안의 합성 시뮬레이션입니다. 난수를 쓰지 않으므로
결과는 항상 같습니다.
"""
import heapq
import math
import os

import numpy as np

# ── 상수 ────────────────────────────────────────────────────────────────
HERE = os.path.dirname(os.path.abspath(__file__))
MAP_PATH = os.path.join(HERE, "map.pgm")   # 프로젝트에서 저장한 실제 지도

# PGM 픽셀 값 (TECH NOTES: 254 빈 공간 · 205 미확인 · 0 장애물)
PGM_FREE, PGM_UNKNOWN, PGM_OCC = 254, 205, 0
# 격자 라벨 — nav_msgs/OccupancyGrid의 0 · −1 · 100 관례를 따름
FREE, UNKNOWN, OCC = 0, -1, 100

R_INS = 3.0          # inscribed 반경 r_ins [셀] — 이 안은 통행 불가 (예시 값)
R_INF = 8.0          # 팽창 반경 r_inf [셀] — 비용 띠의 바깥 끝 (예시 값)
GAMMA = 0.5          # 비용 감쇠율 γ [1/셀] (예시 값)
ETA = 10.0           # 비용 띠 가중치 η (예시 값)

START = (40, 30)     # 시작 셀 S (행, 열) — 왼쪽 위 방 (예시)
GOAL = (215, 322)    # 목표 셀 G (행, 열) — 오른쪽 아래 방 (예시)

L_D = 6.0            # 전방 주시 거리 l_d [셀] (예시 값)
L_D_SWEEP = (3.0, 6.0, 12.0)   # 비교용 l_d 값들 (예시 값)
V = 0.5              # 전진 속도 v [셀/step] (예시 값)
DT = 1.0             # 적분 간격 Δt [step] (예시 값)
EPS_GOAL = 1.0       # 목표 도달 판정 ε [셀] (예시 값)
SEARCH = 20          # 진행 지수 탐색 창 n_w [경로 점 개수] (예시 값)
MAX_STEPS = 20000    # 최대 주기 N_max [step] (예시 값)

INF = math.inf
SQRT2 = math.sqrt(2.0)
# 8-이웃 이동 (Δi, Δj, 길이)
MOVES = ((-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
         (-1, -1, SQRT2), (-1, 1, SQRT2), (1, -1, SQRT2), (1, 1, SQRT2))


# ── Algorithm 1 · 점유 격자 지도 읽기와 장애물 팽창 ─────────────────────
def read_pgm(path):
    """PGM 파일을 읽어 (H, W) uint8 배열로 돌려준다."""
    with open(path, "rb") as f:
        return parse_pgm(f.read())


def parse_pgm(data):
    """바이너리 PGM(P5, maxval ≤ 255) 바이트열 → (H, W) uint8 배열."""
    fields, pos = [], 0
    while len(fields) < 4:                     # magic, W, H, maxval
        if pos >= len(data):
            raise ValueError("PGM 헤더가 끝나기 전에 파일이 끝남")
        ch = data[pos:pos + 1]
        if ch.isspace():
            pos += 1
        elif ch == b"#":                       # 주석은 줄 끝까지 무시
            pos = data.find(b"\n", pos)
            pos = len(data) if pos < 0 else pos + 1
        else:
            end = pos
            while end < len(data) and not data[end:end + 1].isspace():
                end += 1
            fields.append(data[pos:end])
            pos = end
    magic, (w, h, maxval) = fields[0], map(int, fields[1:])
    if magic != b"P5" or not 0 < maxval < 256:
        raise ValueError("P5 · 8비트 PGM만 지원")
    if w <= 0 or h <= 0:
        raise ValueError(f"잘못된 지도 크기: {w}×{h}")
    pos += 1                                   # 헤더 뒤 공백 한 글자
    raster = np.frombuffer(data, np.uint8, count=w * h, offset=pos)
    return raster.reshape(h, w).copy()


def classify(img):
    """식 (1): 254 → FREE, 205 → UNKNOWN, 0 → OCC. 다른 값은 오류."""
    known = np.isin(img, (PGM_FREE, PGM_UNKNOWN, PGM_OCC))
    if not known.all():
        bad = np.unique(img[~known])[:5].tolist()
        raise ValueError(f"3값 지도가 아님: {bad}")
    grid = np.full(img.shape, UNKNOWN, dtype=np.int8)
    grid[img == PGM_FREE] = FREE
    grid[img == PGM_OCC] = OCC
    return grid


# [region:costmap]
def obstacle_distance(grid, r_max):
    """식 (2): B(free가 아닌 셀)까지 거리 d(x). r_max 밖은 ∞."""
    h, w = grid.shape
    k = int(math.floor(r_max))
    blocked = np.pad(grid != FREE, k)          # B; 패딩(지도 밖)은 제외
    d = np.full((h, w), INF)
    for di in range(-k, k + 1):                # 반경 r_max 원판의 오프셋 δ
        for dj in range(-k, k + 1):
            rho = math.hypot(di, dj)
            if rho <= r_max:                   # hit[x] = (x + δ ∈ B)
                hit = blocked[k + di:k + di + h, k + dj:k + dj + w]
                d[hit & (rho < d)] = rho       # d(x) ← min(d(x), |δ|)
    return d


def build_costmap(grid, r_ins=R_INS, r_inf=R_INF, gamma=GAMMA, eta=ETA):
    """식 (3): 셀 비용 c(x) ≥ 1, 통행 불가 셀은 ∞. 반환 (c, d)."""
    d = obstacle_distance(grid, r_inf)
    cost = np.ones(grid.shape)
    band = (d > r_ins) & (d <= r_inf)          # B를 감싼 비용 띠
    cost[band] += eta * np.exp(-gamma * (d[band] - r_ins))
    # B 자신(d = 0)과 로봇 반경 안(inscribed, d ≤ r_ins)은 통행 불가
    cost[d <= r_ins] = INF
    return cost, d
# [end:costmap]


# ── Algorithm 2 · 전역 경로 계획 (A*) ────────────────────────────────────
def octile(a, b):
    """식 (4)의 h: 장애물이 없을 때 8-이웃 격자의 최단 길이."""
    di, dj = abs(a[0] - b[0]), abs(a[1] - b[1])
    return max(di, dj) + (SQRT2 - 1.0) * min(di, dj)


def neighbors(c, shape, u):
    """셀 u(평탄 인덱스)의 통행 가능 8-이웃 v와 간선 비용 (식 5).

    대각 이동은 옆 두 셀이 모두 통행 가능할 때만 허용한다(모서리 자르기
    금지). c는 비용 격자를 평탄화한 파이썬 리스트.
    """
    hh, ww = shape
    ui, uj = divmod(u, ww)
    for di, dj, step in MOVES:
        vi, vj = ui + di, uj + dj
        if not (0 <= vi < hh and 0 <= vj < ww):
            continue
        v = vi * ww + vj
        if c[v] == INF:
            continue
        if di and dj and INF in (c[ui * ww + vj], c[vi * ww + uj]):
            continue
        yield v, step * (c[u] + c[v]) / 2.0    # |u − v| · (c(u) + c(v)) / 2


def backtrack(parent, u, width):
    """부모 포인터 π를 거꾸로 따라 S → u 셀 경로를 만든다."""
    path = []
    while u is not None:
        path.append(divmod(u, width))
        u = parent[u]
    return path[::-1]


# [region:astar]
def astar(cost, start, goal, h_weight=1.0):
    """식 (4)·(5): 8-이웃 A*. 반환 (셀 경로, g(G), 확장 수).

    h_weight = 0이면 Dijkstra와 같다(최적성 검증용).
    """
    ww = cost.shape[1]
    c = cost.ravel().tolist()                  # 원소 접근은 리스트가 빠름
    s, t = start[0] * ww + start[1], goal[0] * ww + goal[1]
    if c[s] == INF or c[t] == INF:
        raise ValueError("시작 또는 목표 셀이 통행 불가")
    g, parent, closed = {s: 0.0}, {s: None}, set()
    heap, tick = [(h_weight * octile(start, goal), 0, s)], 0
    while heap:
        _, _, u = heapq.heappop(heap)          # f = g + h 가 가장 작은 u
        if u in closed:
            continue                           # 낡은 항목 (lazy deletion)
        closed.add(u)
        if u == t:
            return backtrack(parent, u, ww), g[u], len(closed)
        for v, w_uv in neighbors(c, cost.shape, u):
            if v not in closed and g[u] + w_uv < g.get(v, INF):
                g[v], parent[v], tick = g[u] + w_uv, u, tick + 1
                f = g[v] + h_weight * octile(divmod(v, ww), goal)
                heapq.heappush(heap, (f, tick, v))
    return None, INF, len(closed)              # 도달 불가
# [end:astar]


def path_length(points):
    """연속 점 사이 유클리드 거리의 합 [셀]."""
    p = np.asarray(points, dtype=float)
    if len(p) < 2:
        return 0.0
    return float(np.hypot(*np.diff(p, axis=0).T).sum())


# ── Algorithm 3 · Pure Pursuit 경로 추종 (합성 시뮬레이션) ──────────────
def cells_to_xy(path, height):
    """(행, 열) 셀 → 연속 좌표 (x, y) = (열, H − 1 − 행).

    ROS map 프레임처럼 왼쪽 아래가 원점이고 y가 위쪽이다. 단위는 셀
    (지도 해상도는 자료에 없음).
    """
    rc = np.asarray(path, dtype=float)
    return np.column_stack([rc[:, 1], height - 1 - rc[:, 0]])


def xy_to_cell(p, shape):
    """연속 좌표 (x, y) → 그 점이 들어 있는 (행, 열) 셀. 지도 밖이면 None."""
    i, j = int(round(shape[0] - 1 - p[1])), int(round(p[0]))
    return (i, j) if 0 <= i < shape[0] and 0 <= j < shape[1] else None


def dist_to_polyline(p, P):
    """점 p에서 꺾은선 P까지 최단 거리 = 횡방향 오차.

    P는 점 M개(선분 M − 1개)이고, 이웃한 두 점은 서로 달라야 한다.
    """
    a, b = P[:-1], P[1:]
    ab = b - a
    lam = np.einsum("ij,ij->i", p - a, ab) / np.einsum("ij,ij->i", ab, ab)
    foot = a + np.clip(lam, 0.0, 1.0)[:, None] * ab
    return float(np.min(np.hypot(*(foot - p).T)))


# [region:pursuit]
def lookahead_point(P, p, s, l_d):
    """s 뒤 |q − p| = l_d인 경로 위 첫 점 q (교점이 없으면 최근접점)."""
    for a, b in zip(P[s:-1], P[s + 1:]):
        if np.hypot(*(b - p)) >= l_d:          # 선분 ab가 원을 빠져나감
            d, f = b - a, a - p                # |f + λd|² = l_d² 의 큰 근
            dd, fd = d @ d, f @ d
            disc = max(fd * fd - dd * (f @ f - l_d**2), 0.0)  # < 0: 교점 없음
            lam = min(max((-fd + math.sqrt(disc)) / dd, 0.0), 1.0)
            return a + lam * d
    return P[-1]                               # 끝 구간: 목표점 자체


def pursuit_step(state, P, s, l_d=L_D, v=V, dt=DT):
    """한 주기: 전방 주시점 → α → 곡률 k → unicycle 적분. 반환 (상태, k)."""
    x, y, th = state
    p = np.array([x, y])
    q = lookahead_point(P, p, s, l_d)
    alpha = math.atan2(q[1] - y, q[0] - x) - th            # 식 (6)
    alpha = math.atan2(math.sin(alpha), math.cos(alpha))   # (−π, π]로
    l_q = max(float(np.hypot(*(q - p))), 1e-9)  # |q − p|, 보통 = l_d
    k = 2.0 * math.sin(alpha) / l_q                         # 식 (7)
    omega = v * k                              # unicycle: ω = v·k
    th_mid = th + 0.5 * omega * dt             # 중점 방향으로 적분 (식 8)
    x, y = x + v * dt * math.cos(th_mid), y + v * dt * math.sin(th_mid)
    return (x, y, th + omega * dt), k
# [end:pursuit]


def simulate_pursuit(P, cost=None, l_d=L_D, v=V, dt=DT, eps=EPS_GOAL,
                     n_w=SEARCH, max_steps=MAX_STEPS):
    """경로 P(연속 좌표)를 Pure Pursuit로 따라간 궤적과 지표를 돌려준다.

    로봇은 P의 첫 점에서 첫 선분 방향을 보고 출발한다. cost(비용 격자)를
    주면 궤적이 통행 불가 셀(c = ∞)이나 지도 밖에 있던 step 수도 센다.
    """
    P = np.asarray(P, dtype=float)
    P = P[np.r_[True, np.any(np.diff(P, axis=0) != 0.0, axis=1)]]  # 중복 점 제거
    if len(P) > 1:
        dx, dy = P[1] - P[0]
        th0 = math.atan2(dy, dx)
    else:
        th0 = 0.0                              # 점 하나: 출발점이 곧 목표
    state = (P[0, 0], P[0, 1], th0)
    s, traj, errs, curv, blocked = 0, [state], [], [], 0
    reached = False
    for _ in range(max_steps):
        p = np.array(state[:2])
        if np.hypot(*(P[-1] - p)) < eps:
            reached = True
            break
        # 진행 지수: 창 안에서 가장 가까운 경로 점 (뒤로는 가지 않음)
        win = P[s:s + n_w]
        s += int(np.argmin(np.hypot(*(win - p).T)))
        state, k = pursuit_step(state, P, s, l_d, v, dt)
        traj.append(state)
        curv.append(k)
        errs.append(dist_to_polyline(np.array(state[:2]), P))
        if cost is not None:
            cell = xy_to_cell(state, cost.shape)
            blocked += cell is None or not math.isfinite(cost[cell])
    return {
        "reached": reached,
        "steps": len(traj) - 1,
        "final_dist": float(np.hypot(*(P[-1] - np.array(traj[-1][:2])))),
        "traj": np.array(traj),
        "max_cte": max(errs) if errs else 0.0,
        "mean_cte": float(np.mean(errs)) if errs else 0.0,
        "max_abs_k": max(map(abs, curv)) if curv else 0.0,
        "blocked_steps": blocked,
    }


def min_clearance(points_xy, d):
    """궤적 점들이 지난 셀의 d(x) 최솟값 — B까지의 최소 여유 [셀].

    지도 밖에 나간 점은 여유 0으로 센다.
    """
    cells = (xy_to_cell(p, d.shape) for p in points_xy)
    return float(min(0.0 if c is None else d[c] for c in cells))


# ── 데모 ────────────────────────────────────────────────────────────────
def run_demo():
    """실제 map.pgm으로 세 알고리즘을 차례로 실행하고 결과를 모은다."""
    img = read_pgm(MAP_PATH)
    grid = classify(img)
    cost, d = build_costmap(grid)
    path, g_cost, n_astar = astar(cost, START, GOAL)
    if path is None:
        raise RuntimeError(f"{START} → {GOAL}: 도달할 수 없음")
    _, g_dij, n_dij = astar(cost, START, GOAL, h_weight=0.0)  # Dijkstra
    P = cells_to_xy(path, grid.shape[0])
    sweep = {l_d: simulate_pursuit(P, cost, l_d=l_d) for l_d in L_D_SWEEP}
    return dict(img=img, grid=grid, cost=cost, d=d, path=path,
                g_cost=g_cost, n_astar=n_astar, g_dij=g_dij, n_dij=n_dij,
                P=P, sweep=sweep)


def main():
    """데모 결과를 '=== 구간 ===' 형식으로 출력한다(페이지의 실행 결과)."""
    out = run_demo()
    img, grid, cost, d = out["img"], out["grid"], out["cost"], out["d"]
    h, w = img.shape

    print("=== map ===")
    print(f"실제 map.pgm · P5 {w}×{h} · 단위 셀 (해상도 미상)")
    counts = {}
    for name, val, lab in (("free", PGM_FREE, FREE),
                           ("unknown", PGM_UNKNOWN, UNKNOWN),
                           ("occupied", PGM_OCC, OCC)):
        counts[name] = int(np.sum(grid == lab))
        pct = 100.0 * counts[name] / img.size
        print(f"{name:<8} {val:>3} : {counts[name]:>6,} 셀 ({pct:4.1f}%)")
    print(f"합계 {sum(counts.values()):,} = {w} × {h}")
    print(f"팽창 (예시 값) r_ins = {R_INS:g}, r_inf = {R_INF:g} 셀, "
          f"γ = {GAMMA:g}, η = {ETA:g}")
    free, ok = grid == FREE, np.isfinite(cost)
    band = ok & (cost > 1.0)
    print("free 셀의 비용 c(x) — 식 (3)")
    print(f"{int(np.sum(free & ~ok)):>7,} 셀  d ≤ r_ins → c = ∞ (inscribed)")
    print(f"{int(np.sum(band)):>7,} 셀  r_ins < d ≤ r_inf → 1 < c < 1 + η")
    print(f"{int(np.sum(ok & ~band)):>7,} 셀  d > r_inf → c = 1")

    print("=== astar ===")
    path = out["path"]
    print(f"S = {START} → G = {GOAL} (행, 열) — 예시 셀")
    print("8-이웃 · octile h · 모서리 자르기 금지")
    print(f"경로 {len(path)} 셀 · 길이 {path_length(path):.1f} 셀 "
          f"(직선 {math.dist(START, GOAL):.1f})")
    print(f"비용 g(G) = {out['g_cost']:.2f}")
    print(f"확장 노드: A* {out['n_astar']:,} · Dijkstra {out['n_dij']:,}")
    same = math.isclose(out["g_cost"], out["g_dij"], rel_tol=1e-12)
    print(f"Dijkstra 비용 {out['g_dij']:.2f} → "
          f"{'같음 (최적)' if same else '다름'}")
    d_min = min(d[c] for c in path)
    print(f"경로 셀 최소 d = {d_min:.2f} 셀 "
          f"({'>' if d_min > R_INS else '≤'} r_ins = {R_INS:g})")
    n_bad = sum(not math.isfinite(cost[c]) for c in path)
    print(f"경로 중 통행 불가 셀: {n_bad}")

    print("=== pursuit ===")
    sweep = out["sweep"]
    print("합성 시뮬레이션 · unicycle · 위 A* 경로 추종")
    print(f"v = {V:g} 셀/step, ε = {EPS_GOAL:g} 셀, "
          f"l_d {len(sweep)}값 비교 (예시 값)")
    print(" l_d  steps  goal  max e  mean e  min d  max|k|  2/l_d")
    for l_d, r in sweep.items():
        clear = min_clearance(r["traj"][:, :2], d)
        print(f"{l_d:4g}  {r['steps']:5d}  "
              f"{'yes' if r['reached'] else 'no':<4}  "
              f"{r['max_cte']:5.2f}  {r['mean_cte']:6.2f}  {clear:5.2f}"
              f"  {r['max_abs_k']:6.3f}  {2.0 / l_d:5.3f}")
    print("goal: |p − G| < ε 도달 · e: 횡방향 오차 [셀]")
    print("min d: 궤적이 지난 셀의 B까지 최소 거리 [셀]")
    n_bad = sum(r["blocked_steps"] for r in sweep.values())
    print(f"통행 불가 셀(c = ∞) · 지도 밖: l_d {len(sweep)}값 합계 "
          f"{n_bad} step")


if __name__ == "__main__":
    main()
