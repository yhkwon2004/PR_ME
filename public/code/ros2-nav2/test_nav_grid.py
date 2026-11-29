#!/usr/bin/env python3
"""nav_grid.py 단위 테스트 — 외부 라이브러리 없이 plain assert로 확인합니다.

    python3 -I test_nav_grid.py     # 모두 통과하면 마지막 줄에 ok

확인하는 성질
  · 실제 map.pgm: P5 352×296, 254 / 205 / 0 = 60,643 / 39,478 / 4,071 셀
  · PGM 파서: 헤더 주석 처리, P5 이외 형식 · 잘못된 크기 · 3값 밖의 픽셀은 오류
  · 거리 d(x): 무차별 대입으로 구한 유클리드 거리와 정확히 같음
  · 비용 c(x): c = ∞ ⇔ d ≤ r_ins, 그 밖에서 1 ≤ c < 1 + η이고 d에 대해 단조
    감소, 실제 지도의 free 셀이 세 비용 구간으로 빠짐없이 나뉨
  · A*: octile h가 모든 간선에서 consistent, 무작위 격자에서 Dijkstra와 같은
    최적 비용, 경로의 인접성 · 통행 가능성 · 모서리 자르기 금지, 빈 격자에서
    비용 = octile 거리, 도달 불가 처리
  · Pure Pursuit: 전방 주시점이 원 위에 있음(교점이 없으면 최근접점), 곡률 원의
    기하(R = l_d / 2 sin α), 직선 경로 무오차 추종, 점 하나 · 중복 점 · 지도 밖
    처리, 실제 지도 경로에서 도달 · 통행 불가 셀 진입 없음
  · 데모: 결정적(두 번 실행해도 같은 결과)
"""
import math
import os
import sys

import numpy as np

# -I(격리 모드)에서는 스크립트 폴더가 sys.path에 없으므로 직접 넣는다.
# 공개 폴더에 __pycache__를 남기지 않도록 바이트코드는 쓰지 않는다.
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nav_grid as m  # noqa: E402

_DEMO = m.run_demo()   # 실제 지도 데모는 한 번만 돌려 여러 테스트가 공유


def raises(exc, fn, *args):
    try:
        fn(*args)
    except exc:
        return True
    return False


def random_grid(rng, h, w, p_occ):
    """무작위 장애물 격자 (테스트용 합성 데이터)."""
    grid = np.full((h, w), m.FREE, dtype=np.int8)
    grid[rng.random((h, w)) < p_occ] = m.OCC
    return grid


def brute_distance(grid, r_max):
    """정의 그대로: 모든 B 셀까지 거리의 최솟값, r_max 밖은 ∞."""
    blocked = np.argwhere(grid != m.FREE)
    d = np.full(grid.shape, math.inf)
    for i in range(grid.shape[0]):
        for j in range(grid.shape[1]):
            if len(blocked):
                best = float(np.min(np.hypot(*(blocked - (i, j)).T)))
                d[i, j] = best if best <= r_max else math.inf
    return d


# ── Algorithm 1 ─────────────────────────────────────────────────────────
def test_real_map_counts():
    img = m.read_pgm(m.MAP_PATH)
    assert img.shape == (296, 352), img.shape
    grid = m.classify(img)
    assert int(np.sum(grid == m.FREE)) == 60643
    assert int(np.sum(grid == m.UNKNOWN)) == 39478
    assert int(np.sum(grid == m.OCC)) == 4071
    assert 60643 + 39478 + 4071 == img.size   # 세 분류가 격자를 분할


def test_pgm_header_comments_and_errors():
    raster = bytes([254, 205, 0, 0, 254, 205])
    header = "P5\n# 주석 (UTF-8)\n3 2\n# 또 주석\n255\n".encode()
    data = header + raster
    img = m.parse_pgm(data)
    assert img.shape == (2, 3)
    assert img.tolist() == [[254, 205, 0], [0, 254, 205]]
    assert raises(ValueError, m.parse_pgm, b"P2\n3 2\n255\n" + raster)
    assert raises(ValueError, m.parse_pgm, b"P5\n3 2\n")       # 헤더 미완
    assert raises(ValueError, m.parse_pgm, b"P5 3 2 255\n" + raster[:4])
    assert raises(ValueError, m.parse_pgm, b"P5 0 2 255\n" + raster)
    assert raises(ValueError, m.parse_pgm, b"P5 -3 2 255\n" + raster)
    assert raises(ValueError, m.classify, np.array([[254, 128]], np.uint8))


