#!/usr/bin/env python3
"""gps_waypoint.py 단위 테스트 — 외부 라이브러리 없이 plain assert로 확인합니다.

    python3 -I test_gps_waypoint.py     # 모두 통과하면 마지막 줄에 ok

확인하는 성질
  · haversine 거리: 적도 · 자오선 1° = 2πR_E / 360, 사분원 · 대척점, 대칭성,
    배열 입력과 스칼라 입력의 결과가 같음
  · 초기 방위각: 동서남북 0° · 90° · 180° · 270°, 값의 범위 [0°, 360°)
  · 구면 전진 ↔ 역문제: destination(p, ψ, s) 뒤 거리 = s, 방위각 = ψ,
    날짜변경선(경도 ±180°)을 넘는 전진과 그 너머 웨이포인트 추종
  · wrap: 결과 ∈ (−180°, 180°], 입력과 360°의 정수배만큼 차이, 경계값 처리
  · 추종: 출발 시 짧은 쪽(오른쪽)으로 회전, 전환은 1 → K 순서이고 모든
    d_i < R_acc, 불변식 |r| ≤ r_max · e ∈ (−180°, 180°] · ψ ∈ [0°, 360°),
    한 주기에 여러 웨이포인트 연속 전환, 비행 거리 = 주기 수 × vΔt
  · 식 (6): 한 주기의 거리 변화가 ḋ = −v cos e를 따름(평면 삼각형 오차 한계
    안), R_acc < ρ이면 d ≈ ρ의 원 궤도가 실제로 생겨 임무가 끝나지 않음
  · 입력 검사: 빈 웨이포인트 목록, 양수가 아닌 값, Δt의 정수배가 아닌 T,
    설계 조건 R_acc > ρ를 어긴 데모 설정은 ValueError
  · 합성 무작위 임무(고정 시드)에서 R_acc > ρ인 기본 설정은 모두 완료
  · 데모: wrap 생략 비교, 결정적 실행, 출력 형식(12줄 · 64자 이하, 음수 기호 −)
"""
import contextlib
import dataclasses
import io
import math
import os
import re
import sys

import numpy as np

# -I(격리 모드)에서는 스크립트 폴더가 sys.path에 없으므로 직접 넣는다.
# 공개 폴더에 __pycache__를 남기지 않도록 바이트코드는 쓰지 않는다.
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gps_waypoint as m  # noqa: E402

_DEMO = m.run_demo()   # 데모는 한 번만 돌려 여러 테스트가 공유
DEG_M = 2.0 * math.pi * m.R_E / 360.0   # 이 구 모델에서 1°의 대원 길이 [m]


def ang_diff(a, b):
    """두 방위각 a, b [°]의 차이 |wrap(a − b)|."""
    return abs(m.wrap180(a - b))


def offset(p, north_m, east_m):
    """p에서 북으로 north_m, 동으로 east_m [m] 옮긴 점 (테스트용 합성 좌표)."""
    q = m.destination(p, 0.0 if north_m >= 0 else 180.0, abs(north_m))
    return m.destination(q, 90.0 if east_m >= 0 else 270.0, abs(east_m))


# ── 구면 항법 ───────────────────────────────────────────────────────────
def test_haversine_reference():
    assert math.isclose(m.haversine((0, 0), (0, 1)), DEG_M, rel_tol=1e-12)
    assert math.isclose(m.haversine((0, 0), (1, 0)), DEG_M, rel_tol=1e-12)
    assert math.isclose(m.haversine((0, 0), (0, 90)),
                        math.pi * m.R_E / 2, rel_tol=1e-12)
    assert math.isclose(m.haversine((0, 0), (0, 180)),
                        math.pi * m.R_E, rel_tol=1e-12)
    assert math.isclose(m.haversine((30, 10), (-30, -170)),
                        math.pi * m.R_E, rel_tol=1e-9)      # 대척점
    assert m.haversine((12.5, -40.0), (12.5, -40.0)) == 0.0


def test_haversine_symmetric_and_vectorized():
    rng = np.random.default_rng(1)
    p, q = (np.column_stack([rng.uniform(-80, 80, 200),
                             rng.uniform(-180, 180, 200)]) for _ in range(2))
    d_vec = m.haversine(p, q)
    assert d_vec.shape == (200,)
    assert np.allclose(d_vec, m.haversine(q, p), rtol=1e-12)
    d_loop = [float(m.haversine(tuple(a), tuple(b))) for a, b in zip(p, q)]
    assert np.allclose(d_vec, d_loop, rtol=1e-12)
    assert np.all((d_vec >= 0) & (d_vec <= math.pi * m.R_E + 1e-6))


