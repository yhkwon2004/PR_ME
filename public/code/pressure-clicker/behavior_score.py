#!/usr/bin/env python3
"""압력센서 측정 클리커 — 행동 지수(BS) 산출 파이프라인.

포트폴리오 TECH NOTES(pressure-clicker)에 적힌 '판단 알고리즘'(프로젝트
슬라이드 두 장의 수식)을 Python 3 + NumPy로 구현한 코드입니다. 포트폴리오를
위해 새로 쓴 구현이며, 원 프로젝트의 코드가 아닙니다. 센서 신호에서 지표를
계산하는 과정을 보여 주는 예시일 뿐, 발달 상태를 진단하거나 평가하지 않습니다.

    python3 -I behavior_score.py         # 합성 신호 데모 (1초 안쪽)
    python3 -I test_behavior_score.py    # 단위 테스트

처리 흐름 (식 번호는 포트폴리오 페이지의 번호)
    P_i(t) ─ 최소 · 최대 정규화 → x_i(t)                        식 (1)
    x_i(t) ─ 구간 T의 평균 · 모표준편차 → μ_i, σ_i              식 (2) · (3)
    x̄(t) ─ FFT, DC를 뺀 진폭 최대 → f_peak                     식 (4) · (5)
    x̄(t) ─ 자극 뒤 처음 x̄(t) > τ → Latency                     식 (6) · (7)
    μ, σ, f_peak, Latency ─ 가중합 → BS                         식 (8) · (9)

자료에 있는 것: 압력센서 4채널, 식 (1)의 최소 · 최대 정규화, 식 (2) · (3)의
평균과 표준편차(1/T), 식 (4)의 DFT를 FFT로 계산하고 피크가 나는 주파수를
반복의 주기로 보는 것, Latency = t_response − t_stimulus (단 x(t_response) > τ),
BS = w1·μ + w2·σ + w3·f_peak − w4·Latency (매주 상태 기록용).
예시 값 · 이 구현의 선택(자료에 없어 코드를 돌리려고 고른 것): 샘플링 주파수
f_s, 구간 T, P_min · P_max와 압력 단위(kPa), 임계값 τ, 가중치 w1–w4, 4채널을
하나로 묶는 방법(채널 평균), 범위 밖 값을 자르지 않음, DC(f = 0) 제외 · 동률 ·
상수 신호 · 무응답 처리, t_response를 자극 뒤 첫 교차로 읽음, f_peak의 Hz
환산, 합성 신호의 모양과 크기. 전압 · 디지털 값을 압력으로 바꾸는
변환식은 센서 모델에 달려 있어(자료에 없음) 합성 신호를 처음부터 압력 단위로
만듭니다. 데모의 압력 신호는 모두 이 코드가 만든 합성 데이터이며 실측값이
아닙니다. MQTT · DB · 보호자 앱 단계는 이 파일에 없습니다.
"""
import numpy as np

# ── 상수 ────────────────────────────────────────────────────────────────
N_CH = 4                    # 압력센서 채널 수 (TECH NOTES)
FS = 50.0                   # 샘플링 주파수 f_s [Hz] — 예시 값
T_WIN = 250                 # 구간 T [샘플] = 5 s — 예시 값
P_MIN, P_MAX = 0.0, 40.0    # 정규화 기준 P_min · P_max [kPa] — 예시 값
TAU = 0.20                  # 반응 임계값 τ (정규화 척도) — 예시 값
WEIGHTS = (1.0, 1.0, 0.1, 0.5)  # w1, w2, w3 [s], w4 [1/s] — 예시 값

# 합성 데이터 전용 (실측 값 아님)
T_STIM = 25                 # 자극 시각 t_stimulus [샘플] = 0.5 s — 예시
REST_KPA = 2.0              # 손을 얹고만 있을 때의 압력 [kPa] — 예시
NOISE_KPA = 0.3             # 센서 잡음 표준편차 [kPa] — 예시
PRESS_S = 0.25              # 누름 한 번의 길이 [s] — 예시
JITTER_S = 0.02             # 누름 간격 흔들림 표준편차 [s] — 예시
GAIN_SD = 0.10              # 누름마다 세기 흔들림(상대 표준편차) — 예시


