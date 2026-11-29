#!/usr/bin/env python3
"""Pixhawk 자율주행 드론 · 로버 — GPS 웨이포인트 추종의 원리 구현.

포트폴리오 TECH NOTES(pixhawk-drone)에 적힌 흐름 — 지상국 소프트웨어
Mission Planner에서 비행 경로(미션)를 설정하고, GPS 위치를 바탕으로 기체가
그 경로를 따라 스스로 움직이게 하는 일 — 의 핵심인 "GPS 웨이포인트 추종"의
원리를 Python 3 + NumPy로 구현한 코드(principle implementation)입니다.
포트폴리오를 위해 새로 쓴 코드이며, Pixhawk 펌웨어나 프로젝트에서 실행한
코드가 아닙니다.

    python3 -I gps_waypoint.py          # 합성 임무 데모 (1초 안팎)
    python3 -I test_gps_waypoint.py     # 단위 테스트

처리 흐름 (식 번호는 포트폴리오 페이지의 번호)
    p, W_i ─ haversine 거리 d, 초기 방위각 β              식 (1) · (2)
    d < R_acc ─ 수용 원 안이면 다음 웨이포인트 W_{i+1}로 전환
    β, ψ ─ 방위 오차 e = wrap(β − ψ) ∈ (−180°, 180°]       식 (3)
    e ─ 포화 비례 요 각속도 명령 r = clip(K_ψ·e, ±r_max)   식 (4)
    r ─ 점질량 모델로 ψ, p 갱신 (구면 전진)                식 (5)
    설계 조건 R_acc > ρ = v / min(K_ψ·90°, r_max)         식 (6)

자료에 있는 것: Pixhawk 비행제어기, 기체 위 GPS 모듈, Mission Planner로 비행
경로 · 미션 설정, 대회 기록의 "GPS 데이터로 이동체의 위치 인식 · 경로 계획
알고리즘 설계"(Adventure Design 경진대회, 2023.12.22)와 "실제 환경에서 위치
추정과 경로 추종 적용"(ROS를 이용한 자율주행 자동차 경진대회, 2023.12.20).
자료에 없는 것: Pixhawk 세부 모델과 펌웨어(ArduPilot / PX4), 비행 모드,
텔레메트리, 비행 로그(웨이포인트 수 · 추종 오차). 그래서 이 코드는 펌웨어의
제어기가 아니라, 위 흐름을 가장 단순한 형태로 다시 세운 원리 구현입니다.
지상국에서 정한 비행 경로는 웨이포인트 목록 W_1 … W_K로 모델링했습니다.

예시 값(코드를 돌리려고 고른 값): 속력 v, 제어 주기 Δt, 이득 K_ψ, 요 각속도
한계 r_max, 수용 반경 R_acc, 시간 상한 T, 출발 기수 ψ_0, 점질량 운동 모델
(일정 속력 · 수평면 2D, 고도 · 바람 · 기체 동역학은 무시).
데모 임무는 (0°, 0°) 부근의 가상 좌표로 만든 합성 데이터이며 실제 장소가
아닙니다. 지구는 평균 반지름 R_E의 구로 근사했습니다(WGS-84 타원체 아님).
난수를 쓰지 않으므로 결과는 항상 같습니다.
"""
import dataclasses
import math

import numpy as np

# ── 상수 ────────────────────────────────────────────────────────────────
R_E = 6_371_000.0    # 지구 평균 반지름 R_E [m] — 구면 근사


@dataclasses.dataclass(frozen=True)
class Config:
    """추종 · 시뮬레이션 파라미터. 기본값은 모두 예시 값."""
    v: float = 4.0        # 속력 v [m/s] (예시 값)
    dt: float = 0.1       # 제어 주기 Δt [s] (예시 값)
    k_psi: float = 1.0    # 비례 이득 K_ψ [(°/s)/°] = [1/s] (예시 값)
    r_max: float = 60.0   # 요 각속도 한계 r_max [°/s] (예시 값)
    r_acc: float = 5.0    # 수용 반경 R_acc [m] (예시 값)
    t_max: float = 300.0  # 시간 상한 T [s] (예시 값)

    def __post_init__(self):
        """값 검사 — 모두 양수, T는 Δt의 정수배(N주기 뒤 정확히 t = T)."""
        if min(self.v, self.dt, self.k_psi, self.r_max, self.r_acc,
               self.t_max) <= 0.0:
            raise ValueError("Config 값은 모두 양수여야 한다")
        if abs(self.t_max / self.dt - self.n_steps) > 1e-9:
            raise ValueError("시간 상한 T는 제어 주기 Δt의 정수배여야 한다")

    @property
    def n_steps(self):
        """제어 주기 수 N = T / Δt."""
        return round(self.t_max / self.dt)


CFG = Config()