def test_bearing_cardinal():
    o = (0.0, 0.0)
    assert math.isclose(m.bearing(o, (1e-3, 0.0)), 0.0, abs_tol=1e-9)
    assert math.isclose(m.bearing(o, (0.0, 1e-3)), 90.0, abs_tol=1e-9)
    assert math.isclose(m.bearing(o, (-1e-3, 0.0)), 180.0, abs_tol=1e-9)
    assert math.isclose(m.bearing(o, (0.0, -1e-3)), 270.0, abs_tol=1e-9)
    assert math.isclose(m.bearing(o, (1e-3, 1e-3)), 45.0, abs_tol=1e-6)
    assert m.bearing(o, o) == 0.0                      # atan2(0, 0) = 0
    rng = np.random.default_rng(2)
    for _ in range(300):
        a = (rng.uniform(-80, 80), rng.uniform(-180, 180))
        b = (rng.uniform(-80, 80), rng.uniform(-180, 180))
        assert 0.0 <= m.bearing(a, b) < 360.0


def test_destination_roundtrip():
    """직접 문제(식 5) 뒤 역문제(식 1 · 2)를 풀면 s와 ψ가 그대로 나온다."""
    rng = np.random.default_rng(3)
    for _ in range(500):
        p = (rng.uniform(-70, 70), rng.uniform(-179, 179))
        psi, s = rng.uniform(0, 360), rng.uniform(0.1, 5000.0)
        q = m.destination(p, psi, s)
        d, beta = m.nav_to(p, q)
        assert abs(d - s) < 1e-6 * max(1.0, s)            # 상대 10⁻⁶ 이하
        assert ang_diff(beta, psi) < 1e-6
        assert -180.0 < q[1] <= 180.0


def test_antimeridian_crossing():
    """경도 ±180°를 넘어도 전진 · 거리 · 방위각이 이어진다 (기하 검사용 좌표)."""
    p = (0.0, 179.9998)
    q = m.destination(p, 90.0, 100.0)                     # 동쪽으로 100 m
    assert -180.0 < q[1] < -179.99                        # 경도는 −180° 쪽
    assert math.isclose(m.haversine(p, q), 100.0, rel_tol=1e-9)
    assert ang_diff(m.bearing(p, q), 90.0) < 1e-6
    # 날짜변경선 너머의 웨이포인트도 짧은 쪽(동쪽)으로 곧장 간다
    w = (0.0, -179.9998)                                  # 약 44.5 m 동쪽
    res = m.follow_mission((w,), p, 90.0)
    assert res["done"] and res["max_abs_r"] < 1e-6        # 회전 없음
    d_end = res["switches"][0][2]                         # 전환 때 거리
    assert math.isclose(res["flown"] + d_end, m.haversine(p, w),
                        rel_tol=1e-9)                     # 직선 비행


def test_wrap180_values():
    cases = {180.0: 180.0, -180.0: 180.0, 540.0: 180.0, -540.0: 180.0,
             181.0: -179.0, -181.0: 179.0, 0.0: 0.0, 360.0: 0.0,
             720.5: 0.5, -270.0: 90.0, 270.0: -90.0}
    for x, want in cases.items():
        assert m.wrap180(x) == want, (x, m.wrap180(x))
    assert m.wrap180(180.0 + 1e-13) < 0                   # 경계 바로 위
    rng = np.random.default_rng(4)
    for x in rng.uniform(-5000, 5000, 2000):
        e = m.wrap180(float(x))
        assert -180.0 < e <= 180.0
        k = (x - e) / 360.0
        assert abs(k - round(k)) < 1e-9                   # e ≡ x (mod 360°)


def test_mod360_values():
    assert m.mod360(-1e-17) == 0.0      # 반올림으로 360.0이 되는 경우
    assert m.mod360(360.0) == 0.0
    assert m.mod360(725.0) == 5.0
    assert m.mod360(-90.0) == 270.0
    for x in np.random.default_rng(5).uniform(-5000, 5000, 2000):
        assert 0.0 <= m.mod360(x) < 360.0


