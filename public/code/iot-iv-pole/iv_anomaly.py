#!/usr/bin/env python3
"""INFU RETRO 수액 이상 탐지 — 칼만 필터 · 기준 유속 자가측정 · 4×4 패턴 CNN.

포트폴리오 TECH NOTES(iot-iv-pole)와 논문 「상태 패턴 분석 기반 수액 이상
감지 알고리즘」에 적힌 방법을 Python 3 + NumPy로 다시 구현한 코드입니다.
포트폴리오를 위해 새로 쓴 구현이며, 기기 펌웨어(ESP32 · TensorFlow Lite
Micro)의 원본 코드가 아닙니다.

    python3 -I iv_anomaly.py         # 합성 데이터 데모 (몇 초)
    python3 -I test_iv_anomaly.py    # 단위 테스트

처리 흐름 (식 번호는 포트폴리오 페이지의 번호)
    z(t) ─ 칼만 필터 → Ŵ(t) ─ 기준 유속 자가측정 → v_n          식 (1)
    Ŵ(t) ─ 차분 → v(t) ─ 상대 편차 r(t) ─ 허용 오차 τ → s(t)    식 (2) · (3)
    s(t) ─ 연속 16개 → 4×4 패턴 S                              식 (4)
    S ─ 경량 CNN(파라미터 659개) → 정상 · 급속 · 폐색           식 (5) ~ (7)

자료에 있는 것: 1초 측정 주기, 식 (1) · (2), 비현실적인 v_n의 기각과 재측정,
3단계 부호, 16개 상태와 4×4 배열, CNN 층 구성(Conv2D 3×3 필터 8개 →
MaxPooling 2×2 → Dense 16 → Dense 3 → Softmax), 클래스 이름(정상 · 급속 ·
폐색).
예시 값 · 이 구현의 선택(자료에 없어 코드를 돌리려고 고른 것): 칼만 상태
모델(random walk)과 Q · R · P_0, 자가측정 시간 T와 대기 t_w, 허용 범위
[V_MIN, V_MAX], 허용 오차 τ와 경계 |r| = τ의 처리, 은닉층 활성화(ReLU),
학습 방법과 가중치, 합성 데이터의 유속 · 방울 · 잡음 · 흔들림.
데모의 모든 무게 신호와 학습 패턴은 이 코드가 만든 합성 데이터이며, 원
프로젝트의 마네킹 실험 · 가상환경 실험 데이터가 아닙니다.
"""
import numpy as np

# ── 상수 ────────────────────────────────────────────────────────────────
DT = 1.0                     # 측정 주기 Δt [s] — 1초마다 무게 측정 (TECH NOTES)
WINDOW, SIDE = 16, 4         # 연속 16개 상태 → 4×4 패턴 (TECH NOTES)
CLASSES = ("정상", "급속", "폐색")

Q_PROC = 1e-3                # 칼만 과정 잡음 분산 Q [g²] — 예시 값
R_MEAS = 1e-2                # 칼만 측정 잡음 분산 R [g²] — 예시 값
P_INIT = 1.0                 # 칼만 초기 오차 분산 P_0 [g²] — 예시 값
T_SETTLE = 60                # 기준 유속 자가측정 시간 T [s] — 예시 값
T_WARM = 10                  # 필터 수렴 대기 t_w [s] — 예시 값
V_MIN, V_MAX = 0.01, 0.5     # 그럴듯한 v_n 범위 [g/s] (36 ~ 1800 mL/h) — 예시 값
TAU = 0.5                    # 허용 오차 τ — 예시 값

# 합성 데이터 전용 (실측 값 아님)
DROP_G = 0.05                # 한 방울 무게 [g] (20 gtt/mL 세트 가정) — 예시 값
DRIP_SHAPE = 4.0             # 방울 간격 Gamma 형상 모수(클수록 규칙적) — 예시 값
NOISE_G = 0.03               # 로드셀 측정 잡음 표준편차 [g] — 예시 값
BAG_G = 500.0                # 500 mL 수액백 내용물 ≈ 500 g


# ── Algorithm 1 · 칼만 필터와 기준 유속 자가측정 ─────────────────────────
# [region:baseline]
def kalman_filter(z, q=Q_PROC, r=R_MEAS, p0=P_INIT):
    """칼만 필터: W(t) = W(t−1) + η, z(t) = W(t) + ε (예시). z: (..., n)."""
    z = np.asarray(z, dtype=float)
    w = np.empty(z.shape)
    w[..., 0] = z[..., 0]                     # Ŵ(0) ← z(0)
    p = p0
    for t in range(1, z.shape[-1]):
        p = p + q                             # 예측: P⁻ = P + Q
        k = p / (p + r)                       # 칼만 이득 K_t
        w[..., t] = w[..., t - 1] + k * (z[..., t] - w[..., t - 1])
        p = (1.0 - k) * p                     # 갱신: P = (1 − K_t) P⁻
    return w


