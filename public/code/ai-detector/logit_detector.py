#!/usr/bin/env python3
"""Fact Maze AI 생성 이미지 탐지 — 9개 특성 점수의 로지스틱 판정.

포트폴리오 TECH NOTES(ai-detector)의 '9개 특성 점수와 시그모이드 판정'에
적힌 최종 판정 단계를 Python 3 + NumPy로 다시 구현한 코드입니다.
포트폴리오를 위해 새로 쓴 구현이며, Fact Maze 서비스의 원본 코드가
아닙니다.

    python3 -I logit_detector.py         # 예시 특성 벡터 하나로 판정 과정 출력
    python3 -I test_logit_detector.py    # 단위 테스트

처리 흐름 (식 번호는 포트폴리오 페이지의 번호)
    x ∈ [0, 1]^9 ─ 선형 결합 → z = Σ w_i·x_i + b                 식 (1)
    z ─ 시그모이드 → P(AI) = σ(z)                                식 (2)
    P ─ 경계 θ_1 · θ_2 → LIKELY_REAL · UNCERTAIN · LIKELY_AI     식 (3)
    θ_k ─ σ⁻¹ → t_k, z와 t_k만 비교해도 같은 판정 (exp 불필요)    식 (4) ~ (6)

자료에 있는 것: 9개 점수의 이름과 순서(x_1 traceScore … x_9 metadataScore),
[0, 1] 정규화, '선형 결합 + 시그모이드 활성화 함수', 가중치 w_1~w_9와 bias,
logit 계산, P(AI) = σ(logit), 0~35% → LIKELY_REAL, 그 위로 UNCERTAIN과
LIKELY_AI(또는 CONFIRMED_AI).
예시 값 · 이 구현의 선택(자료에 없어 코드를 돌리려고 고른 것): 가중치 w_i와
bias b의 값, UNCERTAIN/LIKELY_AI 경계 θ_2, 35% 경계를 LIKELY_REAL에 넣는
것(P ≤ θ_1), logit 영역 판정과 경계 초평면 계산(식 4 ~ 6).
구현하지 않은 것: 9개 점수를 만드는 특성 추출 · 정규화(자료에 정확한 식이
없어 정규화된 점수를 입력으로 받음), CONFIRMED_AI를 따로 가르는 기준,
SGDClassifier 온라인 학습과 판정 가중치의 연결, 외부 교차 검증.
데모의 특성 벡터는 합성 예시이며 실제 이미지에서 뽑은 값이 아닙니다.
이 코드는 탐지 정확도를 평가하지 않습니다.
"""
import math

import numpy as np

# ── 상수 ────────────────────────────────────────────────────────────────
# 특성 점수 9개 — 이름과 순서는 TECH NOTES의 x_1 … x_9
FEATURES = (
    "traceScore",        # x_1 ┐
    "anisoScore",        # x_2 ├ Sobel 그라디언트 · 공분산
    "gradStdScore",      # x_3 ┘
    "elaScore",          # x_4  재압축 오차 (ELA)
    "dctHighScore",      # x_5  고주파 에너지 (DCT)
    "prnu_kurtScore",    # x_6  센서 노이즈 첨도 (PRNU)
    "ganArtifactScore",  # x_7 ┐ 생성 모델 흔적
    "diffusionScore",    # x_8 ┘
    "metadataScore",     # x_9  EXIF · 소프트웨어 정보
)
D = len(FEATURES)                            # 특성 차원 d = 9

# 판정 B_k — k = 넘은 경계 수. CONFIRMED_AI는 기준이 자료에 없어
# LIKELY_AI 구간에 함께 둔다(따로 가르지 않음).
BANDS = ("LIKELY_REAL", "UNCERTAIN", "LIKELY_AI")

THETA_REAL = 0.35   # θ_1 — 0~35% → LIKELY_REAL (TECH NOTES)
THETA_AI = 0.65     # θ_2 — 예시 값 (자료에 없음, 0.5를 사이에 두고 θ_1과 대칭)

# 데모 전용 — 예시 값 (실제 가중치 · bias는 자료에 없음).
# 가중치를 모두 같게 둔 것은 9개 점수 사이의 중요도에 대해 아무것도
# 주장하지 않으려는 선택이다. b = −4.5이면 모든 x_i = 0.5일 때 z = 0.
EXAMPLE_W = np.ones(D)
EXAMPLE_B = -4.5
# 합성 예시 특성 벡터 — 실제 이미지에서 뽑은 값이 아님
EXAMPLE_X = np.array([0.46, 0.38, 0.52, 0.31, 0.44, 0.57, 0.36, 0.41, 0.10])


