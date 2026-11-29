#!/usr/bin/env python3
"""behavior_score.py 단위 테스트 — 외부 라이브러리 없이 plain assert로 확인합니다.

    python3 -I test_behavior_score.py    # 모두 통과하면 마지막 줄에 ok

확인하는 성질
  · 정규화: 식 (1) 그대로, 채널별 기준 배열, 범위 안이면 x ∈ [0, 1],
    범위 밖은 자르지 않음, P_max ≤ P_min 거부, 입력 모양 유지(한 채널 (T,))
  · 구간 통계: 식 (2) · (3)이 평균 · 모표준편차(1/T)와 일치,
    x ∈ [0, 1]이면 σ² ≤ μ(1 − μ) ≤ 1/4 (등호: 0과 1이 반씩)
  · DFT: FFT 진폭이 식 (4)의 직접 합과 일치, 정수 칸 사인파의 f_peak,
    상수를 더해도 f_peak 불변(DC 제외), 상수 신호 → 0, 나이퀴스트 칸,
    샘플 1개 · 2차원 입력 거부
  · 반응 지연: 계단 신호의 정확한 지연, 엄격한 부등호(x = τ는 미교차),
    자극 전 교차 무시, 자극 시각에 이미 넘음 → 0, 교차 없음 → None,
    음수 t_stimulus · 2차원 입력 거부
  · BS: 식 (9)와 일치, ∂BS/∂Latency = −w4, 무응답 → None,
    채널 평균 μ = x̄의 평균(식 8의 μ와 집계 신호가 서로 맞음)
  · 데모: 결정적(같은 seed → 같은 결과), 합성 신호가 정규화 범위 안,
    f_peak가 설정 반복에서 해상도 절반 안, Latency가 설정 지연 뒤 펄스 안,
    출력 구간마다 12줄 · 64자 이하이고 합성 · 예시 표시가 있음
"""
import contextlib
import io
import os
import re
import sys

import numpy as np

# -I(격리 모드)에서는 스크립트 폴더가 sys.path에 없으므로 직접 넣는다.
# 공개 폴더에 __pycache__를 남기지 않도록 바이트코드는 쓰지 않는다.
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import behavior_score as m  # noqa: E402


# ── 정규화 ──────────────────────────────────────────────────────────────
def test_normalize_formula():
    P = np.array([[0.0, 10.0, 40.0], [5.0, 20.0, 30.0],
                  [1.0, 2.0, 3.0], [40.0, 0.0, 20.0]])
    x = m.normalize(P, 0.0, 40.0)
    assert np.allclose(x, P / 40.0)
    assert x.shape == P.shape


def test_normalize_per_channel_bounds():
    P = np.array([[1.0, 3.0], [10.0, 30.0], [0.0, 4.0], [2.0, 2.0]])
    lo = np.array([1.0, 10.0, 0.0, 0.0])
    hi = np.array([3.0, 30.0, 8.0, 4.0])
    x = m.normalize(P, lo, hi)
    assert np.allclose(x, [[0.0, 1.0], [0.0, 1.0], [0.0, 0.5], [0.5, 0.5]])


def test_normalize_unit_range_and_no_clipping():
    rng = np.random.default_rng(0)
    P = rng.uniform(m.P_MIN, m.P_MAX, (4, 500))
    x = m.normalize(P)
    assert x.min() >= 0.0 and x.max() <= 1.0
    out = m.normalize(np.array([[-4.0, 44.0]] * 4))     # 범위 밖
    assert np.allclose(out, [[-0.1, 1.1]] * 4)          # 식 그대로, 자르지 않음


def test_normalize_keeps_input_shape():
    one = m.normalize(np.array([0.0, 20.0, 40.0]))      # 한 채널 (T,)
    assert one.shape == (3,) and np.allclose(one, [0.0, 0.5, 1.0])
    P = np.full((4, 5), 10.0)
    assert m.normalize(P).shape == (4, 5)
    assert m.normalize(P, 0.0, [20.0, 40.0, 10.0, 80.0]).shape == (4, 5)


def test_normalize_rejects_bad_bounds():
    for lo, hi in ((5.0, 5.0), (5.0, 1.0), ([0, 0, 3, 0], [1, 1, 2, 1])):
        try:
            m.normalize(np.zeros((4, 3)), lo, hi)
        except ValueError:
            continue
        raise AssertionError(f"P_max ≤ P_min인데 통과: {lo}, {hi}")