def self_calibrate(w, T=T_SETTLE, t_w=T_WARM, v_min=V_MIN, v_max=V_MAX):
    """식 (1) 기준 유속 자가측정 → (v_n, 감시 시작 시각, 시도 기록)."""
    attempts, t0 = [], t_w                    # t_w: 양 끝 필터 지연을 같게
    while t0 + T < len(w):
        v_n = (w[t0] - w[t0 + T]) / (T * DT)  # (W_I − W_f) / T
        ok = bool(v_min <= v_n <= v_max)
        attempts.append((t0, float(v_n), ok))
        if ok:
            return float(v_n), t0 + T, attempts
        t0 += T                               # 기각 → 다음 T초 재측정
    return None, None, attempts               # 실패: 채택된 창 없음
# [end:baseline]


def steady_state_gain(q=Q_PROC, r=R_MEAS):
    """정상상태 칼만 이득 K_∞ (P⁻ = (Q + √(Q² + 4QR)) / 2 의 닫힌 해)."""
    p_prior = (q + np.sqrt(q * q + 4.0 * q * r)) / 2.0
    return p_prior / (p_prior + r)


# ── Algorithm 2 · 3단계 상태 부호화와 4×4 패턴 ──────────────────────────
# [region:encode]
def encode_states(w, v_n, tau=TAU):
    """식 (2) · (3): Ŵ(t) → v(t) → r(t) → s(t) ∈ {−1, 0, +1}.

    s[..., t]는 시각 t의 상태. t = 0은 직전 무게가 없어 0으로 둔다.
    """
    if not v_n > 0:
        raise ValueError("기준 유속 v_n은 0보다 커야 합니다")
    v = (w[..., :-1] - w[..., 1:]) / DT       # v(t) = (Ŵ(t−1) − Ŵ(t)) / Δt
    r = (v - v_n) / v_n                       # 식 (2) 상대 편차 r(t)
    s = np.zeros(np.shape(w), dtype=np.int8)
    s[..., 1:][r < -tau] = -1                 # 식 (3) 느림
    s[..., 1:][r > tau] = +1                  # 식 (3) 빠름
    return s


def fold_pattern(s, t):
    """식 (4): 시각 t에서 끝나는 연속 16개 상태를 4×4로 접는다(행 우선).

    S[i, j] = s(t − 15 + 4i + j),  i, j ∈ {0, 1, 2, 3},  t ≥ 16
    """
    if t < WINDOW:                            # s(0)은 차분이 없는 자리
        raise ValueError("t ≥ 16이어야 창이 s(1)부터 채워집니다")
    win = s[..., t + 1 - WINDOW: t + 1]
    return win.reshape(win.shape[:-1] + (SIDE, SIDE))
# [end:encode]


# ── Algorithm 3 · 4×4 패턴 경량 CNN (NumPy forward / backward) ──────────
def init_params(rng):
    """He 초기화. 모양은 Keras 관례(kernel: kh×kw×in×out, Dense: in×out)."""
    def he(shape, fan_in):
        return rng.normal(0.0, np.sqrt(2.0 / fan_in), shape)
    return {"Kc": he((3, 3, 1, 8), 9), "bc": np.zeros(8),
            "W1": he((32, 16), 32), "b1": np.zeros(16),
            "W2": he((16, 3), 16), "b2": np.zeros(3)}


def param_breakdown(params):
    """식 (7): 실제 가중치 배열 크기로 층별 파라미터 수를 센다."""
    return {"Conv2D": params["Kc"].size + params["bc"].size,
            "Dense16": params["W1"].size + params["b1"].size,
            "Dense3": params["W2"].size + params["b2"].size}


def mac_count(params):
    """판정 1회의 곱-누산(MAC) 수. 합성곱은 16칸마다 커널 3×3×1×8 전체."""
    return (SIDE * SIDE * params["Kc"].size
            + params["W1"].size + params["W2"].size)


def im2col(S):
    """(N, 4, 4) → (N, 16, 9): 칸마다 3×3 이웃, 바깥은 0(same padding)."""
    P = np.pad(S, ((0, 0), (1, 1), (1, 1)))
    cols = [P[:, a:a + SIDE, b:b + SIDE] for a in range(3) for b in range(3)]
    return np.stack(cols, axis=-1).reshape(len(S), SIDE * SIDE, 9)


