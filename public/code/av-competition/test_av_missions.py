#!/usr/bin/env python3
"""av_missions.py 단위 테스트 — 외부 라이브러리 없이 plain assert로 확인합니다.

    python3 -I test_av_missions.py     # 모두 통과하면 마지막 줄에 ok

확인하는 성질
  · 조향 법칙: 부호(기준선 왼쪽이면 오른쪽으로 · 후진은 반대 기하), |δ| ≤ δ_max,
    선형화 폐루프 ë + k_h ė + k_h k|v| e = 0이 V0에서 중근(임계 감쇠) · 모든 속도에서
    안정, 서보가 어느 count에서 출발해도 불감대 안으로 · 0~255 밖으로 안 나감
  · 자전거 모형: 오른쪽 끝 조향 후진 90°가 식 (13)의 원호 끝 (x0 − R, y0 − R)
  · 상태 기계: 빨간불 · 먼 거리에서는 정지하지 않음, 초록 투표에서만 출발
  · YOLOv2: 식 (4)의 역으로 심은 박스를 디코딩하면 그대로, 점수 = σ(t_o)·softmax,
    13 × 13 · 칸 32 px · VOC 125 필터, NMS가 같은 클래스 중복만 지움, IoU 성질,
    프레임 투표가 한 프레임 흔들림에 바뀌지 않음
  · 라이다: 빔 거리 = 사각형까지 해석해, 각도 창(0° 넘김 포함) = 무차별 대입,
    시계 방향 90°가 오른쪽, 통로 여유 = 정의 그대로, 회피 · 유지 · 복귀 판단
  · 주차: 빈칸 간격 검출(양쪽 경계 필요), 두 면 직선 맞춤이 참 자세(e, ψ)를 복원
  · 다각형 거리: 무차별 표본과 일치, 겹치면 0
  · 미션 A 9가지 추첨 · 미션 B 8가지(칸 2 × IN 4): 충돌 없음, 바깥선 안, 빨간불에
    출발하지 않음, 초록불 뒤 5 s 안 출발, 칸 안 정차 2~10 s, OUT 통과, 조향 한계
  · 결정적: 같은 입력이면 같은 결과
"""
import math
import os
import sys

import numpy as np

# -I(격리 모드)에서는 스크립트 폴더가 sys.path에 없으므로 직접 넣는다.
# 공개 폴더에 __pycache__를 남기지 않도록 바이트코드는 쓰지 않는다.
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import av_missions as m  # noqa: E402

_DEMO = m.run_demo()   # 합성 시뮬레이션은 한 번만 돌려 여러 테스트가 공유
RNG = np.random.default_rng(7)   # 테스트용 합성 데이터


def close(a, b, tol=1e-9):
    return abs(a - b) <= tol


# ── 조향 · 운동 모델 · 서보 ───────────────────────────────────────────────
def test_steer_law_signs_and_bounds():
    # 전진: 기준선 왼쪽(e > 0)이면 오른쪽(δ < 0), 오른쪽이면 왼쪽
    assert m.steer_law(200.0, 0.0, m.V0) < 0 < m.steer_law(-200.0, 0.0, m.V0)
    # 방향만 왼쪽으로 틀어졌으면(ψ > 0) 오른쪽으로
    assert m.steer_law(0.0, 0.2, m.V0) < 0
    # 후진: 왼쪽(e > 0)이면 ψ_d > 0 → ψ = 0에서 ψ를 키우는 조향(δ < 0)
    assert m.steer_law(200.0, 0.0, -m.V_P) < 0
    assert m.steer_law(0.0, 0.0, m.V0) == 0.0
    for _ in range(500):
        e, psi = RNG.uniform(-3000, 3000), RNG.uniform(-1.5, 1.5)
        v = RNG.choice([-1, 1]) * RNG.uniform(50, 800)
        assert abs(m.steer_law(e, psi, v)) <= m.D_MAX + 1e-12


def test_closed_loop_poles():
    p = m.closed_loop_poles(m.V0)
    assert np.allclose(p, -m.K_H / 2, atol=1e-6)            # 중근 = 임계 감쇠
    for v in (100.0, 300.0, 400.0, 800.0, -300.0):
        assert np.all(np.real(m.closed_loop_poles(v)) < 0)  # 안정