# ── 구간 통계 ───────────────────────────────────────────────────────────
def test_window_stats_match_population_moments():
    x = np.random.default_rng(1).random((4, 250))
    mu, sigma = m.window_stats(x)
    assert np.allclose(mu, x.mean(axis=1))
    assert np.allclose(sigma, x.std(axis=1, ddof=0))    # 1/T, 모표준편차
    T = x.shape[1]
    manual = np.sqrt(((x - mu[:, None]) ** 2).sum(axis=1) / T)
    assert np.allclose(sigma, manual)


def test_window_stats_bound_in_unit_interval():
    # x ∈ [0, 1]이면 σ² ≤ μ(1 − μ) ≤ 1/4 (Bhatia–Davis)
    rng = np.random.default_rng(2)
    for _ in range(200):
        x = rng.random((4, int(rng.integers(2, 60)))) ** rng.uniform(0.2, 5)
        mu, sigma = m.window_stats(x)
        assert np.all(sigma ** 2 <= mu * (1.0 - mu) + 1e-12)
        assert np.all((0.0 <= mu) & (mu <= 1.0) & (sigma <= 0.5 + 1e-12))
    half = np.array([[0.0, 1.0] * 50])                  # 0과 1이 반씩
    mu, sigma = m.window_stats(half)
    assert np.isclose(mu[0], 0.5) and np.isclose(sigma[0], 0.5)
    mu, sigma = m.window_stats(np.full((4, 9), 0.3))    # 상수 → σ = 0
    assert np.allclose(sigma, 0.0) and np.allclose(mu, 0.3)