def test_distance_matches_brute_force():
    rng = np.random.default_rng(0)
    for p_occ in (0.02, 0.1):
        grid = random_grid(rng, 24, 31, p_occ)
        grid[rng.random(grid.shape) < 0.03] = m.UNKNOWN   # B에 미확인 포함
        got = m.obstacle_distance(grid, 5.5)
        want = brute_distance(grid, 5.5)
        assert np.array_equal(np.isinf(got), np.isinf(want))
        fin = np.isfinite(want)
        assert np.allclose(got[fin], want[fin], atol=1e-12)


def test_distance_single_obstacle():
    grid = np.full((21, 21), m.FREE, dtype=np.int8)
    grid[10, 10] = m.OCC
    d = m.obstacle_distance(grid, 8.0)
    assert d[10, 10] == 0.0
    assert math.isclose(d[13, 14], 5.0)        # (3, 4, 5) 삼각형
    assert d[10, 18] == 8.0 and math.isinf(d[10, 19])


def test_costmap_properties():
    rng = np.random.default_rng(1)
    grid = random_grid(rng, 40, 40, 0.03)
    grid[:3, :] = m.UNKNOWN
    cost, d = m.build_costmap(grid, r_ins=2.0, r_inf=6.0, gamma=0.5, eta=10.0)
    assert np.array_equal(np.isinf(cost), d <= 2.0)   # ∞ ⇔ d ≤ r_ins
    assert np.all(np.isinf(cost[grid != m.FREE]))     # B는 항상 통행 불가
    fin = np.isfinite(cost)
    assert np.all((cost[fin] >= 1.0) & (cost[fin] < 11.0))   # [1, 1 + η)
    assert np.all(cost[fin & (d > 6.0)] == 1.0)
    c_sorted = cost[fin][np.argsort(d[fin], kind="stable")]
    assert np.all(np.diff(c_sorted) <= 0.0)            # d↑ → c↓ (단조)


def test_real_map_free_cells_split_into_three_cost_bands():
    grid, cost, d = _DEMO["grid"], _DEMO["cost"], _DEMO["d"]
    free = grid == m.FREE
    inscribed = free & np.isinf(cost)
    band = free & np.isfinite(cost) & (cost > 1.0)
    flat = free & (cost == 1.0)
    assert not (inscribed & band).any() and not (band & flat).any()
    assert int(inscribed.sum() + band.sum() + flat.sum()) == 60643
    assert np.all(d[inscribed] <= m.R_INS)
    assert np.all((d[band] > m.R_INS) & (d[band] <= m.R_INF))
    assert np.all(np.isinf(d[flat]))                  # d > r_inf → ∞로 둠


# ── Algorithm 2 ─────────────────────────────────────────────────────────
def path_cost(cost, path):
    return sum(math.dist(a, b) * (cost[a] + cost[b]) / 2.0
               for a, b in zip(path, path[1:]))


def check_path(cost, path, start, goal):
    assert path[0] == tuple(start) and path[-1] == tuple(goal)
    for a, b in zip(path, path[1:]):
        di, dj = b[0] - a[0], b[1] - a[1]
        assert max(abs(di), abs(dj)) == 1, (a, b)      # 8-이웃
        if di and dj:                                   # 모서리 자르기 금지
            assert np.isfinite(cost[a[0], b[1]])
            assert np.isfinite(cost[b[0], a[1]])
    assert all(np.isfinite(cost[c]) for c in path)


