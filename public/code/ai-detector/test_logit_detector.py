#!/usr/bin/env python3
"""logit_detector.py 단위 테스트 — 외부 라이브러리 없이 plain assert로 확인합니다.

    python3 -I test_logit_detector.py    # 모두 통과하면 마지막 줄에 ok

확인하는 성질
  · 특성 이름 · 순서가 TECH NOTES의 x_1 … x_9와 같음
  · 시그모이드: σ(0) = 1/2, σ(−z) = 1 − σ(z), 단순식과 일치,
    |z|가 커도 overflow 없이 [0, 1] 안, 단조 증가
  · logit: 반복문 Σ w_i·x_i + b와 일치, (n, 9) 묶음 = 한 장씩,
    [0, 1] 밖 · NaN · 개수 틀림 · 무한대 가중치 거부
  · 3단계 판정: P = θ_1 = 0.35는 LIKELY_REAL, P = θ_2는 LIKELY_AI,
    NaN · [0, 1] 밖의 P는 거부, 0~35%는 θ_2를 무엇으로 고르든
    LIKELY_REAL, 잘못된 경계 거부
  · 명제 1: logit 영역 판정 = 확률 영역 판정 (무작위 w · b · θ · x)
  · 명제 2: 모든 w_i ≥ 0이면 점수를 올려도 판정 단계가 내려가지 않음
  · 식 (6): 초평면 H_k 위의 점은 P = θ_k, 두 경계의 간격은 b와 무관,
    두 초평면 사이 거리 = (t_2 − t_1) / ‖w‖
  · 예시 값: 가중치가 모두 같고, 모든 x_i = 0.5이면 P = 0.5
  · 데모: 결정적이고, 구간마다 12줄 · 64자 이하, 예시 · 합성 표기
"""
import contextlib
import io
import os
import sys

import numpy as np

# -I(격리 모드)에서는 스크립트 폴더가 sys.path에 없으므로 직접 넣는다.
# 공개 폴더에 __pycache__를 남기지 않도록 바이트코드는 쓰지 않는다.
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import logit_detector as m  # noqa: E402


def raises(fn, *args, exc=ValueError):
    """fn(*args)가 exc를 던지면 True."""
    try:
        fn(*args)
    except exc:
        return True
    return False


def random_case(rng, n=2000):
    """무작위 점수 · 가중치 · bias · 경계 한 벌 (부호 섞인 가중치)."""
    x = rng.random((n, m.D))
    w = rng.uniform(-3.0, 3.0, m.D)
    b = rng.uniform(-5.0, 5.0)
    th1 = rng.uniform(0.02, 0.9)
    th2 = rng.uniform(th1 + 0.01, 0.99)
    return x, w, b, th1, th2


# ── 특성 이름 ───────────────────────────────────────────────────────────
def test_feature_names_match_tech_notes():
    assert m.FEATURES == (
        "traceScore", "anisoScore", "gradStdScore", "elaScore",
        "dctHighScore", "prnu_kurtScore", "ganArtifactScore",
        "diffusionScore", "metadataScore")
    assert m.D == 9
    assert m.BANDS == ("LIKELY_REAL", "UNCERTAIN", "LIKELY_AI")
    assert m.THETA_REAL == 0.35                      # 문서의 0~35%


# ── 시그모이드 ──────────────────────────────────────────────────────────
def test_sigmoid_matches_formula_and_symmetry():
    z = np.linspace(-30.0, 30.0, 601)
    s = m.sigmoid(z)
    assert float(m.sigmoid(0.0)) == 0.5
    assert np.allclose(s, 1.0 / (1.0 + np.exp(-z)), rtol=0, atol=1e-15)
    assert np.allclose(m.sigmoid(-z), 1.0 - s, rtol=0, atol=1e-15)
    assert np.all(np.diff(s) >= 0.0)                 # 단조 증가


def test_sigmoid_no_overflow_for_large_logits():
    z = np.array([-1e4, -800.0, -50.0, 0.0, 50.0, 800.0, 1e4])
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        s = m.sigmoid(z)
    assert np.all((s >= 0.0) & (s <= 1.0))
    assert s[0] == 0.0 and s[-1] == 1.0
    assert np.all(np.diff(s) >= 0.0)


# ── logit · 입력 검사 ───────────────────────────────────────────────────
def test_logit_matches_explicit_loop():
    rng = np.random.default_rng(1)
    x, w, b, _, _ = random_case(rng, n=50)
    z = m.logit(x, w, b)
    for row, zr in zip(x, z):
        acc = b
        for i in range(m.D):                         # z ← z + w_i x_i
            acc += w[i] * row[i]
        assert abs(acc - zr) < 1e-12, (acc, zr)