# ── 입력 검사 ───────────────────────────────────────────────────────────
def check_inputs(x, w, b):
    """x ∈ [0, 1]^9 (이미지 n장이면 (n, 9)), w ∈ ℝ^9, b 유한 — 아니면 거부."""
    x = np.asarray(x, dtype=float)
    w = np.asarray(w, dtype=float)
    b = float(b)
    if x.ndim not in (1, 2) or x.shape[-1] != D or w.shape != (D,):
        raise ValueError(f"특성 점수 · 가중치는 {D}개씩이어야 합니다")
    if not np.all((x >= 0.0) & (x <= 1.0)):  # NaN도 여기서 걸린다
        raise ValueError("특성 점수는 [0, 1]로 정규화된 값이어야 합니다")
    if not (np.all(np.isfinite(w)) and math.isfinite(b)):
        raise ValueError("가중치 · bias는 유한한 실수여야 합니다")
    return x, w, b


def check_thresholds(theta_1, theta_2):
    """0 < θ_1 < θ_2 < 1 — 세 판정 구간이 모두 비어 있지 않게."""
    if not 0.0 < theta_1 < theta_2 < 1.0:
        raise ValueError("경계는 0 < θ_1 < θ_2 < 1 이어야 합니다")


def check_probability(p):
    """P ∈ [0, 1] — NaN이 조용히 LIKELY_REAL(k = 0)로 가지 않게 거부."""
    p = np.asarray(p, dtype=float)
    if not np.all((p >= 0.0) & (p <= 1.0)):  # NaN도 여기서 걸린다
        raise ValueError("확률 P는 [0, 1] 안의 값이어야 합니다")
    return p


# ── Algorithm 1 · 9개 특성 점수의 로지스틱 판정 ──────────────────────────
# [region:decide]
def sigmoid(z):
    """식 (2) σ(z) = 1 / (1 + e^(−z)) — |z|가 커도 exp가 넘치지 않는 꼴."""
    z = np.asarray(z, dtype=float)
    e = np.exp(-np.abs(z))                    # 0 < e ≤ 1
    return np.where(z >= 0, 1.0 / (1.0 + e), e / (1.0 + e))


def logit(x, w, b):
    """식 (1) z = Σ w_i·x_i + b.  x: (9,) 또는 (n, 9) — 이미지 n장."""
    x, w, b = check_inputs(x, w, b)           # x ∉ [0, 1]^9 이면 거부
    return x @ w + b                          # 이미지당 곱-누산 9번


def band_index(p, theta_1=THETA_REAL, theta_2=THETA_AI):
    """식 (3) k = [P > θ_1] + [P ≥ θ_2] — 넘은 경계 수, 판정은 BANDS[k]."""
    check_thresholds(theta_1, theta_2)
    p = check_probability(p)                  # NaN · [0, 1] 밖이면 거부
    return (p > theta_1).astype(int) + (p >= theta_2).astype(int)


def decide(x, w, b, theta_1=THETA_REAL, theta_2=THETA_AI):
    """판정: (z, P(AI), 판정 이름). 0 ≤ P ≤ θ_1(35%) → LIKELY_REAL."""
    z = logit(x, w, b)
    p = sigmoid(z)
    k = band_index(p, theta_1, theta_2)
    return z, p, np.asarray(BANDS)[k]
# [end:decide]


# ── Algorithm 2 · logit 영역 판정과 경계 초평면 ──────────────────────────
# [region:logitband]
def prob_to_logit(theta):
    """식 (4) t = σ⁻¹(θ) = ln(θ / (1 − θ)),  0 < θ < 1."""
    if not 0.0 < theta < 1.0:
        raise ValueError("확률 경계는 0과 1 사이여야 합니다")
    return math.log(theta / (1.0 - theta))


def decide_by_logit(x, w, b, theta_1=THETA_REAL, theta_2=THETA_AI):
    """식 (5) σ가 순증가 → P 대신 z를 t_k와 비교, exp 없이 같은 판정."""
    check_thresholds(theta_1, theta_2)
    t1, t2 = prob_to_logit(theta_1), prob_to_logit(theta_2)  # x와 무관
    z = logit(x, w, b)                                        # 식 (1)
    k = (z > t1).astype(int) + (z >= t2).astype(int)          # 식 (5)
    return np.asarray(BANDS)[k]