def test_octile_heuristic_is_consistent():
    # 모든 간선 (u, v)에서 h(u) ≤ w(u, v) + h(v), 그리고 h(G) = 0
    # → h는 consistent이고 따라서 admissible (A* 최적성의 근거)
    rng = np.random.default_rng(4)
    grid = random_grid(rng, 30, 40, 0.1)
    cost, _ = m.build_costmap(grid, r_ins=0.5, r_inf=4.0)
    goal, ww = (17, 33), cost.shape[1]
    c, n_edges = cost.ravel().tolist(), 0
    assert m.octile(goal, goal) == 0.0
    for u in range(cost.size):
        if c[u] == math.inf:
            continue
        hu = m.octile(divmod(u, ww), goal)
        for v, w_uv in m.neighbors(c, cost.shape, u):
            hv = m.octile(divmod(v, ww), goal)
            assert hu <= w_uv + hv + 1e-12, (u, v)
            n_edges += 1
    assert n_edges > 1000, n_edges


def test_astar_equals_dijkstra_on_random_grids():
    rng = np.random.default_rng(2)
    n_found = 0
    for _ in range(25):
        grid = random_grid(rng, 30, 30, 0.12)
        cost, _ = m.build_costmap(grid, r_ins=0.5, r_inf=3.0)
        free = np.argwhere(np.isfinite(cost))
        s, g = (tuple(int(v) for v in free[k])
                for k in rng.choice(len(free), 2, replace=False))
        p1, c1, n1 = m.astar(cost, s, g)
        p0, c0, n0 = m.astar(cost, s, g, h_weight=0.0)  # Dijkstra
        assert (p1 is None) == (p0 is None)
        if p1 is None:
            assert math.isinf(c1) and math.isinf(c0)
            continue
        n_found += 1
        assert math.isclose(c1, c0, rel_tol=1e-12), (c1, c0)
        assert n1 <= n0                     # 일관 h: Dijkstra보다 덜 확장
        check_path(cost, p1, s, g)
        assert math.isclose(path_cost(cost, p1), c1, rel_tol=1e-12)
    assert n_found >= 15, n_found


def test_astar_open_grid_is_octile():
    cost = np.ones((20, 30))
    path, c, _ = m.astar(cost, (2, 3), (15, 27))
    assert math.isclose(c, m.octile((2, 3), (15, 27)))
    assert math.isclose(m.path_length(path), c)


def test_astar_unreachable_and_blocked_start():
    cost = np.ones((10, 10))
    cost[:, 5] = math.inf                   # 세로 벽으로 둘로 나눔
    path, c, n = m.astar(cost, (0, 0), (9, 9))
    assert path is None and math.isinf(c) and n == 50
    assert raises(ValueError, m.astar, cost, (0, 5), (9, 9))


def test_real_map_path_is_optimal_and_safe():
    out = _DEMO
    assert out["path"] is not None
    assert math.isclose(out["g_cost"], out["g_dij"], rel_tol=1e-12)
    check_path(out["cost"], out["path"], m.START, m.GOAL)
    assert min(out["d"][c] for c in out["path"]) > m.R_INS


# ── Algorithm 3 ─────────────────────────────────────────────────────────
def test_lookahead_point_lies_on_circle():
    rng = np.random.default_rng(3)
    t = np.linspace(0.0, 60.0, 121)
    P = np.column_stack([t, 5.0 * np.sin(t / 8.0)])    # 합성 곡선 경로
    for _ in range(50):
        s = int(rng.integers(0, 60))
        p = P[s] + rng.normal(0.0, 0.7, 2)
        q = m.lookahead_point(P, p, s, 6.0)
        assert math.isclose(float(np.hypot(*(q - p))), 6.0, rel_tol=1e-9)
    end = m.lookahead_point(P, P[-2], len(P) - 2, 6.0)
    assert np.array_equal(end, P[-1])      # 끝 구간에서는 목표점


def test_lookahead_falls_back_to_nearest_point_when_far():
    # 경로(y = 0)에서 l_d보다 멀리(y = 9) 벗어나면 원과 만나지 않는다
    # → 그 선분 위 최근접점을 쓰고, |q − p| > l_d이므로 |k| < 2 / l_d
    P = np.array([[0.0, 0.0], [40.0, 0.0]])
    p = np.array([10.0, 9.0])
    q = m.lookahead_point(P, p, 0, 6.0)
    assert np.allclose(q, [10.0, 0.0])
    _, k = m.pursuit_step((10.0, 9.0, 0.0), P, 0, l_d=6.0)
    assert math.isclose(k, 2.0 * math.sin(-math.pi / 2) / 9.0)
    assert abs(k) < 2.0 / 6.0