# 합성 임무 — (0°, 0°) 부근의 가상 좌표 (φ 위도, λ 경도) [°]. 실제 장소 아님.
# 0.00045°는 이 구 모델에서 약 50 m.
HOME = (0.0, 0.0)            # 출발 위치 p_0 (예시)
PSI0 = 270.0                 # 출발 기수 ψ_0 [°] — 서쪽을 보고 출발 (예시)
MISSION = (
    (0.000450, 0.000000),    # W_1 : 북쪽
    (0.000450, 0.000450),    # W_2 : 동쪽
    (0.000000, 0.000450),    # W_3 : 남쪽
    (0.000225, 0.000225),    # W_4 : 북서쪽 (가운데)
    (0.000000, 0.000000),    # W_5 : 남서쪽 (출발점)
)


# ── 구면 항법: 거리 · 방위각 · 전진 ─────────────────────────────────────
def mod360(x):
    """각 x [°]를 [0°, 360°)로. −0에 아주 가까워 360.0이 된 값은 0°로."""
    y = float(x) % 360.0
    return 0.0 if y == 360.0 else y


def haversine(p, q):
    """식 (1): 두 점 p, q = (φ, λ) [°] 사이 대원 거리 d [m].

    p, q는 (2,) 또는 (N, 2) 배열 — 여러 쌍을 한 번에 계산할 수 있다.
    """
    (phi1, lam1), (phi2, lam2) = np.radians(p).T, np.radians(q).T
    a = (np.sin((phi2 - phi1) / 2.0) ** 2
         + np.cos(phi1) * np.cos(phi2) * np.sin((lam2 - lam1) / 2.0) ** 2)
    a = np.clip(a, 0.0, 1.0)                   # 반올림으로 1을 넘는 경우
    return 2.0 * R_E * np.arctan2(np.sqrt(a), np.sqrt(1.0 - a))


def bearing(p, q):
    """식 (2): p에서 q로 가는 초기 방위각 β [°] ∈ [0°, 360°).

    북 0°, 시계 방향(동 90°). p = q이면 atan2(0, 0) = 0°.
    """
    (phi1, lam1), (phi2, lam2) = np.radians(p), np.radians(q)
    dlam = lam2 - lam1
    y = np.sin(dlam) * np.cos(phi2)
    x = (np.cos(phi1) * np.sin(phi2)
         - np.sin(phi1) * np.cos(phi2) * np.cos(dlam))
    return mod360(np.degrees(np.arctan2(y, x)))


def nav_to(p, w):
    """식 (1) · (2): 현재 위치 p에서 웨이포인트 w까지 (d [m], β [°])."""
    return float(haversine(p, w)), bearing(p, w)


def destination(p, psi, s):
    """식 (5): p에서 방위 ψ [°]로 대원을 따라 s [m] 간 점 (φ', λ') [°].

    대원 직접 문제(direct problem). nav_to의 역문제와 짝을 이룬다.
    경도 λ'는 wrap180으로 (−180°, 180°]에 둔다(날짜변경선을 넘는 경우).
    """
    phi, lam = np.radians(p)
    th, delta = math.radians(psi), s / R_E     # δ = 중심각 [rad]
    sin_phi2 = (np.sin(phi) * np.cos(delta)
                + np.cos(phi) * np.sin(delta) * np.cos(th))
    phi2 = np.arcsin(np.clip(sin_phi2, -1.0, 1.0))
    lam2 = lam + np.arctan2(np.sin(th) * np.sin(delta) * np.cos(phi),
                            np.cos(delta) - np.sin(phi) * np.sin(phi2))
    return float(np.degrees(phi2)), wrap180(np.degrees(lam2))


# ── Algorithm 1 · GPS 웨이포인트 추종 ───────────────────────────────────
def orbit_radius(cfg=CFG):
    """식 (6): d가 일정한 원 궤도의 반경 ρ = v / min(K_ψ·90°, r_max) [m].

    원 궤도는 |e| = 90°에서만 생긴다(ḋ = −v cos e = 0). 그때 명령은
    |r| = min(K_ψ·90°, r_max)이고 반경은 v / |r| (|r|은 rad/s로 환산).
    """
    return cfg.v / math.radians(min(cfg.k_psi * 90.0, cfg.r_max))


# [region:follow]
def wrap180(x):
    """식 (3): 각 x [°]를 (−180°, 180°]로 — 짧은 쪽 회전 방향."""
    e = math.remainder(x, 360.0)        # x − 360°·round(x / 360°), 정확
    return 180.0 if e == -180.0 else e  # 경계 −180°는 180°로