# [region:cnn]
def forward(params, S):
    """식 (5) · (6): 패턴 S (N, 4, 4) → 클래스 확률 p (N, 3)."""
    n = len(S)
    X = im2col(np.asarray(S, dtype=float))           # (N, 16, 9)
    H = X @ params["Kc"].reshape(9, 8) + params["bc"]  # Conv2D 3×3, 8개
    A = np.maximum(H, 0.0)                           # ReLU (예시) 4×4×8
    blocks = A.reshape(n, 2, 2, 2, 2, 8)             # (N, I, di, J, dj, C)
    M = blocks.max(axis=(2, 4))                      # MaxPool 2×2 → 2×2×8
    f = M.reshape(n, 32)                             # Flatten → 32
    G = f @ params["W1"] + params["b1"]
    h = np.maximum(G, 0.0)                           # Dense(16) + ReLU
    z = h @ params["W2"] + params["b2"]              # Dense(3)
    e = np.exp(z - z.max(axis=1, keepdims=True))
    p = e / e.sum(axis=1, keepdims=True)             # Softmax
    return p, (X, H, A, f, G, h)                     # 확률, 역전파용 cache


def classify(params, S):
    """패턴 하나 또는 여러 개 → 클래스 이름."""
    p, _ = forward(params, np.reshape(S, (-1, SIDE, SIDE)))
    return [CLASSES[k] for k in p.argmax(axis=1)]
# [end:cnn]


def loss_and_grads(params, S, y):
    """교차 엔트로피 손실과 모든 파라미터의 기울기(손으로 쓴 역전파)."""
    n = len(S)
    p, (X, H, A, f, G, h) = forward(params, S)
    loss = -np.mean(np.log(p[np.arange(n), y] + 1e-12))
    dz = p.copy()
    dz[np.arange(n), y] -= 1.0
    dz /= n
    g = {"W2": h.T @ dz, "b2": dz.sum(axis=0)}
    dG = (dz @ params["W2"].T) * (G > 0)
    g["W1"], g["b1"] = f.T @ dG, dG.sum(axis=0)
    dM = (dG @ params["W1"].T).reshape(n, 2, 2, 8)
    # MaxPool 역전파: 2×2 블록에서 최댓값 자리 하나로만 기울기를 보낸다
    blk = A.reshape(n, 2, 2, 2, 2, 8).transpose(0, 1, 3, 5, 2, 4)
    blk = blk.reshape(n, 2, 2, 8, 4)
    onehot = np.eye(4)[blk.argmax(axis=-1)]          # (N, 2, 2, 8, 4)
    dA = (onehot * dM[..., None]).reshape(n, 2, 2, 8, 2, 2)
    dA = dA.transpose(0, 1, 4, 2, 5, 3).reshape(n, SIDE * SIDE, 8)
    dH = dA * (H > 0)
    g["Kc"] = (X.reshape(-1, 9).T @ dH.reshape(-1, 8)).reshape(3, 3, 1, 8)
    g["bc"] = dH.sum(axis=(0, 1))
    return loss, g


def train(params, S, y, steps=300, lr=0.01, b1=0.9, b2=0.999):
    """전체 배치 Adam — 방법 · 횟수 · 학습률 모두 예시.

    params를 제자리에서 갱신하고 단계별 손실 기록을 돌려준다.
    """
    m = {k: np.zeros_like(v) for k, v in params.items()}
    u = {k: np.zeros_like(v) for k, v in params.items()}
    history = []
    for it in range(1, steps + 1):
        loss, g = loss_and_grads(params, S, y)
        history.append(loss)
        for k in params:
            m[k] = b1 * m[k] + (1 - b1) * g[k]
            u[k] = b2 * u[k] + (1 - b2) * g[k] ** 2
            m_hat, u_hat = m[k] / (1 - b1 ** it), u[k] / (1 - b2 ** it)
            params[k] -= lr * m_hat / (np.sqrt(u_hat) + 1e-8)
    return history


# ── 합성 데이터 (이 코드가 만든 예시 신호 — 실측 · 원 프로젝트 데이터 아님) ──
def shake_offset(n, t_s, amp, freq, decay=2.0):
    """순간 흔들림이 무게에 더하는 감쇠 진동 [g] (모양 · 크기 모두 예시)."""
    t = np.arange(n) - np.asarray(t_s, dtype=float)[..., None]
    wave = np.sin(2.0 * np.pi * np.asarray(freq)[..., None] * t)
    env = np.exp(-np.clip(t, 0.0, None) / decay) * (t >= 0)
    return np.asarray(amp)[..., None] * env * wave


