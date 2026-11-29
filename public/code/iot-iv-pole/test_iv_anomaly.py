#!/usr/bin/env python3
"""iv_anomaly.py 단위 테스트 — 외부 라이브러리 없이 plain assert로 확인합니다.

    python3 -I test_iv_anomaly.py    # 모두 통과하면 마지막 줄에 ok

확인하는 성질
  · 파라미터 수 80 + 528 + 51 = 659, 곱-누산 1,712 (실제 배열 크기)
  · 칼만 필터: 상수 보존, 정상상태 이득의 닫힌 해, '필터 후 차분 = 지수평균',
    여러 줄을 한 번에 거른 결과 = 줄마다 거른 결과
  · 자가측정: 과주입 · 막힘처럼 보이는 창 기각 → 재측정 채택,
    대기 t_w로 지연 편향 제거, 실패 처리
  · 부호화: 경계(r = ±τ)는 0, v_n ≤ 0 거부, 4×4 접기는 행 우선, t ≥ 16
  · CNN: 순전파가 반복문으로 쓴 Conv2D(same) · MaxPool · Dense 참조와 일치,
    확률의 합 = 1, 역전파가 수치 미분과 일치
  · 합성 신호: 긴 구간 평균 유속이 설정 유속과 일치
  · 데모: 결정적(같은 seed → 같은 결과)이고 세 합성 시나리오를 구분
"""
import os
import sys

import numpy as np

# -I(격리 모드)에서는 스크립트 폴더가 sys.path에 없으므로 직접 넣는다.
# 공개 폴더에 __pycache__를 남기지 않도록 바이트코드는 쓰지 않는다.
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import iv_anomaly as m  # noqa: E402


def test_param_count():
    pb = m.param_breakdown(m.init_params(np.random.default_rng(0)))
    assert pb == {"Conv2D": 80, "Dense16": 528, "Dense3": 51}, pb
    assert sum(pb.values()) == 659


def test_mac_count():
    params = m.init_params(np.random.default_rng(0))
    assert m.mac_count(params) == 16 * 3 * 3 * 1 * 8 + 32 * 16 + 16 * 3 == 1712


def test_kalman_keeps_constant():
    z = np.full(50, 123.4)
    assert np.allclose(m.kalman_filter(z), z)


def test_kalman_steady_state_is_ema_of_differences():
    # 정상상태에서 ΔŴ(t) = K_∞ Δz(t) + (1 − K_∞) ΔŴ(t−1)
    z = 500.0 + np.random.default_rng(1).normal(0.0, 1.0, 300)
    dw, dz = np.diff(m.kalman_filter(z)), np.diff(z)
    k = m.steady_state_gain()
    pred = k * dz[100:] + (1.0 - k) * dw[99:-1]
    assert np.allclose(dw[100:], pred, atol=1e-9)


def test_kalman_batch_equals_rows():
    z = 500.0 + np.random.default_rng(2).normal(0.0, 1.0, (3, 80))
    batch = m.kalman_filter(z)
    assert all(np.allclose(batch[i], m.kalman_filter(z[i])) for i in range(3))


def test_kalman_slope_unbiased_on_ramp():
    t = np.arange(200)
    w = m.kalman_filter(500.0 - 0.1 * t)
    assert abs((w[-2] - w[-1]) - 0.1) < 1e-9


def test_self_calibrate_rejects_mount_disturbance():
    t = np.arange(200)
    z = 500.0 - 0.1 * t + np.where(t < 15, 40.0, 0.0)   # 손이 닿은 15초
    v_n, t_ready, attempts = m.self_calibrate(m.kalman_filter(z))
    assert [ok for _, _, ok in attempts] == [False, True]
    assert attempts[0][1] > m.V_MAX                     # 과주입처럼 보임
    assert t_ready == m.T_WARM + 2 * m.T_SETTLE
    assert abs(v_n - 0.1) < 1e-6


def test_self_calibrate_rejects_slow_then_accepts():
    # 처음 70초는 클램프가 덜 열려 거의 안 떨어짐(막힘처럼 보임) → 기각
    rate = np.where(np.arange(200) < 70, 0.002, 0.1)
    z = 500.0 - np.concatenate([[0.0], np.cumsum(rate[1:])])
    v_n, t_ready, attempts = m.self_calibrate(m.kalman_filter(z))
    assert [ok for _, _, ok in attempts] == [False, True]
    assert attempts[0][1] < m.V_MIN
    assert t_ready == m.T_WARM + 2 * m.T_SETTLE
    # 유속이 바뀐 직후 창이라 시작 끝의 필터 지연이 작아 약 3 % 낮게 나온다
    assert abs(v_n - 0.1) < 0.005, v_n


def test_warmup_cancels_filter_lag():
    w = m.kalman_filter(500.0 - 0.1 * np.arange(200))
    v_cold, _, _ = m.self_calibrate(w, t_w=0)
    v_warm, _, _ = m.self_calibrate(w)
    # 거치 시각부터 재면 끝점에만 지연이 쌓여 약 4.5 % 작게 나온다
    assert abs(v_warm - 0.1) < 0.01 * 0.1                # 1 % 이내
    assert abs(v_cold - 0.1) > 5 * abs(v_warm - 0.1)


def test_self_calibrate_gives_up_on_occlusion():
    w = m.kalman_filter(np.full(300, 500.0))            # 무게가 줄지 않음
    v_n, t_ready, attempts = m.self_calibrate(w)
    assert v_n is None and t_ready is None
    assert attempts and not any(ok for _, _, ok in attempts)