def test_curvature_circle_geometry():
    # 원점 · 방향 +x 로봇, 각 α 방향의 전방 주시점 → 곡률 원 반지름
    # R = 1/k = l_d / (2 sin α), 중심 (0, R)은 로봇과 q에서 같은 거리
    l_d = 6.0
    for alpha in (0.2, 0.7, -1.1, 1.5):
        far = 50.0 * np.array([math.cos(alpha), math.sin(alpha)])
        P = np.array([[0.0, 0.0], far])
        q = m.lookahead_point(P, np.zeros(2), 0, l_d)
        _, k = m.pursuit_step((0.0, 0.0, 0.0), P, 0, l_d=l_d)
        assert math.isclose(k, 2.0 * math.sin(alpha) / l_d, rel_tol=1e-12)
        center = np.array([0.0, 1.0 / k])
        assert math.isclose(float(np.hypot(*(q - center))), abs(1.0 / k),
                            rel_tol=1e-9)
        assert abs(k) <= 2.0 / l_d          # 성질: |k| ≤ 2 / l_d


def test_pursuit_straight_line_and_turn_sign():
    P = np.column_stack([np.arange(0.0, 51.0), np.zeros(51)])
    r = m.simulate_pursuit(P, l_d=5.0, v=0.5)
    assert r["reached"] and r["max_cte"] < 1e-9
    # 경로보다 위(y = 2)에 있으면 오른쪽(시계 방향, k < 0)으로 돈다
    _, k = m.pursuit_step((10.0, 2.0, 0.0), P, 10, l_d=5.0)
    assert k < 0


def test_pursuit_edge_cases():
    # 시작 = 목표: A* 경로는 셀 하나, 추종은 0 step에 도달
    path, g, _ = m.astar(np.ones((5, 5)), (2, 2), (2, 2))
    assert path == [(2, 2)] and g == 0.0
    r = m.simulate_pursuit(m.cells_to_xy(path, 5))
    assert r["reached"] and r["steps"] == 0
    # 이웃한 중복 점은 결과를 바꾸지 않는다
    P = np.column_stack([np.arange(0.0, 31.0), np.zeros(31)])
    dup = np.insert(P, [5, 5, 17], P[[5, 5, 17]], axis=0)
    a, b = m.simulate_pursuit(P, l_d=4.0), m.simulate_pursuit(dup, l_d=4.0)
    assert np.array_equal(a["traj"], b["traj"])
    assert math.isfinite(b["max_cte"]) and b["max_cte"] == a["max_cte"]
    # 지도 밖 좌표는 None, 지도 밖을 지나는 궤적은 통행 불가로 센다
    assert m.xy_to_cell((-3.0, 2.0), (10, 10)) is None
    assert m.xy_to_cell((9.0, 0.0), (10, 10)) == (9, 9)
    r = m.simulate_pursuit(P, cost=np.ones((1, 15)), l_d=4.0)
    assert r["reached"] and r["blocked_steps"] > 0
    assert m.min_clearance([(20.0, 0.0)], np.zeros((1, 15)) + 5.0) == 0.0


def test_real_map_pursuit():
    sweep = _DEMO["sweep"]
    for l_d, r in sweep.items():
        assert r["reached"] and r["final_dist"] < m.EPS_GOAL
        assert r["blocked_steps"] == 0
        assert r["max_abs_k"] <= 2.0 / l_d + 1e-12
    cte = [sweep[l_d]["max_cte"] for l_d in m.L_D_SWEEP]
    assert cte == sorted(cte)               # 이 실행에서: l_d↑ → 최대 오차↑


def test_demo_is_deterministic():
    again = m.run_demo()
    assert again["path"] == _DEMO["path"]
    for l_d in m.L_D_SWEEP:
        a, b = again["sweep"][l_d], _DEMO["sweep"][l_d]
        assert a["steps"] == b["steps"]
        assert np.array_equal(a["traj"], b["traj"])


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items())
             if n.startswith("test_") and callable(f)]
    for name, fn in tests:
        fn()
    print(f"{len(tests)} tests passed")
    print("ok")