def test_linear_tracking_converges():
    # 작은 오차에서 서보 · 조향 한계 없이: 0.5 m 횡오차가 줄어든다
    pose = (0.0, 300.0, 0.0)
    for _ in range(200):
        pose = m.bicycle(pose, m.V0, m.steer_law(pose[1], pose[2], m.V0))
    assert abs(pose[1]) < 2.0 and abs(pose[2]) < 1e-3


def test_servo_converges_and_stays_in_range():
    for p0 in (0, 40, 128, 200, 255):
        for d in (-m.D_MAX, -0.2, 0.0, 0.1, m.D_MAX, 2.0):
            p, cmds = p0, []
            for _ in range(40):
                p, c = m.servo_step(p, d)
                cmds.append(c)
                assert 0 <= p <= m.POT_MAX
            target = m.P_C + m.P_SPAN * max(-1, min(1, d / m.D_MAX))
            assert abs(p - target) <= m.P_DB + 0.5 and cmds[-1] == "motor_hold"
            assert set(cmds) <= {"motor_forward", "motor_backward", "motor_hold"}
    assert close(m.pot_to_delta(m.P_C + m.P_SPAN), m.D_MAX)


def test_bicycle_reverse_quarter_turn():
    # 식 (13): 오른쪽 끝 조향(δ = −δ_max)으로 후진해 θ가 0 → π/2
    x0, y0 = 5000.0, 1600.0
    pose, ds = (x0, y0, 0.0), m.R_MIN * (math.pi / 2)
    pose = m.bicycle(pose, -ds / m.DT, -m.D_MAX)
    assert close(pose[0], x0 - m.R_MIN, 1e-6) and close(pose[1], y0 - m.R_MIN, 1e-6)
    assert close(pose[2], math.pi / 2, 1e-12)
    # 작은 주기로 나눠도 같은 곳 (원호 정확 적분)
    q = (x0, y0, 0.0)
    for _ in range(100):
        q = m.bicycle(q, -ds / m.DT / 100, -m.D_MAX)
    assert np.allclose(q, pose, atol=1e-6)


def test_mission_step():
    s = m.mission_step
    assert s(m.LANE, m.HOME, m.RED, 5000.0, 0) == m.LANE     # 멀면 계속
    assert s(m.LANE, m.HOME, m.RED, None, 0) == m.LANE       # 거리 모르면 계속
    assert s(m.LANE, 1, None, None, 0) == m.AVOID
    assert s(m.AVOID, m.HOME, m.RED, 1500.0, 0) == m.STOP
    assert s(m.STOP, m.HOME, m.RED, 1500.0, 0) == m.STOP     # 빨간불이면 대기
    assert s(m.STOP, m.HOME, None, None, 0) == m.STOP
    assert s(m.STOP, m.HOME, m.GREEN, 1500.0, 0) == m.GO
    assert s(m.GO, m.HOME, m.RED, 900.0, 10.0) == m.GO        # 출발 뒤엔 신호 무시
    assert s(m.GO, m.HOME, m.GREEN, None, m.D_GO) == m.DONE


# ── YOLOv2 ──────────────────────────────────────────────────────────────
def background():
    C = len(m.CLASSES)
    t = np.zeros((m.YOLO_S, m.YOLO_S, m.YOLO_B, 5 + C))
    t[..., 4] = -20.0                                       # 객체 확률 ≈ 0
    return t


def test_grid_constants():
    assert m.YOLO_IN / m.YOLO_S == 32 and m.STRIDE == 32
    assert m.YOLO_B * (5 + m.VOC_C) == 125                  # 논문 VOC 필터 수


def test_decode_inverts_implant():
    for _ in range(200):
        w, h = RNG.uniform(10, 200), RNG.uniform(5, 80)
        u = RNG.uniform(w / 2 + 1, m.YOLO_IN - w / 2 - 1)
        v = RNG.uniform(h / 2 + 1, m.YOLO_IN - h / 2 - 1)
        if not (0.02 < (u / 32) % 1 < 0.98 and 0.02 < (v / 32) % 1 < 0.98):
            continue                                        # 칸 끝은 잘라 심음
        b, cls = int(RNG.integers(5)), int(RNG.integers(3))
        t = background()
        m.implant(t, np.array([u, v, w, h]), cls, b, 4.0)
        boxes, sc, cl = m.decode(t)
        assert len(boxes) == 1 and cl[0] == cls
        assert np.allclose(boxes[0], [u - w / 2, v - h / 2, u + w / 2, v + h / 2])