def simulate_weights(rate, rng, offset=0.0):
    """초당 유속 rate (..., n) [g/s] → 로드셀 원 무게 z (..., n) [g].

    누적 유량이 Gamma 갱신 과정의 문턱을 넘을 때마다 방울이 하나 떨어진다
    (방울 이산성 · 간격이 조금씩 흔들리는 점적). 여기에 offset(흔들림 ·
    손이 닿음)과 측정 잡음을 더한다. 모양 · 값 모두 예시.
    """
    rate = np.asarray(rate, dtype=float)
    vol = np.zeros(rate.shape)                         # 누적 유량 [방울]
    vol[..., 1:] = np.cumsum(rate[..., 1:], axis=-1) * DT / DROP_G
    flat = vol.reshape(-1, vol.shape[-1])
    m = int(flat.max() * 1.3) + 50
    gaps = rng.gamma(DRIP_SHAPE, 1.0 / DRIP_SHAPE, (len(flat), m))
    marks = np.cumsum(gaps, axis=1)                    # 방울이 떨어지는 문턱
    assert np.all(marks[:, -1] > flat[:, -1])
    fallen = np.stack([np.searchsorted(mk, v, side="right")
                       for mk, v in zip(marks, flat)]).reshape(vol.shape)
    true_w = BAG_G - DROP_G * fallen
    return true_w + offset + rng.normal(0.0, NOISE_G, vol.shape)


def synthetic_dataset(n_per_class, rng, n_mon=40):
    """라벨이 분명한 합성 4×4 패턴: 정상(흔들림 포함) · 급속 · 폐색.

    각 표본은 t_w + T초 자가측정 뒤 n_mon초 감시 구간을 갖고, 마지막 16개
    상태를 패턴으로 쓴다. 이상 구간은 마지막 창의 8 ~ 15칸에 걸친다.
    """
    n = T_WARM + T_SETTLE + n_mon + 1
    N, t_end = 3 * n_per_class, n - 1
    y = np.repeat(np.arange(3), n_per_class)
    base = rng.uniform(0.06, 0.20, N)                  # 정상 유속 [g/s]
    onset = rng.integers(t_end - 14, t_end - 6, N)     # 이상 시작 시각
    mult = np.select([y == 1, y == 2],
                     [rng.uniform(1.8, 3.0, N), rng.uniform(0.0, 0.3, N)],
                     default=1.0)
    t = np.arange(n)
    rate = base[:, None] * np.where(t >= onset[:, None], mult[:, None], 1.0)
    amp = np.where(rng.random(N) < 0.5, rng.uniform(0.5, 3.0, N), 0.0)
    shake = shake_offset(n, rng.integers(t_end - 15, t_end - 2, N), amp,
                         rng.uniform(0.2, 0.45, N))
    w = kalman_filter(simulate_weights(rate, rng, shake))
    S = np.empty((N, SIDE, SIDE), dtype=np.int8)
    for i in range(N):
        v_n, _, _ = self_calibrate(w[i])
        assert v_n is not None, "합성 정상 유속은 허용 범위 안이어야 함"
        S[i] = fold_pattern(encode_states(w[i], v_n), t_end)
    return S, y


# ── 데모 시나리오 (합성 데이터) ─────────────────────────────────────────
DEMO = {                            # 시각 [s] · 배율 — 모두 예시
    "rate": 0.10,                   # 설정 유속 [g/s] ≈ 360 mL/h
    "press": (0, 15, 40.0),         # 거치 중 손이 닿음: [0, 15) s, +40 g
    "shake": (150, 1.5, 0.3),       # 흔들림: 시작 s, 진폭 [g], 주파수 [Hz]
    "rapid": (190, 215, 2.5),       # 급속: [시작, 끝) s, 유속 ×2.5
    "occlusion": (240, 0.05),       # 폐색: 시작 s, 유속 ×0.05
    "n": 270,                       # 전체 길이 [s]
}
DEMO_WINDOWS = (("흔들림", 160), ("급속", 203), ("폐색", 253))  # 창 끝 시각
DEMO_ONSETS = (DEMO["shake"][0], DEMO["rapid"][0], DEMO["occlusion"][0])


