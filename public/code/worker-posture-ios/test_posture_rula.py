#!/usr/bin/env python3
"""posture_rula.py 단위 테스트 — plain assert, 마지막에 'ok'.

    python3 -I test_posture_rula.py

검사하는 것: 세 점 각의 정의와 불변성, 합성 키포인트 왕복(생성 각 = 측정 각),
누락 처리, RULA · REBA 구간 경계, 표 전사(크기 · 원 코드 값 표본), 무게 가중치,
Table A · B · C 경로, 192조합 전수 범위(명제), 버퍼 · 평가기 흐름, 정적 · 반복
판정의 경계, 잡음 민감도, 데모 출력의 결정성 · 길이 한도 · 함수 값과의 일치.
"""
import contextlib
import io
import itertools
import math
import os
import sys

import numpy as np

# -I(격리 모드)에서는 스크립트 폴더가 sys.path에 없으므로 직접 넣는다.
# 공개 폴더에 __pycache__를 남기지 않도록 바이트코드는 쓰지 않는다.
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import posture_rula as pr  # noqa: E402

V = np.array


def close(a, b, tol=1e-9):
    return abs(a - b) <= tol


def angles(**kw):
    """기본값 0인 JointAngles."""
    base = dict.fromkeys(pr.JointAngles._fields, 0.0)
    base.update(kw)
    return pr.JointAngles(**base)


# ── 식 (1): 세 점 각 ────────────────────────────────────────────────────
def test_angle3_basic():
    assert close(pr.angle3(V([1.0, 0]), V([0.0, 0]), V([0.0, 1])), 90.0)
    assert close(pr.angle3(V([-1.0, 0]), V([0.0, 0]), V([1.0, 0])), 180.0)
    assert close(pr.angle3(V([1.0, 0]), V([0.0, 0]), V([2.0, 0])), 0.0)
    assert close(pr.angle3(V([1.0, 0]), V([0.0, 0]), V([1.0, 1])), 45.0)
    # 길이 0인 변 → 0 (원 코드의 guard)
    assert pr.angle3(V([0.0, 0]), V([0.0, 0]), V([1.0, 1])) == 0.0
    assert pr.angle3(V([1.0, 1]), V([0.0, 0]), V([0.0, 0])) == 0.0


def test_angle3_range_and_symmetry():
    rng = np.random.default_rng(1)
    for _ in range(500):
        a, b, c = rng.normal(0, 50, (3, 2))
        t = pr.angle3(a, b, c)
        assert 0.0 <= t <= 180.0
        assert close(t, pr.angle3(c, b, a), 1e-9)          # a, c 대칭
    # 거의 같은 방향 — clip 덕분에 acos 정의역을 벗어나지 않는다
    a, b = V([1e8, 1.0]), V([0.0, 0.0])
    assert 0.0 <= pr.angle3(a, b, a * 3) < 1e-3


# ── 합성 키포인트와 식 (2) – (4) ─────────────────────────────────────────
def test_round_trip_measures_generating_angles():
    """무릎을 펴면 측정 각 = 생성 각 (몸통 · 목 · 위팔 · 아래팔 · 무릎)."""
    for trunk, neck, sh, el in itertools.product(
            (0, 12, 35, 70), (-30, 0, 18, 50), (5, 40, 95, 150), (0, 45, 110)):
        pose = pr.SynthPose(trunk, neck, sh, el)
        a = pr.measure_joint_angles(pr.synth_keypoints(pose))
        assert close(a.trunk, trunk, 1e-6), (pose, a)
        assert close(a.neck, abs(neck), 1e-6), (pose, a)   # 부호 없는 각
        assert close(a.upper_arm, sh, 1e-6), (pose, a)
        assert close(a.lower_arm, el, 1e-6), (pose, a)
        assert close(a.leg_left, 0.0, 1e-6) and close(a.leg_right, 0.0, 1e-6)


def test_knee_and_trunk_reference_line():
    """무릎 굽힘 κ는 그대로 잡히고, θ_T는 엉덩이–발목 선 기준이라 커진다."""
    for knee in (10, 30, 50, 80):
        pose = pr.SynthPose(20, 10, 30, 60, knee=knee)
        a = pr.measure_joint_angles(pr.synth_keypoints(pose))
        assert close(a.leg_left, knee, 1e-6) and close(a.leg_right, knee, 1e-6)
        th, sh = pr.SEG["thigh"], pr.SEG["shank"]
        r = math.radians(knee)
        psi = math.degrees(math.atan2(th * math.sin(r), th * math.cos(r) + sh))
        assert close(a.trunk, 20 + psi, 1e-6), (knee, a.trunk, psi)
        # 좌우가 수평 이동만 다르므로 골반 각은 −κ, +κ (평균 0)
        assert close(a.groin_left, -knee, 1e-6), a
        assert close(a.groin_right, knee, 1e-6), a