# ── Algorithm 1 · 추종 ──────────────────────────────────────────────────
def test_first_turn_is_shortest():
    """ψ_0 = 270°에서 정북의 W_1: wrap이면 +90°(오른쪽), 생략하면 −270°."""
    run, nw = _DEMO["run"], _DEMO["nowrap"]
    assert math.isclose(run["trace"][0, 4], 90.0, abs_tol=1e-9)
    assert run["trace"][0, 5] == m.CFG.r_max            # 포화된 오른쪽 회전
    assert math.isclose(nw["trace"][0, 4], -270.0, abs_tol=1e-9)
    assert nw["trace"][0, 5] == -m.CFG.r_max            # 먼 쪽(왼쪽) 회전
    assert _DEMO["e0_wrap"] == 90.0 and _DEMO["e0_raw"] == -270.0


def test_demo_mission_switching():
    run, cfg, k = _DEMO["run"], m.CFG, len(m.MISSION)
    assert run["done"]
    sw = run["switches"]
    assert [i for i, _, _ in sw] == list(range(1, k + 1))   # 1 → K 순서
    assert all(d < cfg.r_acc for _, _, d in sw)            # 수용 원 안
    times = [t for _, t, _ in sw]
    assert times == sorted(times) and run["t_end"] == times[-1]
    # 전환 순간 거리를 다시 계산해도 같다
    tr = run["trace"]
    for i, t, d in sw:
        n = int(round(t / cfg.dt))
        p = run["p_end"] if n == len(tr) else tuple(tr[n, 1:3])
        assert math.isclose(m.haversine(p, m.MISSION[i - 1]), d,
                            rel_tol=1e-12)


def test_trace_invariants():
    cfg = m.CFG
    for res in (_DEMO["run"], _DEMO["nowrap"]):
        tr = res["trace"]
        assert np.all(np.abs(tr[:, 5]) <= cfg.r_max)        # |r| ≤ r_max
        assert np.all((tr[:, 3] >= 0.0) & (tr[:, 3] < 360.0))  # ψ
        # 점질량 모델은 매 주기 정확히 vΔt만큼 움직인다
        assert math.isclose(res["flown"], len(tr) * cfg.v * cfg.dt,
                            rel_tol=1e-6)
    e = _DEMO["run"]["trace"][:, 4]
    assert np.all((e > -180.0) & (e <= 180.0))               # wrap 사용
    assert np.max(np.abs(_DEMO["nowrap"]["trace"][:, 4])) > 180.0


def test_consecutive_switch_in_one_step():
    """수용 원 안에 웨이포인트가 둘이면 같은 주기에 두 번 전환한다."""
    o = (0.0, 0.0)
    wps = (offset(o, 1.0, 0.0), offset(o, 0.0, 2.0), offset(o, 40.0, 0.0))
    res = m.follow_mission(wps, o, 0.0)
    sw = res["switches"]
    assert res["done"] and [i for i, _, _ in sw] == [1, 2, 3]
    assert sw[0][1] == sw[1][1] == 0.0                     # t = 0에 둘 다
    assert sw[2][1] > 0.0


def test_range_rate_matches_kinematics():
    """식 (6)의 ḋ = −v cos e: 한 주기 이동 s = vΔt 뒤 거리 변화 Δd.

    평면 삼각형에서 Δd + s·cos α = (s² + s·cos α·Δd) / (d + d')이므로
    |Δd + s·cos α| ≤ 2s² / (d + d'). α는 이동에 쓴 기수 ψ_{n+1}과
    시선 방위 β_n의 차이(이 구현은 기수를 먼저 갱신한 뒤 전진한다).
    """
    cfg, run = m.CFG, _DEMO["run"]
    tr, s = run["trace"], cfg.v * cfg.dt
    pts = np.vstack([tr[:, 1:3], [run["p_end"]]])
    step_of = [int(round(t / cfg.dt)) for _, t, _ in run["switches"]]
    checked = 0
    for n in range(len(tr)):
        k = sum(1 for j in step_of if j <= n)           # 주기 n의 활성 W
        w = m.MISSION[k]
        d0, beta = m.nav_to(tuple(pts[n]), w)
        d1 = float(m.haversine(pts[n + 1], w))
        psi1 = m.mod360(tr[n, 3] + tr[n, 5] * cfg.dt)
        alpha = math.radians(beta - psi1)
        assert abs((d1 - d0) + s * math.cos(alpha)) <= (
            2.0 * s * s / (d0 + d1) + 1e-6)
        checked += 1
    assert checked == len(tr) > 400