def test_score_is_objectness_times_softmax():
    t = background()
    t[3, 4, 2, 4] = 1.3
    t[3, 4, 2, 5:] = [0.2, -1.0, 2.5]
    _, sc, cl = m.decode(t, tau=0.0)
    p = np.exp([0.2, -1.0, 2.5]) / np.exp([0.2, -1.0, 2.5]).sum()
    want = 1 / (1 + math.exp(-1.3)) * p.max()
    i = int(np.argmax(sc))
    assert close(sc[i], want, 1e-12) and cl[i] == 2


def test_iou_and_nms():
    a, b = np.array([0, 0, 10, 10.0]), np.array([5, 0, 15, 10.0])
    assert close(m.iou(a, a), 1.0) and close(m.iou(a, b), 50 / 150)
    assert close(m.iou(a, b), m.iou(b, a))
    assert m.iou(a, np.array([20, 20, 30, 30.0])) == 0.0
    boxes = np.array([[0, 0, 10, 10], [1, 0, 11, 10], [1, 0, 11, 10],
                      [50, 50, 60, 60]], dtype=float)
    scores = np.array([0.6, 0.9, 0.5, 0.4])
    classes = np.array([0, 0, 2, 0])
    keep = m.nms(boxes, scores, classes)
    assert keep == [1, 2, 3]                 # 0은 1과 겹쳐 지움, 2는 다른 클래스


def test_vote_hysteresis():
    hist, light = [], None
    for c in "RRRRGRRRR":                     # 초록 한 프레임 흔들림
        hist.append(c)
        light = m.vote(hist, light)
        assert light in (None, m.RED)
    for k, c in enumerate("GGG"):            # 세 번으로는 아직
        hist.append(c)
        assert m.vote(hist, light) == m.RED
    hist.append("G")
    assert m.vote(hist, m.RED) == m.GREEN    # 최근 5 중 4
    assert m.vote(["R", None, "Y", None, "G"], m.GREEN) == m.GREEN   # 모호 → 유지
    assert m.vote(["Y", "R", "Y", "R"], None) == m.RED  # 노란불은 정지 쪽


def test_yolo_demo():
    y = _DEMO["yolo"]
    assert y["n_cand"] >= 2 and y["n_keep"] == 1     # 중복 박스를 NMS가 지움
    assert m.CLASSES[y["cls"]] == "red" and m.iou(y["det"], y["truth"]) > 0.9
    assert abs(y["z"] - 1600.0) < 50.0
    first = y["voted"].index(m.GREEN)
    assert 10 < first <= 10 + m.VOTE_N and m.GREEN not in y["voted"][:10]
    assert y["raw"][7] == "G" and y["voted"][7] == m.RED  # 오분류 한 프레임


def test_project_light_distance():
    for z in (1500.0, 3000.0, 6000.0):
        pose = (m.X_LIGHT - m.CAM_X - z, m.Y_LIGHT, 0.0)
        box = m.project_light(pose)
        xyxy = [box[0] - box[2] / 2, box[1] - box[3] / 2,
                box[0] + box[2] / 2, box[1] + box[3] / 2]
        assert close(m.light_distance(xyxy), z, 1e-9)
    assert m.project_light((m.X_LIGHT + 100.0, 0.0, 0.0)) is None   # 지나감