def test_batch_equals_one_by_one():
    rng = np.random.default_rng(2)
    x, w, b, th1, th2 = random_case(rng, n=64)
    zb, pb, nb = m.decide(x, w, b, th1, th2)
    for i in range(len(x)):
        z, p, name = m.decide(x[i], w, b, th1, th2)
        assert abs(float(z) - zb[i]) < 1e-12
        assert abs(float(p) - pb[i]) < 1e-15
        assert name == nb[i]


def test_inputs_are_checked():
    w, b = m.EXAMPLE_W, m.EXAMPLE_B
    x = m.EXAMPLE_X.copy()
    assert raises(m.logit, x[:8], w, b)              # 점수 개수
    assert raises(m.logit, x, w[:8], b)              # 가중치 개수
    for bad in (1.0001, -0.0001, np.nan):            # [0, 1] 밖 · NaN
        y = x.copy()
        y[3] = bad
        assert raises(m.logit, y, w, b), bad
    w_inf = w.copy()
    w_inf[0] = np.inf
    assert raises(m.logit, x, w_inf, b)
    assert raises(m.logit, x, w, float("nan"))
    assert raises(m.logit, x.reshape(1, 1, m.D), w, b)
    # 경계 값 0과 1은 받는다
    m.logit(np.zeros(m.D), w, b)
    m.logit(np.ones(m.D), w, b)


# ── 3단계 판정 ──────────────────────────────────────────────────────────
def test_band_boundaries():
    th1, th2 = m.THETA_REAL, m.THETA_AI
    name = lambda p: m.BANDS[int(m.band_index(p, th1, th2))]  # noqa: E731
    assert name(0.0) == "LIKELY_REAL"
    assert name(th1) == "LIKELY_REAL"                # 35%는 LIKELY_REAL 쪽
    assert name(np.nextafter(th1, 1.0)) == "UNCERTAIN"
    assert name(np.nextafter(th2, 0.0)) == "UNCERTAIN"
    assert name(th2) == "LIKELY_AI"
    assert name(1.0) == "LIKELY_AI"
    k = m.band_index(np.linspace(0.0, 1.0, 1001), th1, th2)
    assert set(np.unique(k)) == {0, 1, 2}
    assert np.all(np.diff(k) >= 0)                   # P가 커지면 k도


def test_band_rejects_invalid_probability():
    # NaN은 비교가 모두 거짓이라 검사 없이는 k = 0(LIKELY_REAL)이 된다
    for bad in (np.nan, -1e-12, 1.0 + 1e-12, np.inf):
        assert raises(m.band_index, bad), bad
        assert raises(m.band_index, np.array([0.2, bad])), bad
    assert int(m.band_index(0.0)) == 0 and int(m.band_index(1.0)) == 2


def test_documented_band_does_not_depend_on_theta2():
    # 문서에 있는 것은 0~35% → LIKELY_REAL 하나 — 예시 θ_2와 무관해야 한다
    p = np.linspace(0.0, 0.35, 351)
    for th2 in (0.36, 0.5, 0.65, 0.9, 0.99):
        assert np.all(m.band_index(p, 0.35, th2) == 0), th2
        assert np.all(m.band_index(np.nextafter(0.35, 1.0), 0.35, th2) > 0)


def test_bad_thresholds_rejected():
    for th1, th2 in ((0.5, 0.5), (0.7, 0.6), (0.0, 0.5), (0.35, 1.0),
                     (-0.1, 0.5), (np.nan, 0.5)):
        assert raises(m.band_index, 0.5, th1, th2), (th1, th2)
        assert raises(m.decide_by_logit, m.EXAMPLE_X, m.EXAMPLE_W,
                      m.EXAMPLE_B, th1, th2), (th1, th2)
    assert raises(m.prob_to_logit, 0.0) and raises(m.prob_to_logit, 1.0)


# ── 명제 1 · 2, 식 (6) ──────────────────────────────────────────────────
def test_logit_domain_decision_equals_probability_decision():
    rng = np.random.default_rng(3)
    checked = 0
    for _ in range(30):
        x, w, b, th1, th2 = random_case(rng)
        z, _, name_p = m.decide(x, w, b, th1, th2)
        name_z = m.decide_by_logit(x, w, b, th1, th2)
        t = np.array([m.prob_to_logit(th1), m.prob_to_logit(th2)])
        # 경계에 1e−9보다 가까우면 부동소수 반올림이 갈릴 수 있어 뺀다
        far = np.min(np.abs(z[:, None] - t[None, :]), axis=1) > 1e-9
        assert far.mean() > 0.999
        assert np.array_equal(name_p[far], name_z[far])
        checked += int(far.sum())
    assert checked > 50000