def test_similarity_invariance():
    """θ_N을 뺀 각은 회전 · 이동 · 확대에 불변, θ_N은 이동 · 확대에만."""
    kp = pr.synth_keypoints(pr.SynthPose(25, 30, 60, 40, knee=20))
    base = pr.measure_joint_angles(kp)
    t = math.radians(17.0)
    rot = V([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]])
    moved = {k: 1.7 * (rot @ v) + V([40.0, -25.0]) for k, v in kp.items()}
    m = pr.measure_joint_angles(moved)
    for f in pr.JointAngles._fields:
        if f != "neck":
            assert close(getattr(m, f), getattr(base, f), 1e-6), f
    assert abs(m.neck - base.neck) > 1.0      # 화면 수직축 기준이므로 바뀐다
    scaled = {k: 0.5 * v + V([7.0, 9.0]) for k, v in kp.items()}
    s = pr.measure_joint_angles(scaled)
    assert all(close(x, y, 1e-6) for x, y in zip(s, base))


def test_missing_keypoints():
    kp = pr.synth_keypoints(pr.SynthPose(5, 5, 20, 80))
    assert pr.measure_joint_angles(kp) is not None
    for name in sorted(pr.REQUIRED):
        broken = dict(kp)
        del broken[name]
        assert pr.measure_joint_angles(broken) is None, name
    # 눈은 요구하지 않는다 (원 코드의 guard와 같음)
    no_eyes = {k: v for k, v in kp.items() if "eye" not in k}
    assert pr.measure_joint_angles(no_eyes) is not None
    assert len(pr.KEYPOINTS) == 17 and len(pr.REQUIRED) == 15


def test_synth_noise_is_seeded():
    pose = pr.POSES[1][2]
    a = pr.synth_keypoints(pose, np.random.default_rng(3), 1.0)
    b = pr.synth_keypoints(pose, np.random.default_rng(3), 1.0)
    assert all(np.array_equal(a[k], b[k]) for k in pr.KEYPOINTS)
    r = pr.synth_keypoints(pose, round_px=True)
    assert all(np.array_equal(v, np.round(v)) for v in r.values())


# ── 식 (5) – (9): RULA ──────────────────────────────────────────────────
def test_band_boundaries():
    up = pr.RULA_UPPER
    assert [pr.band(x, up) for x in (0, 29.999, 30, 54.9, 55, 89.9, 90, 170)] \
        == [1, 1, 2, 2, 3, 3, 4, 4]
    assert [pr.band(x, pr.RULA_NECK) for x in (9.9, 10, 19.9, 20)] \
        == [1, 2, 2, 3]
    assert [pr.band(x, pr.RULA_TRUNK) for x in (9.9, 10, 20, 59.9, 60)] \
        == [1, 2, 3, 3, 4]
    assert [pr.band(x, pr.REBA_NECK) for x in (9.9, 10, 39.9, 40)] \
        == [1, 2, 2, 3]
    assert [pr.band(x, pr.REBA_TRUNK) for x in (9.9, 10, 30, 60)] \
        == [1, 2, 3, 4]
    assert [pr.band(x, pr.REBA_UPPER) for x in (29.9, 30, 45, 90)] \
        == [1, 2, 3, 4]


def test_rula_parts():
    p = pr.rula_parts(angles(upper_arm=60, lower_arm=60, neck=10, trunk=20))
    assert p == pr.RulaParts(3, 1, 2, 3, 1)
    assert pr.rula_parts(angles(lower_arm=100)).lower == 1
    assert pr.rula_parts(angles(lower_arm=100.1)).lower == 2
    assert pr.rula_parts(angles(lower_arm=59.9)).lower == 2
    # 다리: 무릎 평균 < 30 또는 골반 평균 < 30이면 1
    assert pr.rula_parts(angles(leg_left=40, leg_right=40)).legs == 1
    two = angles(leg_left=40, leg_right=40, groin_left=30, groin_right=30)
    assert pr.rula_parts(two).legs == 2