# ── 라이다 ──────────────────────────────────────────────────────────────
def test_raycast_box():
    box = m.rect(1250.0, 0.0, 0.0, 500.0, 400.0)          # x 1000~1500, y ±200
    segs = m.edges(box)
    d = m.raycast((0.0, 0.0), 0.0, segs, np.array([0.0, 90.0, 180.0, 270.0]))
    assert close(d[0], 1000.0) and d[1] == d[2] == d[3] == 0.0
    # 시계 방향 +: 차가 +y를 볼 때 90° 빔은 +x(오른쪽)로
    d = m.raycast((0.0, -1250.0), math.pi / 2, segs, np.array([90.0]))
    assert d[0] == 0.0
    d = m.raycast((1250.0, -1000.0), math.pi, segs, np.array([90.0]))
    assert close(d[0], 800.0)                               # 오른쪽 = +y 쪽
    # 무작위 빔: 앞면(x = 1000, |y| ≤ 200)에 닿는 각은 해석해 1000 / cos θ
    lim = math.degrees(math.atan(200 / 1000))
    for a in RNG.uniform(-lim, lim, 50):
        r = m.raycast((0.0, 0.0), 0.0, segs, np.array([a]))[0]
        assert close(r, 1000.0 / math.cos(math.radians(a)), 1e-6)
    for a in (lim + 0.5, -lim - 0.5, 30.0):                 # 상자 밖 → 무효
        assert m.raycast((0.0, 0.0), 0.0, segs, np.array([a]))[0] == 0.0


def test_window_matches_bruteforce():
    scan = np.column_stack([RNG.uniform(0, 360, 400), RNG.uniform(100, 3000, 400)])
    for a0, a1, d0, d1 in ((330, 350, 200, 250), (10, 80, 150, 2000),
                           (350, 10, 150, 3000), (270, 90, 500, 900)):
        got = m.window(scan, a0, a1, d0, d1)
        want = [r for r in scan
                if ((a0 < r[0] < a1) if a0 <= a1 else (r[0] > a0 or r[0] < a1))
                and d0 < r[1] < d1]
        assert np.array_equal(got, np.array(want).reshape(-1, 2))


def test_scan_to_xy_orientation():
    xy = m.scan_to_xy(np.array([[0.0, 1000.0], [90.0, 1000.0], [270.0, 1000.0]]))
    assert np.allclose(xy, [[1000, 0], [0, -1000], [0, 1000]], atol=1e-9)


def test_lidar_scan_drops_invalid():
    segs = m.edges(m.rect(3000.0, 0.0, 0.0, 400.0, 400.0))
    scan = m.lidar_scan((0.0, 0.0, 0.0), segs, np.random.default_rng(0))
    assert len(scan) and np.all(scan[:, 1] >= m.LIDAR_MIN)
    assert np.all((scan[:, 0] < 10) | (scan[:, 0] > 350))   # 앞쪽 상자만


def test_clearance_and_choose_lane():
    P = RNG.uniform([-3000, -800], [6000, 1700], (300, 2))
    for lane in (0, 1):
        for lo in (-1100.0, 0.0):
            sel = [p[0] for p in P
                   if abs(p[1] - m.Y_LANE[lane]) <= m.CAR_W / 2 + m.M_LAT
                   and p[0] > lo]
            assert m.clearance(P, lane, lo) == (min(sel) if sel else math.inf)
    empty = np.zeros((0, 2))
    assert m.choose_lane(empty, m.HOME) == m.HOME
    assert m.choose_lane(empty, 1) == m.HOME                # 비었으면 복귀
    ahead = np.array([[1500.0, 0.0]])                       # 2차선 앞 1.5 m
    assert m.choose_lane(ahead, m.HOME) == 1                # 회피
    beside = np.array([[1500.0, 0.0], [-500.0, m.LANE_W]])  # 1차선 옆에 차
    assert m.choose_lane(beside, m.HOME) == m.HOME          # 옆이 막혀 그대로
    passing = np.array([[-500.0, 0.0], [4000.0, m.LANE_W]])  # 2차선 옆에 차
    assert m.choose_lane(passing, 1) == 1                   # 다 지나기 전엔 유지
    assert m.choose_lane(np.array([[3000.0, 0.0]]), m.HOME) == m.HOME


# ── 주차 ────────────────────────────────────────────────────────────────
def test_find_slot():
    xs = np.r_[np.linspace(-1800, -900, 10), np.linspace(-530, 50, 10),
               np.linspace(1400, 1980, 10)]
    pts = np.column_stack([xs, np.full(len(xs), -1800.0)])
    c, w = m.find_slot(pts)
    assert close(w, 1350.0) and close(c, 725.0)
    assert m.find_slot(pts[pts[:, 0] < 100]) is None        # 한쪽만 → 빈칸 아님
    assert m.find_slot(pts * [1, -1]) is None               # 왼쪽 점은 보지 않음