def test_orbit_radius_formula():
    cfg = m.CFG
    assert math.isclose(m.orbit_radius(cfg),
                        4.0 / math.radians(60.0), rel_tol=1e-12)
    slow = dataclasses.replace(cfg, k_psi=0.5)              # K_ψ·90° = 45°/s
    assert math.isclose(m.orbit_radius(slow),
                        4.0 / math.radians(45.0), rel_tol=1e-12)


def test_orbit_when_acceptance_too_small():
    """식 (6): R_acc < ρ이면 목표 둘레의 원 궤도(d ≈ ρ)에 갇힌다."""
    cfg = dataclasses.replace(m.CFG, r_acc=3.0, t_max=60.0)
    rho = m.orbit_radius(cfg)
    assert cfg.r_acc < rho
    o = (0.0, 0.0)
    w = offset(o, 0.0, rho)            # 북쪽을 보는 기체의 오른쪽 ρ 지점
    res = m.follow_mission((w,), o, 0.0, cfg)
    assert not res["done"] and res["switches"] == []
    d = m.haversine(res["trace"][:, 1:3], np.array(w))
    assert np.all(d > cfg.r_acc)                           # 끝내 못 들어감
    assert abs(d.mean() - rho) < 0.02                      # 평균 d ≈ ρ
    # 이산 주기 Δt 때문에 궤도 중심이 약 ρ·sin(r_max·Δt / 2) ≈ 0.2 m 어긋남
    assert np.all(np.abs(d - rho) < 0.25)
    e, de = res["trace"][:, 4], cfg.r_max * cfg.dt
    assert np.all((e >= 90.0 - 1e-9) & (e <= 90.0 + de + 1e-9))  # e ≈ 90°
    # 같은 배치에서 R_acc > ρ이면 원 궤도 안쪽이므로 바로 전환된다
    ok = m.follow_mission((w,), o, 0.0, m.CFG)
    assert ok["done"] and ok["t_end"] == 0.0


def test_random_synthetic_missions_complete():
    """합성 무작위 임무(고정 시드): 기본 설정(R_acc > ρ)에서 모두 완료."""
    rng = np.random.default_rng(6)
    cfg = dataclasses.replace(m.CFG, t_max=1500.0)
    o = (0.0, 0.0)
    for _ in range(12):
        wps = tuple(offset(o, *rng.uniform(-150.0, 150.0, 2))
                    for _ in range(4))
        res = m.follow_mission(wps, o, float(rng.uniform(0, 360)), cfg)
        assert res["done"], wps
        assert [i for i, _, _ in res["switches"]] == [1, 2, 3, 4]
        assert all(d < cfg.r_acc for _, _, d in res["switches"])


def test_input_validation():
    """K ≥ 1, 양수 파라미터, T = NΔt, 데모의 설계 조건 R_acc > ρ."""
    def raises(fn):
        try:
            fn()
        except ValueError:
            return True
        return False

    assert raises(lambda: m.follow_mission((), (0.0, 0.0), 0.0))
    for bad in ({"dt": 0.0}, {"v": -1.0}, {"r_acc": 0.0},
                {"t_max": 1.0, "dt": 0.3}):
        assert raises(lambda: dataclasses.replace(m.CFG, **bad)), bad
    assert m.CFG.n_steps == 3000
    assert raises(lambda: m.run_demo(dataclasses.replace(m.CFG, r_acc=3.0)))


# ── 데모 ────────────────────────────────────────────────────────────────
def test_demo_values():
    legs = _DEMO["legs"]
    assert legs.shape == (len(m.MISSION),)
    assert math.isclose(legs[0], 0.00045 * DEG_M, rel_tol=1e-9)   # ≈ 50 m
    nw = _DEMO["nowrap"]
    assert not nw["done"] and nw["switches"] == []
    assert nw["t_end"] == m.CFG.t_max


def test_demo_is_deterministic():
    again = m.run_demo()
    for key in ("run", "nowrap"):
        a, b = again[key], _DEMO[key]
        assert a["switches"] == b["switches"]
        assert np.array_equal(a["trace"], b["trace"])


def test_demo_output_format():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        m.main()
    lines = buf.getvalue().splitlines()
    assert lines[0] == "=== mission ==="
    body = lines[1:]
    assert 1 <= len(body) <= 12
    assert all(len(s) <= 64 for s in body)
    assert not any(s.startswith("===") for s in body)
    text = "\n".join(body)
    assert "−270°" in text and not re.search(r"-\d", text)  # 음수 기호 −


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items())
             if n.startswith("test_") and callable(f)]
    for name, fn in tests:
        fn()
    print(f"{len(tests)} tests passed")
    print("ok")