def test_table_shapes_and_samples():
    assert len(pr.RULA_TABLE_A) == 18 and {len(r) for r in pr.RULA_TABLE_A} == {4}
    assert len(pr.RULA_TABLE_B) == 6 and {len(r) for r in pr.RULA_TABLE_B} == {12}
    assert len(pr.RULA_TABLE_C) == 8 and {len(r) for r in pr.RULA_TABLE_C} == {7}
    assert np.shape(pr.REBA_TABLE_A) == (5, 3, 4)
    assert np.shape(pr.REBA_TABLE_B) == (6, 2, 3)
    assert np.shape(pr.REBA_TABLE_C) == (12, 12)
    # 원 코드 값 표본 (행 · 열은 0부터)
    assert pr.RULA_TABLE_A[13] == (5, 5, 6, 7)
    assert pr.RULA_TABLE_B[3] == (5, 5, 5, 6, 6, 7, 7, 7, 7, 7, 8, 8)
    assert pr.RULA_TABLE_C[5] == (4, 5, 5, 6, 6, 7, 7)
    assert pr.REBA_TABLE_A[0][2] == (3, 3, 5, 6)
    assert pr.REBA_TABLE_B[3][1] == (5, 6, 7)
    assert pr.REBA_TABLE_C[5] == (6, 6, 6, 7, 8, 8, 9, 9, 10, 10, 10, 10)


def test_rula_lookup_path():
    # 위팔 3 · 아래팔 2 → 행 7 = (4, 4, 4, 5), 손목 1 → 4, 비틀림 +1 → 5
    assert pr.rula_table_a(3, 2, 1, 1) == 5
    # 목 3, 몸통 3 · 다리 1 → 열 4 → 4
    assert pr.rula_table_b(3, 3, 1) == 4
    assert pr.rula_table_c(5, 4) == 5
    # 인덱스 clamp: 범위를 넘으면 마지막 행 · 열
    assert pr.rula_table_c(20, 20) == pr.RULA_TABLE_C[7][6]
    assert pr.rula_table_b(9, 9, 2) == pr.RULA_TABLE_B[5][11]
    a, b, c = pr.rula_from_parts(pr.RulaParts(3, 2, 3, 3, 1), weight=0)
    assert (a, b, c) == (5, 4, 5)
    # 무게 가중치는 A와 C에 각각 더해진다 (원 코드)
    a, b, c = pr.rula_from_parts(pr.RulaParts(3, 2, 3, 3, 1), weight=5)
    assert (a, b) == (6, 4) and c == pr.RULA_TABLE_C[5][3] + 1 == 7


def test_weight_scores():
    assert [pr.rula_weight_score(w) for w in (0, 2, 3, 10, 11, 25)] \
        == [0, 0, 1, 1, 3, 3]
    assert [pr.reba_weight_score(w) for w in (0, 4, 5, 10, 11)] \
        == [0, 0, 1, 1, 2]


def test_rula_grades():
    assert [pr.rula_grade(s) for s in (1, 2, 3, 4, 5, 6, 7, 9)] == [
        "수용 가능한 작업", "수용 가능한 작업",
        "추적 관찰 필요한 작업", "추적 관찰 필요한 작업",
        "빠른 작업 개선", "빠른 작업 개선", "즉각 개선", "즉각 개선"]


def test_rula_score_range_proposition():
    """명제: w = 0 · 보정 제외면 192조합 모두 2 ≤ C ≤ 6.

    7점 이상은 ω(w) ≥ 1, 곧 w ∉ {0, 1, 2}일 때만 (원 코드 switch의
    default는 음수 w도 3점으로 본다).
    """
    for w in (0, 1, 2):
        assert pr.rula_score_range(w) == (2, 6)
    for w in (3, 10, 11, -1):
        lo, hi = pr.rula_score_range(w)
        assert hi >= 7 and lo >= 3, w
    # Table A의 12–18행(위팔 5 · 6점)은 위팔 점수가 4까지라 쓰이지 않는다
    rows = {(u - 1) * 3 + (l - 1) for u in range(1, 5) for l in (1, 2)}
    assert max(rows) == 10
    n = sum(1 for _ in itertools.product(range(1, 5), (1, 2), range(1, 4),
                                         range(1, 5), (1, 2)))
    assert n == 192


def test_rula_evaluator_buffer_flow():
    ev = pr.RulaEvaluator(weight=0, capacity=30)
    still = angles(upper_arm=15, lower_arm=80, neck=5, trunk=4)
    for _ in range(29):
        assert ev.push(still) is None
    grade, r = ev.push(still)
    assert grade == "수용 가능한 작업" and r.score == 2
    assert ev.buffer.samples == [] and ev.captures == []
    # 평균으로 평가: 프레임 절반이 목 30°, 절반이 0° → 평균 15° → 목 2점
    for k in range(30):
        out = ev.push(angles(upper_arm=15, lower_arm=80,
                             neck=30.0 if k % 2 else 0.0, trunk=4))
    assert out[1].parts.neck == 2
    # 5점 이상이면 캡처 기록
    bad = angles(upper_arm=100, lower_arm=20, neck=45, trunk=70)
    for _ in range(30):
        out = ev.push(bad)
    assert out[1].score >= 5 and ev.captures == [("RULA", out[1].score)]