def test_slot_pose_recovers_pose():
    for e_true, psi_true in ((0.0, 0.0), (60.0, 0.03), (-90.0, -0.05)):
        # 차 좌표에서 두 면: 중심선이 차 기준 −e(왼쪽 +) · 기울기 −ψ
        xs = np.linspace(-2400, -1300, 25)
        b = math.tan(-psi_true)
        a_mid = -e_true / math.cos(psi_true) + m.LIDAR_X * b
        half = 660.0 / math.cos(psi_true)
        left = np.column_stack([xs, a_mid + half + b * xs])
        right = np.column_stack([xs, a_mid - half + b * xs])
        e, psi = m.slot_pose(np.vstack([left, right]))
        assert close(e, e_true, 1e-6) and close(psi, psi_true, 1e-9)
    assert m.slot_pose(np.zeros((0, 2))) is None


def test_poly_gap_matches_sampling():
    A = m.rect(0.0, 0.0, 0.3, 1000.0, 500.0)
    for _ in range(30):
        B = m.rect(*RNG.uniform([-2000, -2000, 0], [2000, 2000, 3]), 800.0, 400.0)
        s = np.linspace(0, 1, 400)[:, None]
        pa = np.vstack([a + s * (b - a) for a, b in m.edges(A)])
        pb = np.vstack([a + s * (b - a) for a, b in m.edges(B)])
        brute = np.hypot(*(pa[:, None] - pb[None]).transpose(2, 0, 1)).min()
        g = m.poly_gap(A, B)
        assert g == 0.0 or abs(g - brute) < 6.0
    assert m.poly_gap(A, m.rect(200.0, 0.0, 0.0, 300.0, 300.0)) == 0.0


# ── 합성 시뮬레이션 전체 ────────────────────────────────────────────────
def test_mission_a_all_draws():
    combos = _DEMO["combos"]
    assert len(combos) == 9                                 # 3 × 3 추첨
    for r in combos.values():
        assert r["state"] == m.DONE and r["final_lane"] == m.HOME
        assert min(r["gaps"]) > 100.0                       # 장애물과 충돌 없음
        assert r["edge_min"] > 0.0                          # 도로 바깥선 안
        assert r["n_change"] == 2
        assert r["t_pass"] is not None and r["t_cross"] is not None
        assert r["t_stop"] < r["t_green"] < r["t_go"]       # 빨간불에 출발 안 함
        assert r["t_go"] - r["t_green"] <= m.GO_LIMIT       # 5 s 안 출발
        assert 0.0 < r["stop_gap"] < 1500.0                 # 정지선 앞에 정지


def test_parking_all_starts():
    parks = _DEMO["parks"]
    assert len(parks) == len(m.CANDIDATES) * len(m.Y_INS)
    for (slot, _), r in parks.items():
        assert r["inside"] and r["front"] <= 0.0 and r["rear"] >= -m.SLOT_D
        assert r["gap_min"] > 100.0                         # 세워진 차와 충돌 없음
        assert m.HOLD_MIN <= r["hold"] <= m.EXIT_MAX
        assert r["out"]                                     # OUT 라인 통과
        assert r["max_delta"] <= m.D_MAX + 1e-12            # 조향 한계 안
        assert abs(r["lat"]) < abs(r["lat0"])               # 라이다 정렬이 줄임
        assert abs(r["width"] - (2 * m.SLOT_W - m.CAR_W)) < 60.0
        names = [n for _, n in r["log"]]
        assert names == [s[0] for s in m.PARK_SEQ]


def test_demo_is_deterministic():
    a = m.run_mission_a(*m.DRIVE_CASE)
    b = _DEMO["combos"][m.DRIVE_CASE]
    assert a["events"] == b["events"] and a["pose"] == b["pose"]
    p = m.run_parking(1, m.Y_INS[0])
    assert p["log"] == _DEMO["parks"][(1, m.Y_INS[0])]["log"]


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items())
             if n.startswith("test_") and callable(f)]
    for name, fn in tests:
        fn()
    print(f"{len(tests)} tests passed")
    print("ok")