def test_encode_states_strict_threshold():
    # v_n = 0.25, 무게 차분은 이진 소수라 r(t)가 정확히 계산된다
    steps = [0.25, 0.375, 0.125, 0.0625, 0.4375, 0.625]
    w = 8.0 - np.concatenate([[0.0], np.cumsum(steps)])
    s = m.encode_states(w, 0.25, tau=0.5)
    # r = 0, +0.5(경계), −0.5(경계), −0.75, +0.75, +1.5
    assert s.tolist() == [0, 0, 0, 0, -1, 1, 1], s.tolist()


def _raises(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return True
    return False


def test_encode_rejects_nonpositive_baseline():
    w = 500.0 - 0.1 * np.arange(20)
    assert _raises(m.encode_states, w, 0.0)
    assert _raises(m.encode_states, w, -0.1)


def test_fold_pattern_row_major():
    s = np.arange(40)
    P = m.fold_pattern(s, 20)
    assert P.shape == (4, 4)
    assert P[0, 0] == 5 and P[0, 3] == 8 and P[1, 0] == 9 and P[3, 3] == 20
    assert m.fold_pattern(s, 16)[0, 0] == 1          # 첫 창은 s(1)부터
    assert _raises(m.fold_pattern, s, 15)            # s(0)은 창에 넣지 않음
    assert _raises(m.fold_pattern, s, 14)


def _naive_forward(params, S):
    """반복문으로 그대로 쓴 참조 구현(Keras Conv2D same · 상호상관 규약)."""
    Kc, bc = params["Kc"][:, :, 0, :], params["bc"]
    P = np.pad(np.asarray(S, dtype=float), 1)
    A = np.zeros((4, 4, 8))
    for i in range(4):
        for j in range(4):
            for c in range(8):
                h = bc[c] + sum(P[i + a, j + b] * Kc[a, b, c]
                                for a in range(3) for b in range(3))
                A[i, j, c] = max(h, 0.0)
    M = np.zeros((2, 2, 8))
    for I in range(2):
        for J in range(2):
            for c in range(8):
                M[I, J, c] = max(A[2 * I + di, 2 * J + dj, c]
                                 for di in range(2) for dj in range(2))
    f = M.reshape(32)                                # Flatten: (I, J, c) 순서
    h = np.maximum(f @ params["W1"] + params["b1"], 0.0)
    z = h @ params["W2"] + params["b2"]
    e = np.exp(z - z.max())
    return e / e.sum()


def test_forward_matches_naive_loops():
    rng = np.random.default_rng(4)
    params = m.init_params(rng)
    for k in ("bc", "b1", "b2"):
        params[k] = rng.normal(0.0, 0.1, params[k].shape)
    S = rng.integers(-1, 2, (6, 4, 4))
    p, _ = m.forward(params, S)
    assert np.allclose(p.sum(axis=1), 1.0) and np.all(p >= 0.0)
    for k in range(len(S)):
        assert np.allclose(p[k], _naive_forward(params, S[k]), atol=1e-12)


def test_backprop_matches_numerical_gradient():
    rng = np.random.default_rng(3)
    params = m.init_params(rng)
    for k in ("bc", "b1", "b2"):
        params[k] = rng.normal(0.0, 0.1, params[k].shape)
    S = rng.integers(-1, 2, (12, 4, 4))
    y = rng.integers(0, 3, 12)
    _, grads = m.loss_and_grads(params, S, y)
    eps = 1e-6
    for k, v in params.items():
        for idx in list(np.ndindex(v.shape))[:: max(1, v.size // 15)]:
            old = v[idx]
            v[idx] = old + eps
            lp, _ = m.loss_and_grads(params, S, y)
            v[idx] = old - eps
            lm, _ = m.loss_and_grads(params, S, y)
            v[idx] = old
            num = (lp - lm) / (2 * eps)
            assert abs(num - grads[k][idx]) < 1e-6 + 1e-4 * abs(num), (k, idx)


def test_simulated_mean_flow_matches_rate():
    # 방울 · 잡음이 있어도 긴 구간의 최소제곱 기울기는 설정 유속을 따른다
    t = np.arange(3000)
    z = m.simulate_weights(np.full(t.size, 0.1), np.random.default_rng(6))
    slope = -np.polyfit(t, z, 1)[0]
    assert abs(slope - 0.1) < 0.002, slope
    assert np.allclose(z[0], m.BAG_G, atol=0.2)           # 시작은 가득 찬 백


def test_synthetic_patterns_match_labels():
    S, y = m.synthetic_dataset(40, np.random.default_rng(5))
    assert set(np.unique(S)) <= {-1, 0, 1}
    last = S[:, 3, :].mean(axis=1)                       # 마지막 행 = 최근 4초
    assert last[y == 2].mean() < -0.5 and last[y == 1].mean() > 0.5
    assert abs(last[y == 0].mean()) < 0.2


def test_demo_is_deterministic_and_separates_scenarios():
    a, b = m.run_demo(), m.run_demo()
    assert a["v_n"] == b["v_n"] and a["labels"] == b["labels"]
    assert all(np.array_equal(a["params"][k], b["params"][k])
               for k in a["params"])
    assert [ok for _, _, ok in a["attempts"]] == [False, True]
    assert abs(a["v_n"] - m.DEMO["rate"]) < 0.02
    assert a["history"][-1] < a["history"][0]
    assert a["labels"] == ["정상", "급속", "폐색"], a["labels"]
    # 흔들림 창에도 0이 아닌 칸이 있다 — 단일 시점 임계값이면 경보가 난다
    shake = a["patterns"][0][2]
    assert np.count_nonzero(shake) > 0


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print(f"  {name}")
    print("ok")