def boundary_levels(b, theta_1=THETA_REAL, theta_2=THETA_AI):
    """식 (6) 경계 초평면 H_k: w·x = c_k 의 우변 c_k = t_k − b (k = 1, 2).

    두 초평면은 법선 w가 같아 평행하고, UNCERTAIN은 그 사이의 띠다.
    """
    check_thresholds(theta_1, theta_2)
    return tuple(prob_to_logit(t) - float(b) for t in (theta_1, theta_2))
# [end:logitband]


# ── 데모 ────────────────────────────────────────────────────────────────
def _interval(v, lo, hi, var, lo_name, hi_name):
    """v가 어느 구간인지 'z ≤ t_1' 꼴로 — 판정 규칙(식 3 · 5)과 같은 등호."""
    if v <= lo:
        return f"{var} ≤ {lo_name}"
    if v < hi:
        return f"{lo_name} < {var} < {hi_name}"
    return f"{var} ≥ {hi_name}"


def _weights_text(w):
    """가중치 설명 한 줄 — 모두 같으면 한 값으로, 아니면 벡터 그대로."""
    if np.all(w == w[0]):
        return f"w_1 = … = w_9 = {w[0]:g}"
    return "w = (" + ", ".join(f"{v:g}" for v in w) + ")"


def main():
    """예시 특성 벡터 하나로 판정 과정을 '=== 구간 ===' 머리마다 출력한다."""
    x, w, b = EXAMPLE_X, EXAMPLE_W, EXAMPLE_B
    th1, th2 = THETA_REAL, THETA_AI
    z, p, name = decide(x, w, b, th1, th2)
    z, p, s = float(z), float(p), float(x @ w)      # s = Σ w_i·x_i
    sign = "-" if b < 0 else "+"

    print("=== decision ===")
    print("[예시] 합성 특성 벡터 x — 실제 이미지에서 뽑은 값 아님")
    print(f"{_weights_text(w)}, b = {b:g} — 예시 값 (자료에 없음)")
    for i in range(0, D, 2):
        cols = [f"x_{j + 1} {FEATURES[j]:<16} {x[j]:.2f}"
                for j in range(i, min(i + 2, D))]
        print("   ".join(cols))
    print(f"z = Σ w_i·x_i + b = {s:.4f} {sign} {abs(b):.4f} = {z:+.4f}")
    print(f"P(AI) = σ(z) = {p:.4f}  →  "
          f"{_interval(p, th1, th2, 'P', 'θ_1', 'θ_2')}")
    print(f"판정 {name}  (θ_1 = {th1:g} 문서 값 · θ_2 = {th2:g} 예시 값)")

    print("=== logit ===")
    t1, t2 = prob_to_logit(th1), prob_to_logit(th2)
    c1, c2 = boundary_levels(b, th1, th2)
    name_z = decide_by_logit(x, w, b, th1, th2)
    print("[예시] 같은 합성 벡터를 logit 영역에서 판정 — exp 없이")
    print(f"t_1 = ln(θ_1/(1−θ_1)) = {t1:+.4f}   θ_1 = {th1:g} (문서)")
    print(f"t_2 = ln(θ_2/(1−θ_2)) = {t2:+.4f}   θ_2 = {th2:g} (예시 값)")
    print(f"z = {z:+.4f}  →  {_interval(z, t1, t2, 'z', 't_1', 't_2')}"
          f"  →  {name_z}")
    print(f"decision 구간의 판정과 같음: {'예' if name_z == name else '아니오'}")
    print("초평면 H_k: Σ w_i·x_i = c_k,  c_k = t_k − b  (w, b 예시 값)")
    print(f"c_1 = {c1:.4f}   c_2 = {c2:.4f}")
    side = {0: "H_1의 LIKELY_REAL 쪽", 1: "H_1 · H_2 사이 띠",
            2: "H_2의 LIKELY_AI 쪽"}
    k = int(s > c1) + int(s >= c2)
    print(f"예시 Σ w_i·x_i = {s:.4f}  →  "
          f"{_interval(s, c1, c2, 'Σ', 'c_1', 'c_2')}  →  {side[k]}")


if __name__ == "__main__":
    main()