# ── Algorithm 1 · 채널별 정규화와 구간 강도 · 변동성 ────────────────────
# [region:features]
def normalize(P, p_min=P_MIN, p_max=P_MAX):
    """식 (1): x_i(t) = (P_i(t) − P_min) / (P_max − P_min).

    P: (4, T) 또는 한 채널 (T,). p_min · p_max: 스칼라 또는 채널별 (4,).
    범위 밖 값은 자르지 않는다(식 그대로) — 범위 안이면 x ∈ [0, 1].
    """
    P = np.asarray(P, dtype=float)
    lo = np.reshape(np.asarray(p_min, dtype=float), (-1, 1))
    hi = np.reshape(np.asarray(p_max, dtype=float), (-1, 1))
    if np.any(hi <= lo):
        raise ValueError("P_max는 P_min보다 커야 합니다")
    return ((P - lo) / (hi - lo)).reshape(P.shape)   # 입력 모양 유지


def window_stats(x):
    """식 (2) · (3): 구간 T의 평균 μ_i와 모표준편차 σ_i (1/T, ddof = 0).

    x: (..., T). 마지막 축이 시간 — 4채널을 한 번에 계산한다.
    """
    x = np.asarray(x, dtype=float)
    T = x.shape[-1]
    mu = x.sum(axis=-1) / T                            # 식 (2)
    dev = x - mu[..., None]
    sigma = np.sqrt((dev ** 2).sum(axis=-1) / T)       # 식 (3)
    return mu, sigma
# [end:features]


# ── Algorithm 2 · DFT 피크 주파수와 반응 지연 ──────────────────────────
# [region:rhythm]
def dft_magnitude(x):
    """식 (4)의 |X(f)|, f = 0 … ⌊T/2⌋ (FFT, O(T log T))."""
    return np.abs(np.fft.rfft(x))          # 실수 신호: |X(f)| = |X(T − f)|


def peak_frequency(x, fs=FS):
    """식 (5): DC(f = 0)를 뺀 |X(f)| 최대 칸 → f_peak [Hz]."""
    x = np.asarray(x, dtype=float)
    if x.ndim != 1 or x.size < 2:
        raise ValueError("x는 1차원, 샘플 2개 이상이어야 합니다")
    if np.all(x == x[0]):
        return 0.0                         # 변동 없음 → 반복 없음
    mag = dft_magnitude(x)
    k = 1 + int(np.argmax(mag[1:]))        # DC 제외, 동률이면 작은 f
    return k * fs / x.size                 # 칸 번호 → Hz (해상도 f_s/T)


def response_latency(x, t_stim, tau=TAU, fs=FS):
    """식 (6) · (7): 자극 뒤 처음 x(t) > τ까지의 시간 [s], 없으면 None."""
    x = np.asarray(x, dtype=float)
    if x.ndim != 1 or t_stim < 0:
        raise ValueError("x는 1차원, t_stimulus는 0 이상이어야 합니다")
    above = np.flatnonzero(x[t_stim:] > tau)       # 엄격한 >
    if above.size == 0:
        return None
    return above[0] / fs                   # (t_response − t_stimulus) / f_s
# [end:rhythm]


# ── Algorithm 3 · 가중합 행동 지수 BS ─────────────────────────────────
# [region:score]
def score_terms(mu, sigma, f_peak, latency, w=WEIGHTS):
    """식 (9)의 네 항 (w1·μ, w2·σ, w3·f_peak, w4·Latency)."""
    w1, w2, w3, w4 = w
    return w1 * mu, w2 * sigma, w3 * f_peak, w4 * latency


def behavior_score(mu, sigma, f_peak, latency, w=WEIGHTS):
    """식 (9): BS = w1·μ + w2·σ + w3·f_peak − w4·Latency (무응답 → None)."""
    if latency is None:
        return None
    a, b, c, d = score_terms(mu, sigma, f_peak, latency, w)
    return a + b + c - d