def follow_mission(wps, p0, psi0, cfg=CFG, wrap=True):
    """Algorithm 1: W_1 … W_K(K ≥ 1)를 차례로 추종 (합성 시뮬레이션)."""
    if not wps:
        raise ValueError("웨이포인트가 하나 이상 있어야 한다 (K ≥ 1)")
    p, psi, i, switches, trace = tuple(p0), mod360(psi0), 0, [], []
    for n in range(cfg.n_steps):                        # N = T / Δt
        t = n * cfg.dt
        d, beta = nav_to(p, wps[i])                     # 식 (1) · (2)
        while d < cfg.r_acc:                            # 수용 원 안
            switches.append((i + 1, t, d))              # (i, t_i, d_i)
            i += 1
            if i == len(wps):                           # W_K까지 전환
                return _result(True, t, p, switches, trace)
            d, beta = nav_to(p, wps[i])                 # 다음 W_i
        e = wrap180(beta - psi) if wrap else beta - psi  # 식 (3)
        r = min(max(cfg.k_psi * e, -cfg.r_max), cfg.r_max)  # 식 (4)
        trace.append((t, *p, psi, e, r))
        psi = mod360(psi + r * cfg.dt)                  # 점질량: 요 적분
        p = destination(p, psi, cfg.v * cfg.dt)         # 식 (5)
    return _result(False, cfg.t_max, p, switches, trace)  # 상한 T
# [end:follow]


def _result(done, t_end, p_end, switches, trace):
    """follow_mission의 반환값 — 궤적 배열과 요약 지표."""
    tr = np.array(trace, dtype=float).reshape(-1, 6)  # t, φ, λ, ψ, e, r
    pts = np.vstack([tr[:, 1:3], [p_end]])            # 마지막 위치까지
    return {
        "done": done,
        "t_end": t_end,
        "switches": switches,                 # [(i, t_i, d_i), ...]
        "trace": tr,
        "p_end": tuple(p_end),                # 끝난 순간의 위치
        "flown": float(haversine(pts[:-1], pts[1:]).sum()),  # 비행 거리
        "max_abs_r": float(np.abs(tr[:, 5]).max()) if len(tr) else 0.0,
    }


def leg_lengths(wps, p0):
    """출발점 → W_1 → … → W_K 구간별 haversine 길이 [m]."""
    pts = np.array([p0, *wps], dtype=float)
    return haversine(pts[:-1], pts[1:])


# ── 데모 ────────────────────────────────────────────────────────────────
def run_demo(cfg=CFG):
    """합성 임무를 wrap 사용 · 생략 두 가지로 추종한 결과를 모은다."""
    if not cfg.r_acc > orbit_radius(cfg):
        raise ValueError("설계 조건 R_acc > ρ(식 6)를 만족하지 않는다")
    return {
        "legs": leg_lengths(MISSION, HOME),
        "run": follow_mission(MISSION, HOME, PSI0, cfg),
        "nowrap": follow_mission(MISSION, HOME, PSI0, cfg, wrap=False),
        "e0_wrap": wrap180(bearing(HOME, MISSION[0]) - PSI0),
        "e0_raw": bearing(HOME, MISSION[0]) - PSI0,
    }


def _signed(x):
    """부호를 붙인 정수 각도 문자열 — 음수 기호는 '−'(U+2212)로."""
    return f"{x:+.0f}".replace("-", "\u2212")


def main():
    cfg, out = CFG, run_demo()
    run, legs, k = out["run"], out["legs"], len(MISSION)

    print("=== mission ===")
    print("합성 임무 · (0°, 0°) 부근 가상 좌표 · 모든 값 예시")
    print(f"v {cfg.v:g} m/s · Δt {cfg.dt:g} s · K_ψ {cfg.k_psi:.1f}/s"
          f" · r_max {cfg.r_max:g}°/s · T {cfg.t_max:g} s")
    print(f"R_acc {cfg.r_acc:g} m > ρ = v / min(K_ψ·90°, r_max)"
          f" = {orbit_radius(cfg):.2f} m")
    print(" i    φ_i [°]    λ_i [°]  L_i [m]  t_i [s]  d_i [m]")
    for (i, t, d), (phi, lam), leg in zip(run["switches"], MISSION, legs):
        print(f"{i:2d}  {phi:9.6f}  {lam:9.6f}  {leg:7.1f}"
              f"  {t:7.1f}  {d:7.2f}")
    print(f"임무 {'완료' if run['done'] else '미완료'} "
          f"{len(run['switches'])}/{k} · t = {run['t_end']:.1f} s"
          f" · 비행 {run['flown']:.1f} m · 최대 |r| "
          f"{run['max_abs_r']:.0f}°/s")
    print(f"출발 e = wrap(β_1 − ψ_0) = {_signed(out['e0_wrap'])}°"
          f" (wrap 생략 시 {_signed(out['e0_raw'])}°)")
    nw = out["nowrap"]
    n_nw = len(nw["switches"])
    if nw["done"]:
        print(f"wrap 생략: 완료 {n_nw}/{k} · t = {nw['t_end']:.1f} s")
    else:                                   # 아직 못 닿은 W_{n+1}까지 거리
        d_nw = float(haversine(nw["p_end"], MISSION[n_nw]))
        print(f"wrap 생략: 미완료 {n_nw}/{k} · {nw['t_end']:.0f} s 뒤"
              f" W_{n_nw + 1}까지 {d_nw:.1f} m")


if __name__ == "__main__":
    main()