def demo_trace(rng):
    """시간축 하나에 거치 · 흔들림 · 급속 · 폐색을 차례로 넣은 합성 무게."""
    d, n = DEMO, DEMO["n"]
    t = np.arange(n)
    rate = np.full(n, d["rate"])
    r0, r1, k = d["rapid"]
    rate[(t >= r0) & (t < r1)] *= k
    rate[t >= d["occlusion"][0]] *= d["occlusion"][1]
    p0, p1, extra = d["press"]
    offset = np.where((t >= p0) & (t < p1), extra, 0.0)
    offset = offset + shake_offset(n, *d["shake"])
    return simulate_weights(rate, rng, offset)


def run_demo(seed=0):
    """데모 전체를 계산해 결과를 dict로 돌려준다(출력은 main에서).

    데모 신호와 학습 데이터는 seed 하나에서 갈라낸 서로 독립인 난수열을 쓴다.
    """
    rng_demo, rng_train = map(np.random.default_rng,
                              np.random.SeedSequence(seed).spawn(2))
    w = kalman_filter(demo_trace(rng_demo))
    v_n, t_ready, attempts = self_calibrate(w)
    if v_n is None:
        raise RuntimeError("데모 신호에서 기준 유속을 정하지 못했습니다")
    s = encode_states(w, v_n)
    patterns = [(name, t, fold_pattern(s, t)) for name, t in DEMO_WINDOWS]
    S_train, y_train = synthetic_dataset(300, rng_train)
    params = init_params(rng_train)
    history = train(params, S_train, y_train)
    labels = classify(params, np.stack([P for _, _, P in patterns]))
    return {"v_n": v_n, "t_ready": t_ready, "attempts": attempts,
            "patterns": patterns, "labels": labels, "params": params,
            "history": history, "n_train": len(y_train)}


def _grid_rows(P):
    """4×4 패턴 → 화면용 문자열 4줄(−1 · 0 · +1을 같은 폭으로)."""
    return [" ".join(f"{int(x):+d}" if x else " 0" for x in row) for row in P]


def main():
    """데모를 실행해 '=== 구간 ===' 머리마다 결과를 출력한다."""
    out = run_demo()
    print("=== baseline ===")
    print(f"합성 데이터 · 500 mL 백 · 설정 유속 {DEMO['rate']:.3f} g/s (예시)")
    print(f"칼만 정상상태 이득 K∞ = {steady_state_gain():.3f} (Q, R 예시 값)")
    for k, (t0, v, ok) in enumerate(out["attempts"], 1):
        verdict = "채택" if ok else "기각(범위 밖)"
        span = f"t={t0}–{t0 + T_SETTLE} s"
        print(f"시도 {k}  {span:<12} v_n = {v:.3f} g/s → {verdict}")
    print(f"허용 범위 [{V_MIN}, {V_MAX}] g/s · T = {T_SETTLE} s (예시 값)")
    print(f"감시 시작 t = {out['t_ready']} s")

    print("=== pattern ===")
    print(f"합성 데이터 · τ = {TAU} (예시) · 16개 상태 → 4×4 행 우선")
    for tag, (nm, t, _), t_on in zip("abc", out["patterns"], DEMO_ONSETS):
        print(f"({tag}) {nm} {t_on} s 시작 · 창 t = {t - WINDOW + 1}–{t} s")
    print("   ".join(f"({tag})".ljust(11) for tag in "abc").rstrip())
    grids = [_grid_rows(P) for _, _, P in out["patterns"]]
    for rows in zip(*grids):
        print("   ".join(rows))

    print("=== cnn ===")
    pb = param_breakdown(out["params"])
    print("파라미터 (실제 가중치 배열 크기로 계산)")
    print(f"Conv2D 3×3×1×8 + 8 = {pb['Conv2D']:>3}")
    print(f"Dense  32×16 + 16  = {pb['Dense16']:>3}")
    print(f"Dense  16×3 + 3    = {pb['Dense3']:>3}")
    print(f"합계               = {sum(pb.values()):>3}")
    kc, w1, w2 = (out["params"][k].size for k in ("Kc", "W1", "W2"))
    print(f"판정 1회 곱-누산 {SIDE * SIDE}×{kc} + {w1} + {w2}"
          f" = {mac_count(out['params'])}")
    print(f"판정 (합성 패턴 {out['n_train']}개로 학습한 예시 가중치)")
    print("(단일 시점 경보 = s(t) ≠ 0인 칸 수, 현재 상태만 보는 판정)")
    for tag, (nm, _, P), lab in zip("abc", out["patterns"], out["labels"]):
        alarms = int(np.count_nonzero(P))
        print(f"({tag}) {nm}: 단일 시점 경보 {alarms:>2}칸 → CNN {lab}")


if __name__ == "__main__":
    main()