# ── DFT 피크 주파수 ─────────────────────────────────────────────────────
def test_fft_matches_direct_dft_sum():
    # 식 (4): X(f) = Σ_{t=0}^{T−1} x(t)·e^{−j2πft/T}를 정의대로 계산
    for T in (7, 16, 250):
        x = np.random.default_rng(T).random(T)
        t = np.arange(T)
        X = np.array([np.sum(x * np.exp(-2j * np.pi * f * t / T))
                      for f in range(T)])
        mag = m.dft_magnitude(x)
        assert mag.size == T // 2 + 1
        assert np.allclose(mag, np.abs(X[:T // 2 + 1]))
        assert np.allclose(np.abs(X[1:]), np.abs(X[1:][::-1]))  # 대칭


def test_peak_frequency_of_integer_bin_sinusoid():
    T, fs = m.T_WIN, m.FS
    t = np.arange(T)
    for k in (1, 7, 10, 15, 60, T // 2 - 1):
        x = 0.5 + 0.3 * np.sin(2 * np.pi * k * t / T + 0.4)
        assert np.isclose(m.peak_frequency(x, fs), k * fs / T)


def test_peak_frequency_ignores_dc_offset():
    x = np.random.default_rng(3).random(m.T_WIN)
    f0 = m.peak_frequency(x)
    for c in (-5.0, 0.7, 100.0):                       # X(f), f ≠ 0은 불변
        assert m.peak_frequency(x + c) == f0
    mag = m.dft_magnitude(x + 100.0)
    assert int(np.argmax(mag)) == 0                     # DC를 넣으면 f = 0


def test_peak_frequency_edge_cases():
    assert m.peak_frequency(np.full(50, 0.4)) == 0.0    # 변동 없음
    alt = np.tile([1.0, 0.0], 25)                       # 나이퀴스트 칸
    assert np.isclose(m.peak_frequency(alt, 50.0), 25.0)
    for bad in (np.array([1.0]), np.zeros((4, 50))):     # 샘플 1개 · 2차원
        try:
            m.peak_frequency(bad)
        except ValueError:
            continue
        raise AssertionError("잘못된 입력인데 통과")


# ── 반응 지연 ───────────────────────────────────────────────────────────
def test_latency_of_step():
    x = np.zeros(100)
    x[37:] = 0.8
    assert np.isclose(m.response_latency(x, 25, tau=0.2, fs=50.0),
                      12 / 50.0)


def test_latency_strict_threshold_and_stimulus_window():
    x = np.zeros(100)
    x[5] = 0.9                                 # 자극 전 교차 — 무시
    x[30] = 0.2                                # x = τ — 넘은 것 아님
    x[41] = 0.21
    assert np.isclose(m.response_latency(x, 20, tau=0.2, fs=10.0), 2.1)
    y = np.full(40, 0.5)                       # 자극 시각에 이미 넘음
    assert m.response_latency(y, 10, tau=0.2) == 0.0
    assert m.response_latency(np.zeros(40), 10, tau=0.2) is None
    assert m.response_latency(y, 40, tau=0.2) is None   # 자극 뒤 샘플 없음
    for bad in ((y, -1), (np.zeros((4, 40)), 10)):      # 음수 시각 · 2차원
        try:
            m.response_latency(*bad, tau=0.2)
        except ValueError:
            continue
        raise AssertionError("잘못된 입력인데 통과")


# ── 행동 지수 BS ────────────────────────────────────────────────────────
def test_behavior_score_formula_and_slope():
    w = (2.0, 3.0, 0.5, 4.0)
    bs = m.behavior_score(0.3, 0.1, 2.0, 0.6, w)
    assert np.isclose(bs, 2 * 0.3 + 3 * 0.1 + 0.5 * 2.0 - 4 * 0.6)
    for d in (0.01, 0.1, 1.0):                 # ∂BS/∂Latency = −w4
        later = m.behavior_score(0.3, 0.1, 2.0, 0.6 + d, w)
        assert np.isclose(later - bs, -w[3] * d)
    a, b, c, dd = m.score_terms(0.3, 0.1, 2.0, 0.6, w)
    assert np.isclose(a + b + c - dd, bs)
    assert m.behavior_score(0.3, 0.1, 2.0, None, w) is None


def test_session_features_aggregation():
    rng = np.random.default_rng(4)
    P = rng.uniform(m.P_MIN, m.P_MAX, (4, m.T_WIN))
    r = m.session_features(P, m.T_STIM)
    assert np.isclose(r["mu"], r["mu_i"].mean())
    assert np.isclose(r["sigma"], r["sigma_i"].mean())
    assert np.isclose(r["mu"], r["xbar"].mean())        # 평균의 평균
    assert np.allclose(r["xbar"], m.normalize(P).mean(axis=0))
    assert np.isclose(r["bs"], m.behavior_score(r["mu"], r["sigma"],
                                                r["f_peak"], r["latency"]))


# ── 데모 (합성 데이터) ──────────────────────────────────────────────────
def test_demo_is_deterministic():
    a, b = m.run_demo(), m.run_demo()
    for s, t in zip(a, b):
        assert np.array_equal(s["P"], t["P"])
        assert (s["f_peak"], s["latency"], s["bs"]) == \
            (t["f_peak"], t["latency"], t["bs"])
    c = m.run_demo(seed=1)
    assert not np.array_equal(a[0]["P"], c[0]["P"])


def test_demo_recovers_synthetic_settings():
    res = m.FS / m.T_WIN
    for s in m.run_demo():
        assert s["P"].shape == (m.N_CH, m.T_WIN)
        assert s["x"].min() >= 0.0 and s["x"].max() <= 1.0  # 범위 안
        assert abs(s["f_peak"] - s["rate"]) <= res / 2 + 1e-9
        # 첫 누름은 정확히 delay에 시작 → τ는 펄스가 오르는 도중에 넘는다
        assert s["delay"] <= s["latency"] < s["delay"] + m.PRESS_S / 2
        # 자극 전(손만 얹은 구간)은 τ 아래 — 지연이 잡음에 끌려가지 않음
        assert s["xbar"][:m.T_STIM].max() < m.TAU
        assert s["bs"] is not None


def test_demo_output_sections_and_labels():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        m.main()
    secs = re.split(r"^=== (\w+) ===$", buf.getvalue(), flags=re.M)[1:]
    names = secs[0::2]
    assert names == ["features", "rhythm", "score"]
    for body in secs[1::2]:
        lines = body.strip("\n").split("\n")
        assert len(lines) <= 12 and max(map(len, lines)) <= 64
        assert "합성" in body and "예시" in body       # 데이터 표시


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print(f"  {name}")
    print("ok")