def test_average_angles():
    s = [angles(neck=10, trunk=0), angles(neck=20, trunk=6)]
    m = pr.average_angles(s)
    assert m.neck == 15 and m.trunk == 3 and isinstance(m.neck, float)


# ── REBA와 식 (10) – (12) ───────────────────────────────────────────────
def test_reba_leg_score_branches():
    cases = {
        (0, 0): 1, (9, 9): 1, (35, 5): 2, (45, 15): 2,
        (5, 70): 2,         # 한쪽 < 10 · 다른 쪽 ≥ 30 분기가 먼저 걸린다
        (40, 50): 3,        # 둘 다 30–60 → 2 + 1
        (70, 80): 5,        # 둘 다 > 60 → 3 + 2
        (20, 20): 1,        # 어느 분기에도 안 걸림 → 1
        (65, 20): 3, (30, 60): 3,
    }
    for (l, r), want in cases.items():
        assert pr.reba_leg_score(l, r) == want, (l, r)


def test_reba_score_example():
    """데모 자세 P5와 같은 부위 점수 → Table A 7, B 1, C 7."""
    a = angles(neck=30, trunk=70, upper_arm=20, lower_arm=80,
               leg_left=50, leg_right=50)
    r = pr.reba_score(a)
    assert r.parts == pr.RebaParts(2, 4, 3, 1, 1, 1)
    assert (r.score_a, r.score_b, r.score) == (7, 1, 7)
    assert pr.reba_score(a, weight=6).score_a == 8
    assert pr.reba_grade(7).startswith("보통") and pr.reba_grade(8).startswith("높음")
    assert pr.reba_grade(0) == "알 수 없음"


def test_static_posture():
    s = [angles(neck=20, trunk=30, upper_arm=40)] * 30
    assert pr.is_static_posture(s)
    assert not pr.is_static_posture(s[:29])             # 1분(30샘플) 미만
    moved = s[:-1] + [angles(neck=25, trunk=30, upper_arm=40)]
    assert not pr.is_static_posture(moved)              # 범위 5 → 5 미만 아님
    almost = s[:-1] + [angles(neck=24.9, trunk=30, upper_arm=40)]
    assert pr.is_static_posture(almost)
    # 아래팔 · 다리는 정적 판정에 쓰지 않는다
    other = [angles(neck=20, trunk=30, upper_arm=40, lower_arm=10 * k,
                    leg_left=3 * k) for k in range(30)]
    assert pr.is_static_posture(other)


def test_repetitive():
    def seq(vals, field="upper_arm"):
        return [angles(**{field: v}) for v in vals]
    assert pr.is_repetitive(seq([0, 5, 0, 5, 0]))        # 4번, |Δ| = 5 포함
    assert not pr.is_repetitive(seq([0, 5, 0, 5]))       # 3번
    assert not pr.is_repetitive(seq([0, 4.9, 0, 4.9, 0]))
    assert pr.is_repetitive(seq([0, 6, 0, 6, 0], "trunk"))
    assert pr.is_repetitive(seq([0, 6, 0, 6, 0], "lower_arm"))
    assert not pr.is_repetitive(seq([0, 9, 0, 9, 0, 9], "leg_left"))  # 다리 제외
    # 관절마다 따로 센다 — 위팔 2번 + 목 2번은 반복 아님
    mixed = [angles(upper_arm=u, neck=n) for u, n in
             ((0, 0), (6, 0), (0, 0), (0, 6), (0, 0))]
    assert list(pr.jump_counts(mixed, "upper_arm", "neck")) == [2, 2]
    assert not pr.is_repetitive(mixed)
    assert not pr.is_repetitive(seq([0]))


def test_reba_evaluator_adds_and_captures():
    base = angles(neck=30, trunk=70, upper_arm=20, lower_arm=80,
                  leg_left=50, leg_right=50)
    ev = pr.RebaEvaluator()
    for _ in range(29):
        assert ev.push(base) is None
    rep = ev.push(base)
    assert (rep.base, rep.static, rep.repetitive, rep.score) == (7, True, False, 8)
    assert rep.label.startswith("보통")       # 문구는 가산 전 점수 기준
    assert ev.captures == [("REBA", 8)]
    # 위팔이 반복해서 크게 움직이면 정적 아님 · 반복 +1
    for k in range(30):
        rep = ev.push(base._replace(upper_arm=10.0 if k % 2 else 22.0))
    assert (rep.static, rep.repetitive, rep.score) == (False, True, 8)
    # 천천히 바뀌면 둘 다 아님 → 가산 없음, 캡처 없음
    for k in range(30):
        rep = ev.push(base._replace(trunk=65 + 0.3 * k))
    assert (rep.static, rep.repetitive, rep.score) == (False, False, 7)
    assert len(ev.captures) == 2