def session_features(P, t_stim, tau=TAU, fs=FS, w=WEIGHTS):
    """원 압력 P (4, T) → 네 지표와 BS. 채널 집계는 평균(예시)."""
    x = normalize(P)                                   # Algorithm 1
    mu_i, sigma_i = window_stats(x)
    mu, sigma = mu_i.mean(), sigma_i.mean()            # 식 (8)
    xbar = x.mean(axis=0)                              # x̄(t), 예시 집계
    f_peak = peak_frequency(xbar, fs)                  # Algorithm 2
    lat = response_latency(xbar, t_stim, tau, fs)
    return {"x": x, "mu_i": mu_i, "sigma_i": sigma_i, "mu": mu,
            "sigma": sigma, "xbar": xbar, "f_peak": f_peak,
            "latency": lat,
            "bs": behavior_score(mu, sigma, f_peak, lat, w)}
# [end:score]


# ── 합성 데이터 (이 코드가 만든 예시 신호 — 실측 · 원 프로젝트 데이터 아님) ──
def synth_session(rng, rate_hz, delay_s, amps_kpa, n=T_WIN, fs=FS,
                  t_stim=T_STIM):
    """합성 압력 P (4, n) [kPa]: 자극 뒤 delay_s부터 rate_hz로 반복 누름.

    누름 한 번은 길이 PRESS_S의 raised-cosine 펄스이고, 채널 i의 진폭은
    amps_kpa[i]에 누름마다 GAIN_SD만큼 흔들림을 곱한 값이다. 첫 누름은
    정확히 delay_s에 시작하고(지연의 참값을 알도록), 이후 간격만 흔들린다.
    기본 압력 REST_KPA와 센서 잡음을 더한다. 모양 · 값 모두 예시.
    """
    t = np.arange(n) / fs
    start, period = t_stim / fs + delay_s, 1.0 / rate_hz
    onsets = start + period * np.arange(int((t[-1] - start) / period) + 1)
    onsets[1:] += rng.normal(0.0, JITTER_S, onsets.size - 1)
    amps = np.asarray(amps_kpa, dtype=float)
    P = np.full((N_CH, n), REST_KPA)
    for t0 in onsets:
        u = (t - t0) / PRESS_S
        pulse = np.where((u >= 0) & (u < 1),
                         0.5 * (1.0 - np.cos(2.0 * np.pi * u)), 0.0)
        gain = 1.0 + GAIN_SD * rng.standard_normal(N_CH)
        P += np.outer(amps * gain, pulse)
    return P + rng.normal(0.0, NOISE_KPA, P.shape)


# ── 데모 시나리오 (합성 데이터) ─────────────────────────────────────────
SESSIONS = (    # 이름, 누름 반복 [Hz], 반응 지연 [s], 채널 진폭 [kPa] — 예시
    ("A", 2.0, 0.40, (20.0, 16.0, 12.0, 8.0)),
    ("B", 1.3, 0.90, (14.0, 11.0, 9.0, 6.0)),
    ("C", 3.0, 0.25, (22.0, 18.0, 15.0, 10.0)),
)
TAU_HIGH = 0.90     # 무응답 처리를 보이려고 일부러 높인 τ — 예시


def run_demo(seed=0):
    """합성 세션마다 신호를 만들고 지표 · BS를 계산해 목록으로 돌려준다.

    세션마다 seed 하나에서 갈라낸 서로 독립인 난수열을 쓴다(결정적).
    """
    seeds = np.random.SeedSequence(seed).spawn(len(SESSIONS))
    out = []
    for (name, rate, delay, amps), ss in zip(SESSIONS, seeds):
        P = synth_session(np.random.default_rng(ss), rate, delay, amps)
        out.append({"name": name, "rate": rate, "delay": delay, "P": P,
                    **session_features(P, T_STIM)})
    return out