def test_logit_thresholds_roundtrip():
    for th in (0.01, 0.2, 0.35, 0.5, 0.65, 0.99):
        t = m.prob_to_logit(th)
        assert abs(float(m.sigmoid(t)) - th) < 1e-15, th
    assert m.prob_to_logit(0.5) == 0.0
    assert abs(m.prob_to_logit(0.35) + m.prob_to_logit(0.65)) < 1e-15


def test_monotone_when_weights_nonnegative():
    rng = np.random.default_rng(4)
    for _ in range(200):
        w = rng.uniform(0.0, 3.0, m.D)
        b = rng.uniform(-8.0, 2.0)
        x = rng.random(m.D)
        _, _, k0 = m.decide(x, w, b)
        for i in range(m.D):
            y = x.copy()
            y[i] = rng.uniform(x[i], 1.0)            # x_i만 올린다
            _, _, k1 = m.decide(y, w, b)
            assert m.BANDS.index(k1) >= m.BANDS.index(k0), (i, k0, k1)


def test_points_on_hyperplane_have_probability_theta():
    rng = np.random.default_rng(5)
    for _ in range(50):
        w = rng.normal(size=m.D)
        th1 = rng.uniform(0.05, 0.6)
        th2 = rng.uniform(th1 + 0.05, 0.95)
        c = np.full(m.D, 0.5)                        # 큐브 중심
        b = m.prob_to_logit(th1) - float(c @ w)      # 중심이 H_1 위에 오게
        c1, c2 = m.boundary_levels(b, th1, th2)
        assert abs(float(c @ w) - c1) < 1e-12
        # 법선 w에 수직인 방향으로 움직여도 H_1 위 → P = θ_1 그대로
        d = rng.normal(size=m.D)
        d -= (d @ w) / (w @ w) * w
        y = c + 0.4 * d / np.max(np.abs(d))          # [0.1, 0.9]^9 안
        _, p, _ = m.decide(y, w, b, th1, th2)
        assert abs(float(p) - th1) < 1e-12
        # 두 경계의 간격 c_2 − c_1 = t_2 − t_1 은 b와 무관 (평행 이동)
        gap = m.prob_to_logit(th2) - m.prob_to_logit(th1)
        assert abs((c2 - c1) - gap) < 1e-12
        d1, d2 = m.boundary_levels(b + 1.7, th1, th2)
        assert abs((d2 - d1) - gap) < 1e-12
        # 두 초평면 사이 유클리드 거리 = (t_2 − t_1) / ‖w‖
        u = w / np.linalg.norm(w)
        q = c + (c2 - c1) / np.linalg.norm(w) * u    # H_1에서 법선 방향
        assert abs(float(q @ w) - c2) < 1e-9         # q는 H_2 위
        assert abs(np.linalg.norm(q - c)
                   - gap / np.linalg.norm(w)) < 1e-12


# ── 예시 값 · 데모 ──────────────────────────────────────────────────────
def test_example_values_are_neutral():
    w, b = m.EXAMPLE_W, m.EXAMPLE_B
    assert np.all(w == w[0])                         # 중요도 주장 없음
    z, p, _ = m.decide(np.full(m.D, 0.5), w, b)
    assert abs(float(z)) < 1e-12 and abs(float(p) - 0.5) < 1e-12
    assert np.all((m.EXAMPLE_X >= 0.0) & (m.EXAMPLE_X <= 1.0))
    assert m.EXAMPLE_X.shape == (m.D,)


def run_main():
    """데모 출력을 문자열로 받는다."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        m.main()
    return buf.getvalue()


def test_demo_output_format_and_truth():
    out = run_main()
    assert out == run_main()                         # 결정적
    sec, cur = {}, None
    for line in out.splitlines():
        if line.startswith("=== ") and line.endswith(" ==="):
            cur = line[4:-4]
            sec[cur] = []
        else:
            assert cur is not None, line
            sec[cur].append(line)
    assert list(sec) == ["decision", "logit"]
    for name, lines in sec.items():
        assert 1 <= len(lines) <= 12, (name, len(lines))
        assert all(len(s) <= 64 for s in lines), name
        assert "예시" in lines[0] and "합성" in lines[0], name
    assert "정확도" not in out and "%" not in out
    # 출력의 판정은 실제로 계산한 판정과 같다
    z, p, name = m.decide(m.EXAMPLE_X, m.EXAMPLE_W, m.EXAMPLE_B)
    assert f"판정 {name}" in out
    assert f"z = {float(z):+.4f}" in out
    assert f"σ(z) = {float(p):.4f}" in out
    assert "decision 구간의 판정과 같음: 예" in out


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print(f"  {name}")
    print("ok")