def test_noise_sensitivity():
    """σ 1 px에서는 자세 유지가 모두 정적, 3 px에서는 잡음만으로 반복 판정."""
    out = pr.noise_sensitivity()
    assert out[1.0] == (5, 0)
    assert out[2.0][0] == 0
    assert out[3.0][1] >= 1
    # 같은 시드의 S1(데모 첫 시퀀스)과 범위가 같다 — 시드 1, 잡음 1 px
    rng = np.random.default_rng(pr.SEED + 1)
    s1 = [pr.measure_joint_angles(pr.synth_keypoints(p, rng, pr.SIGMA))
          for p in pr.reba_sequences()[0][2]]
    rng = np.random.default_rng(1)
    again = [pr.measure_joint_angles(pr.synth_keypoints(pr.SQUAT, rng, 1.0))
             for _ in range(pr.WINDOW)]
    assert np.allclose(pr.angle_spread(s1, *pr.STATIC_JOINTS),
                       pr.angle_spread(again, *pr.STATIC_JOINTS))
    # σ 2 px에서 정적 판정을 깨는 것은 매번 목 각뿐이다 (몸통 · 위팔은 δ 미만)
    for seed in range(5):
        rng = np.random.default_rng(seed)
        held = [pr.measure_joint_angles(pr.synth_keypoints(pr.SQUAT, rng, 2.0))
                for _ in range(pr.WINDOW)]
        neck, trunk, upper = pr.angle_spread(held, *pr.STATIC_JOINTS)
        assert neck >= pr.STATIC_DELTA > max(trunk, upper), (seed, neck)


# ── 데모 ────────────────────────────────────────────────────────────────
def _run_main():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        pr.main()
    return buf.getvalue()


def test_demo_deterministic_and_within_limits():
    out = _run_main()
    assert out == _run_main()
    sections, cur = {}, None
    for line in out.rstrip("\n").split("\n"):
        if line.startswith("=== ") and line.endswith(" ==="):
            cur = line[4:-4]
            sections[cur] = []
        else:
            sections[cur].append(line)
    assert list(sections) == ["angles", "rula", "reba"]
    for name, lines in sections.items():
        assert 1 <= len(lines) <= 12, (name, len(lines))
        assert all(len(l) <= 64 for l in lines), name
    assert any("합성" in l for l in sections["angles"])
    assert any("합성" in l for l in sections["rula"])
    assert any("합성" in l for l in sections["reba"])


def test_demo_values_match_functions():
    """출력의 RULA 등급 · REBA 가산은 함수가 계산한 값과 같다 (하드코딩 아님)."""
    out = _run_main()
    rng = np.random.default_rng(pr.SEED)
    ev = pr.RulaEvaluator()
    for label, _, pose in pr.POSES:
        for _ in range(pr.WINDOW):
            res = ev.push(pr.measure_joint_angles(
                pr.synth_keypoints(pose, rng, pr.SIGMA)))
        grade, r = res
        row = [l for l in out.split("\n") if l.startswith(label + " ")
               and grade in l]
        assert row, (label, grade)
        assert f"{r.score_a:>3}{r.score_b:>3}  {r.score:>3}" in row[0]
    reps = [l for l in out.split("\n")
            if l[:2] in ("S1", "S2", "S3") and l[2:4] == "  "]
    assert len(reps) == 3 and "+1" in reps[0] and "+1" in reps[1]
    assert "7 → 7" in reps[2]


def test_poses_have_clear_margins():
    """데모 자세의 평균 각이 구간 경계에서 2° 이상 떨어져 있다 (잡음에 강건)."""
    edges = {"upper_arm": pr.RULA_UPPER, "neck": pr.RULA_NECK,
             "trunk": pr.RULA_TRUNK, "lower_arm": (60, 100)}
    for _, _, pose in pr.POSES:
        a = pr.measure_joint_angles(pr.synth_keypoints(pose))
        for f, es in edges.items():
            assert min(abs(getattr(a, f) - e) for e in es) >= 2.0, (pose, f)


def main():
    tests = [v for k, v in sorted(globals().items())
             if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
    print("ok")


if __name__ == "__main__":
    main()