def main():
    """데모를 실행해 '=== 구간 ===' 머리마다 결과를 출력한다.

    표의 머리줄은 고정폭 글꼴에서 열이 맞도록 영문 · 기호만 쓴다.
    """
    demo = run_demo()
    a = demo[0]
    yes = {True: "참", False: "거짓"}

    print("=== features ===")
    print(f"합성 세션 A (예시 신호) · f_s = {FS:.0f} Hz · "
          f"T = {T_WIN} ({T_WIN / FS:.1f} s)")
    print(f"P_min = {P_MIN:.0f}, P_max = {P_MAX:.0f} kPa (예시 값)"
          f" · i = 압력센서 1–{N_CH}")
    print("  i" + "".join(f"{h:>10}" for h in
                          ("min x_i", "max x_i", "μ_i", "σ_i")))
    x, mu_i, sd_i = a["x"], a["mu_i"], a["sigma_i"]
    for i in range(N_CH):
        vals = (x[i].min(), x[i].max(), mu_i[i], sd_i[i])
        print(f"  {i + 1}" + "".join(f"{v:10.3f}" for v in vals))
    in_unit = bool(np.all((x >= 0.0) & (x <= 1.0)))
    bound = bool(np.all(sd_i ** 2 <= mu_i * (1.0 - mu_i)))
    print(f"0 ≤ x_i ≤ 1: {yes[in_unit]}"
          f" · σ_i² ≤ μ_i(1 − μ_i) ≤ 1/4: {yes[bound]}")
    print(f"채널 평균(식 8) μ = {a['mu']:.3f}, σ = {a['sigma']:.3f}")

    print("=== rhythm ===")
    print(f"합성 세션 (예시 신호) · x̄ = 4채널 평균 · τ = {TAU:.2f} (예시)")
    print("rate · delay = 합성 신호에 넣은 설정값")
    print("   " + "".join(f"{h:>10}" for h in
                          ("rate", "f_peak", "delay", "Latency")))
    for s in demo:
        print(f"  {s['name']}{s['rate']:7.1f} Hz{s['f_peak']:7.1f} Hz"
              f"{s['delay']:8.2f} s{s['latency']:8.2f} s")
    res = FS / T_WIN
    off = [s for s in demo
           if abs(s["rate"] / res - round(s["rate"] / res)) > 1e-9]
    print(f"주파수 해상도 f_s/T = {res:.1f} Hz" + "".join(
        f" · {s['name']}의 {s['rate']:.1f} Hz는"
        f" {np.floor(s['rate'] / res) * res:.1f} · "
        f"{np.ceil(s['rate'] / res) * res:.1f} Hz 칸 사이" for s in off))
    mag = dft_magnitude(a["xbar"])
    k0, k = int(np.argmax(mag)), int(round(a["f_peak"] / res))
    cmp = ">" if mag[0] > mag[k] else "≤"
    print(f"A: DC를 넣으면 argmax 칸 = {k0}"
          f" (|X(0)| = {mag[0]:.1f} {cmp} |X({k})| = {mag[k]:.1f})")
    print(f"   칸 {k} = f_peak {a['f_peak']:.1f} Hz"
          f" · |X(0)| = T·μ = {T_WIN * a['mu']:.1f}")
    print("Latency − delay = 첫 누름이 시작해 τ를 넘기까지")

    print("=== score ===")
    print("BS = w1·μ + w2·σ + w3·f_peak − w4·Latency")
    w1, w2, w3, w4 = WEIGHTS
    print(f"w = ({w1}, {w2}, {w3} s, {w4} /s) 예시 값 · 채널 평균 집계")
    print("   " + "".join(f"{h:>10}" for h in
                          ("w1·μ", "w2·σ", "w3·f_peak", "w4·Lat", "BS")))
    for s in demo:
        terms = score_terms(s["mu"], s["sigma"], s["f_peak"], s["latency"])
        print(f"  {s['name']}" + "".join(f"{v:10.3f}" for v in terms)
              + f"{s['bs']:+10.3f}")
    d_lat = 0.10
    d_bs = behavior_score(a["mu"], a["sigma"], a["f_peak"],
                          a["latency"] + d_lat) - a["bs"]
    print(f"A: Latency +{d_lat:.2f} s → BS {d_bs:+.3f}"
          f" (−w4 × {d_lat:.2f} = {-w4 * d_lat:+.3f})")
    lat_hi = response_latency(a["xbar"], T_STIM, tau=TAU_HIGH)
    bs_hi = behavior_score(a["mu"], a["sigma"], a["f_peak"], lat_hi)
    print(f"A: τ = {TAU_HIGH:.2f}이면 Latency = {lat_hi} → BS = {bs_hi}"
          " (무응답)")
    print("합성 신호에 대한 계산 예시 — 측정 결과 · 평가 기준 아님")


if __name__ == "__main__":
    main()
