#!/usr/bin/env python3
"""작업자 자세감지 iOS 앱 '세잎(SAFE)' — 관절 각도와 RULA · REBA 점수화.

포트폴리오 TECH NOTES(worker-posture-ios)에 적힌 방법 — MoveNet 키포인트에서
세 점이 이루는 관절 각도를 구해 버퍼에 모으고, 평균 각도를 RULA · REBA
평가표에 대입해 점수를 내며, 기준 이상이면 화면 캡처를 남기는 흐름 — 을
Python 3 + NumPy로 다시 구현한 코드입니다. 포트폴리오를 위해 새로 쓴
코드이며, 앱의 Swift 코드 자체가 아닙니다. 각도 정의, 부위 점수 구간,
Table A · B · C, 등급 문구, 캡처 기준(RULA 5점 · REBA 8점), REBA 정적 · 반복
가산 규칙은 프로젝트 기록에 남은 앱의 Swift 코드(PoseAngle, RULAEvaluator,
REBAEvaluator)의 값을 그대로 옮겼습니다. YOLO 보호구 탐지, MoveNet 추론,
OWAS 평가는 이 파일에 없습니다.

    python3 -I posture_rula.py          # 합성 키포인트 데모 (1초 안팎)
    python3 -I test_posture_rula.py     # 단위 테스트

처리 흐름 (식 번호는 포트폴리오 페이지의 번호)
    키포인트 p ─ 세 점 각 ∠(a, b, c)                           식 (1)
    ∠ ─ 목 θ_N (어깨 중앙 · 귀 중앙 · 아래 수직점)              식 (2)
    ∠ ─ 위팔 θ_UA · 아래팔 θ_LA · 몸통 θ_T                      식 (3)
    ∠ ─ 무릎 θ_K · 골반 γ                                       식 (4)
    θ ─ 버퍼 M개 평균 ⟨θ⟩                                       식 (5)
    ⟨θ⟩ ─ RULA 부위 점수 → Table A · B · C (+ 무게 ω) → 등급     식 (6)–(9)
    1분 버퍼 ─ REBA 정적 · 반복 판정, 각각 +1                    식 (10)–(12)

자료에 없어 예시 값으로 채우거나 뺀 것
    - TwistAndBending(머리 비틀림 · 굽힘, 몸통 굽힘) 보정: 검출 코드가 자료에
      없어 제외했습니다(보정 0).
    - 버퍼가 몇 샘플에서 평가하는지(isReady): M = 30샘플로 둔 예시 값입니다.
      REBA 정적 판정 주석의 "2초 간격 × 30 = 1분"에 맞췄습니다.
    - 버퍼 평균(averagedAngles)의 방식: 항목별 산술 평균으로 가정했습니다.
    - 작업물 무게 선택값 w: 데모는 0 (무게 가중치 0점).
    - 합성 키포인트의 분절 길이 · 좌우 간격 · 잡음 σ · 시드 · 자세 각도.
데모의 키포인트는 막대 인형(stick figure)으로 만든 합성 데이터이며 실제
사람의 영상이 아닙니다. 자동 점수는 관찰 기반 평가를 보조하는 참고 점수이며,
이 코드는 앱의 값을 재현할 뿐 표준 RULA · REBA 원문과의 일치를 검증하지
않습니다. 난수는 고정 시드를 쓰므로 결과는 항상 같습니다.
"""
import bisect
import dataclasses
import itertools
import math
import typing

import numpy as np

# ── 키포인트 ────────────────────────────────────────────────────────────
# MoveNet 17개 키포인트 (앱의 BodyPart 순서). 좌표는 이미지 좌표계
# (x 오른쪽, y 아래) — 원 코드가 수직 기준점을 y+ 방향에 둔 것과 같다.
KEYPOINTS = (
    "nose", "left_eye", "right_eye", "left_ear", "right_ear",
    "left_shoulder", "right_shoulder", "left_elbow", "right_elbow",
    "left_wrist", "right_wrist", "left_hip", "right_hip",
    "left_knee", "right_knee", "left_ankle", "right_ankle",
)
PARTS = ("ear", "shoulder", "elbow", "wrist", "hip", "knee", "ankle")
# 원 코드가 요구하는 점: 좌우 PARTS + nose (nose는 쓰지 않지만 검사한다)
REQUIRED = frozenset(
    ["nose"] + [f"{side}_{p}" for side in ("left", "right") for p in PARTS])
V_DOWN = 100.0   # 수직 기준점 = 어깨 중앙 + (0, 100) — 길이는 각에 무관


class JointAngles(typing.NamedTuple):
    """한 프레임의 관절 각도 [°] — 앱의 JointAngles와 같은 항목."""
    upper_arm: float    # θ_UA 위팔: 좌우 평균 ∠(엉덩이, 어깨, 팔꿈치)
    lower_arm: float    # θ_LA 아래팔: 좌우 평균 팔꿈치 굽힘
    neck: float         # θ_N 목: 어깨 중앙 → 귀 중앙 선의 수직 대비 각
    trunk: float        # θ_T 몸통: 180 − 좌우 평균 ∠(어깨, 엉덩이, 발목)
    leg_left: float     # θ_K,l 왼무릎 굽힘
    leg_right: float    # θ_K,r 오른무릎 굽힘
    groin_left: float   # γ_l 왼골반: ∠(왼무릎, 왼엉덩이, 오른엉덩이) − 90
    groin_right: float  # γ_r 오른골반


def _side(kp, side):
    """한쪽 몸의 (귀, 어깨, 팔꿈치, 손목, 엉덩이, 무릎, 발목) 좌표 배열."""
    return tuple(np.asarray(kp[f"{side}_{p}"], dtype=float) for p in PARTS)


# ── Algorithm 1 · 세 점 관절 각도 ───────────────────────────────────────
# [region:angles]
def angle3(a, b, c):
    """∠abc [°] — 식 (1). 꼭짓점 b, 길이 0인 변이 있으면 0을 돌려준다."""
    ab, cb = b - a, b - c
    n_ab, n_cb = np.linalg.norm(ab), np.linalg.norm(cb)
    if n_ab == 0.0 or n_cb == 0.0:
        return 0.0
    cos = np.clip(np.dot(ab, cb) / (n_ab * n_cb), -1.0, 1.0)
    return float(np.degrees(np.arccos(cos)))


def measure_joint_angles(kp):
    """키포인트 {이름: (x, y)} → JointAngles, 식 (2)–(4). 빠지면 None."""
    if not REQUIRED.issubset(kp):
        return None
    ear_l, s_l, e_l, w_l, h_l, k_l, a_l = _side(kp, "left")
    ear_r, s_r, e_r, w_r, h_r, k_r, a_r = _side(kp, "right")
    s_mid, f_mid = (s_l + s_r) / 2, (ear_l + ear_r) / 2  # 어깨 · 귀 중앙
    return JointAngles(
        upper_arm=(angle3(h_l, s_l, e_l) + angle3(h_r, s_r, e_r)) / 2,
        lower_arm=180 - (angle3(s_l, e_l, w_l) + angle3(s_r, e_r, w_r)) / 2,
        neck=180 - angle3(s_mid + (0.0, V_DOWN), s_mid, f_mid),
        trunk=180 - (angle3(s_l, h_l, a_l) + angle3(s_r, h_r, a_r)) / 2,
        leg_left=180 - angle3(h_l, k_l, a_l),
        leg_right=180 - angle3(h_r, k_r, a_r),
        groin_left=angle3(k_l, h_l, h_r) - 90,
        groin_right=angle3(k_r, h_r, h_l) - 90)
# [end:angles]


# ── 각도 버퍼 ───────────────────────────────────────────────────────────
WINDOW = 30   # 버퍼 크기 M — 2초 간격 × 30 = 1분 (isReady 조건은 예시 값)


def average_angles(samples):
    """식 (5): ⟨θ⟩ = (1/M) Σ θ^(n) — JointAngles 항목별 산술 평균.

    앱의 averagedAngles 구현은 자료에 없어 산술 평균으로 가정했다.
    """
    mean = np.mean(np.array(samples, dtype=float), axis=0)
    return JointAngles(*(float(x) for x in mean))


class AngleBuffer:
    """JointAngles 버퍼 — 앱 PostureEvaluatorBuffer의 append · isReady ·
    averagedAngles · reset에 해당. capacity(= M)개가 모이면 준비된다."""

    def __init__(self, capacity=WINDOW):
        self.capacity = capacity
        self.samples = []

    def append(self, angles):
        self.samples.append(angles)

    def is_ready(self):
        return len(self.samples) >= self.capacity

    def averaged(self):
        return average_angles(self.samples)

    def reset(self):
        self.samples = []


def band(x, edges):
    """구간 점수: x < τ_1 → 1, x < τ_2 → 2, …, 그 외 len(edges) + 1."""
    return 1 + bisect.bisect_right(edges, x)


def _clip(i, hi):
    """표 인덱스를 [0, hi]로 — 원 코드의 min(max(i, 0), hi)."""
    return min(max(i, 0), hi)


# ── Algorithm 2 · RULA ─────────────────────────────────────────────────
RULA_UPPER = (30, 55, 90)     # 위팔 θ_UA 구간 경계 τ [°]
RULA_NECK = (10, 20)          # 목 θ_N
RULA_TRUNK = (10, 20, 60)     # 몸통 θ_T
RULA_WRIST, RULA_WRIST_TWIST = 1, 1   # 원 코드의 고정값 (손목 · 비틀림)
RULA_CAPTURE = 5              # 이 점수 이상이면 화면 캡처

# Table A — 행 = 3(위팔 − 1) + (아래팔 − 1), 열 = 손목 − 1. 원 코드 그대로.
RULA_TABLE_A = (
    (1, 2, 2, 3), (2, 2, 3, 3), (3, 3, 3, 4),
    (3, 3, 4, 4), (4, 4, 4, 5), (4, 4, 5, 5),
    (3, 3, 4, 4), (4, 4, 4, 5), (4, 4, 5, 5),
    (4, 4, 4, 5), (4, 4, 5, 5), (4, 4, 5, 5),
    (4, 4, 5, 6), (5, 5, 6, 7), (6, 6, 7, 7),
    (7, 7, 8, 9), (8, 8, 9, 9), (9, 9, 9, 9),
)
# Table B — 행 = 목 − 1, 열 = 2(몸통 − 1) + (다리 − 1).
RULA_TABLE_B = (
    (1, 3, 2, 3, 3, 4, 5, 5, 6, 6, 7, 7),
    (2, 3, 2, 3, 4, 5, 5, 5, 6, 7, 7, 7),
    (3, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 7),
    (5, 5, 5, 6, 6, 7, 7, 7, 7, 7, 8, 8),
    (7, 7, 7, 7, 7, 8, 8, 8, 8, 8, 8, 8),
    (8, 8, 8, 8, 8, 8, 8, 9, 9, 9, 9, 9),
)
# Table C — 행 = A − 1, 열 = B − 1.
RULA_TABLE_C = (
    (1, 2, 3, 3, 4, 5, 5),
    (2, 2, 3, 4, 4, 5, 5),
    (3, 3, 3, 4, 5, 5, 6),
    (3, 3, 4, 5, 5, 6, 6),
    (4, 4, 5, 5, 6, 6, 7),
    (4, 5, 5, 6, 6, 7, 7),
    (5, 5, 6, 6, 7, 7, 7),
    (5, 5, 6, 7, 7, 7, 7),
)


class RulaParts(typing.NamedTuple):
    """RULA 부위 점수 s_UA, s_LA, s_N, s_T, s_L."""
    upper: int
    lower: int
    neck: int
    trunk: int
    legs: int


class RulaResult(typing.NamedTuple):
    """rula_score의 결과."""
    parts: RulaParts
    score_a: int
    score_b: int
    score: int      # 최종 C


def rula_weight_score(weight):
    """작업물 무게 선택값 w(정수) → 가중치 ω — 식 (9), 원 코드의 switch."""
    if 0 <= weight <= 2:
        return 0
    if 3 <= weight <= 10:
        return 1
    return 3


def rula_table_a(upper, lower, wrist, twist):
    """Table A — 원 코드처럼 비틀림 점수는 열 대신 더한다."""
    row = min((upper - 1) * 3 + (lower - 1), len(RULA_TABLE_A) - 1)
    return RULA_TABLE_A[row][_clip(wrist - 1, 3)] + twist


def rula_table_b(neck, trunk, legs):
    """Table B — 목 × (몸통, 다리)."""
    col = _clip((trunk - 1) * 2 + (legs - 1), 11)
    return RULA_TABLE_B[_clip(neck - 1, 5)][col]


def rula_table_c(score_a, score_b):
    """Table C — A × B. 범위를 넘는 A · B는 마지막 행 · 열로."""
    return RULA_TABLE_C[_clip(score_a - 1, 7)][_clip(score_b - 1, 6)]


# [region:rula]
def rula_parts(ang):
    """평균 각도 ⟨θ⟩ → RULA 부위 점수, 식 (6) · (7)."""
    legs_avg = (ang.leg_left + ang.leg_right) / 2
    groin_avg = (ang.groin_left + ang.groin_right) / 2
    # TwistAndBending(목 · 몸통 비틀림 · 굽힘) 보정은 코드가 없어 제외 (0)
    return RulaParts(
        upper=band(ang.upper_arm, RULA_UPPER),        # <30 · <55 · <90
        lower=1 if 60 <= ang.lower_arm <= 100 else 2,  # 60–100°만 1점
        neck=band(ang.neck, RULA_NECK),               # <10 · <20
        trunk=band(ang.trunk, RULA_TRUNK),            # <10 · <20 · <60
        legs=1 if legs_avg < 30 or groin_avg < 30 else 2)


def rula_from_parts(p, weight=0):
    """부위 점수 → (A, B, C), 식 (8) · (9). 무게 ω는 A와 C에 각각 더한다."""
    w = rula_weight_score(weight)
    score_a = rula_table_a(p.upper, p.lower,
                           RULA_WRIST, RULA_WRIST_TWIST) + w
    score_b = rula_table_b(p.neck, p.trunk, p.legs)
    return score_a, score_b, rula_table_c(score_a, score_b) + w
# [end:rula]


def rula_score(ang, weight=0):
    """평균 각도 → RulaResult (부위 점수, A, B, C)."""
    parts = rula_parts(ang)
    return RulaResult(parts, *rula_from_parts(parts, weight))


def rula_grade(score):
    """RULA 등급 문구 — 원 코드 evaluateSummary의 switch."""
    if score in (1, 2):
        return "수용 가능한 작업"
    if score in (3, 4):
        return "추적 관찰 필요한 작업"
    if score in (5, 6):
        return "빠른 작업 개선"
    return "즉각 개선"


def rula_score_range(weight=0):
    """부위 점수 전 조합(4·2·3·4·2 = 192)에 대한 최종 C의 (최솟값, 최댓값)."""
    scores = [rula_from_parts(RulaParts(*p), weight)[2]
              for p in itertools.product(range(1, 5), (1, 2), range(1, 4),
                                         range(1, 5), (1, 2))]
    return min(scores), max(scores)


class RulaEvaluator:
    """버퍼 평균 → RULA 점수 · 등급, 5점 이상이면 캡처 (evaluateAndSummarize).

    앱은 화면을 찍어 saveHandler(사진, 점수, "RULA")로 저장한다. 여기서는
    그 자리에 (기법, 점수)만 captures에 기록한다.
    """

    def __init__(self, weight=0, capacity=WINDOW):
        self.weight = weight
        self.buffer = AngleBuffer(capacity)
        self.captures = []

    def push(self, angles):
        """프레임 하나의 각도를 넣는다. 버퍼가 차면 (등급, RulaResult)."""
        self.buffer.append(angles)
        if not self.buffer.is_ready():
            return None
        averaged = self.buffer.averaged()
        self.buffer.reset()
        result = rula_score(averaged, self.weight)
        if result.score >= RULA_CAPTURE:
            self.captures.append(("RULA", result.score))
        return rula_grade(result.score), result


# ── Algorithm 3 · REBA와 1분 버퍼의 정적 · 반복 가산 ─────────────────────
REBA_NECK = (10, 40)
REBA_TRUNK = (10, 30, 60)
REBA_UPPER = (30, 45, 90)
REBA_WRIST, REBA_COUPLING = 1, 0   # 원 코드의 고정값 (손목 · 손잡이)
REBA_CAPTURE = 8
STATIC_DELTA = 5.0     # δ: 정적 범위 · 반복 변화 기준 [°]
STATIC_MIN = 30        # 정적 판정 최소 샘플 수 — 원 코드: 2초 간격 × 30 = 1분
REPEAT_MIN = 4         # m: 반복으로 볼 최소 횟수

# Table A[몸통 − 1][목 − 1][다리 − 1], 원 코드 그대로.
REBA_TABLE_A = (
    ((1, 2, 3, 4), (1, 2, 3, 4), (3, 3, 5, 6)),
    ((2, 3, 4, 5), (3, 4, 5, 6), (4, 5, 6, 7)),
    ((2, 4, 5, 6), (4, 5, 6, 7), (5, 6, 7, 8)),
    ((3, 5, 6, 7), (5, 6, 7, 8), (6, 7, 8, 9)),
    ((4, 6, 7, 8), (6, 7, 8, 9), (7, 8, 9, 9)),
)
# Table B[위팔 − 1][아래팔 − 1][손목 − 1]
REBA_TABLE_B = (
    ((1, 2, 2), (1, 2, 3)),
    ((1, 2, 3), (2, 3, 4)),
    ((3, 4, 5), (4, 5, 5)),
    ((4, 5, 5), (5, 6, 7)),
    ((6, 7, 8), (7, 8, 8)),
    ((7, 8, 8), (8, 9, 9)),
)
# Table C[A − 1][B − 1]
REBA_TABLE_C = (
    (1, 1, 1, 2, 3, 3, 4, 5, 6, 7, 7, 7),
    (1, 2, 2, 3, 4, 4, 5, 6, 6, 7, 7, 8),
    (2, 3, 3, 3, 4, 5, 6, 7, 7, 8, 8, 8),
    (3, 4, 4, 4, 5, 6, 7, 8, 8, 9, 9, 9),
    (4, 4, 4, 5, 6, 7, 8, 8, 9, 9, 9, 9),
    (6, 6, 6, 7, 8, 8, 9, 9, 10, 10, 10, 10),
    (7, 7, 7, 8, 9, 9, 9, 10, 10, 11, 11, 11),
    (8, 8, 8, 9, 10, 10, 10, 10, 10, 11, 11, 11),
    (9, 9, 9, 10, 10, 10, 11, 11, 11, 12, 12, 12),
    (10, 10, 10, 11, 11, 11, 11, 12, 12, 12, 12, 12),
    (11, 11, 11, 11, 12, 12, 12, 12, 12, 12, 12, 12),
    (12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12),
)


class RebaParts(typing.NamedTuple):
    """REBA 부위 점수."""
    neck: int
    trunk: int
    legs: int
    upper: int
    lower: int
    wrist: int


class RebaResult(typing.NamedTuple):
    """reba_score의 결과."""
    parts: RebaParts
    score_a: int
    score_b: int
    score: int      # Table C (가산 전)


class RebaReport(typing.NamedTuple):
    """RebaEvaluator.push의 결과 — 1분 평가 한 번."""
    label: str      # 등급 문구 (원 코드처럼 가산 전 점수 기준)
    score: int      # 가산 후 점수 R
    base: int       # 가산 전 REBA 점수
    static: bool
    repetitive: bool


def reba_weight_score(weight):
    """무게 선택값 w → 가중치 — 원 코드: 0..<5 → 0, 5...10 → 1, 그 외 2."""
    if 0 <= weight < 5:
        return 0
    if 5 <= weight <= 10:
        return 1
    return 2


def reba_leg_score(left, right):
    """REBA 다리 점수 — 무릎 굽힘 θ_K,l, θ_K,r. 원 코드의 분기 순서 그대로."""
    score = 1
    if left < 10 and right < 10:
        score = 1
    elif (left >= 30 and right < 10) or (right >= 30 and left < 10):
        score = 2
    elif 30 <= left <= 60 or 30 <= right <= 60:
        score = 2
    elif left > 60 or right > 60:
        score = 3
    if 30 <= left <= 60 and 30 <= right <= 60:   # 양 무릎 30–60° → +1
        score += 1
    if left > 60 and right > 60:                 # 양 무릎 60° 초과 → +2
        score += 2
    return score


def reba_score(ang, weight=0):
    """평균 각도 → RebaResult. TwistAndBending 보정 없음 — 앱도 1분 평가
    (evaluateAndSummarize)에서는 키포인트 없이 rebaEvaluate를 부른다."""
    p = RebaParts(
        neck=band(ang.neck, REBA_NECK),
        trunk=band(ang.trunk, REBA_TRUNK),
        legs=reba_leg_score(ang.leg_left, ang.leg_right),
        upper=band(ang.upper_arm, REBA_UPPER),
        lower=1 if 60 <= ang.lower_arm <= 100 else 2,
        wrist=REBA_WRIST)
    score_a = (REBA_TABLE_A[_clip(p.trunk - 1, 4)][_clip(p.neck - 1, 2)]
               [_clip(p.legs - 1, 3)] + reba_weight_score(weight))
    score_b = (REBA_TABLE_B[_clip(p.upper - 1, 5)][_clip(p.lower - 1, 1)]
               [_clip(p.wrist - 1, 2)] + REBA_COUPLING)
    score = REBA_TABLE_C[_clip(score_a - 1, 11)][_clip(score_b - 1, 11)]
    return RebaResult(p, score_a, score_b, score)


def reba_grade(score):
    """REBA 위험 수준 — 원 코드 evaluateSummary의 switch."""
    if score == 1:
        return "무시해도 좋음 (조치: 필요 없음)"
    if 2 <= score <= 3:
        return "낮음 (조치: 필요할지도 모름)"
    if 4 <= score <= 7:
        return "보통 (조치: 필요함)"
    if 8 <= score <= 10:
        return "높음 (조치: 곧 필요함)"
    if 11 <= score <= 15:
        return "매우 높음 (조치: 지금 즉시 필요함)"
    return "알 수 없음"


def _series(samples, *names):
    """버퍼에서 관절별 각도 열 → (관절 수, 샘플 수) 배열."""
    return np.array([[getattr(s, f) for s in samples] for f in names],
                    dtype=float).reshape(len(names), len(samples))


def angle_spread(samples, *names):
    """관절별 범위 max − min [°] (식 (10)의 좌변)."""
    x = _series(samples, *names)
    return x.max(axis=1) - x.min(axis=1)


def jump_counts(samples, *names, delta=STATIC_DELTA):
    """관절별로 인접 샘플 간 |Δθ| ≥ δ인 횟수 c_j (식 (11))."""
    x = _series(samples, *names)
    return (np.abs(np.diff(x, axis=1)) >= delta).sum(axis=1)


# [region:reba_adj]
STATIC_JOINTS = ("neck", "trunk", "upper_arm")
REPEAT_JOINTS = ("upper_arm", "lower_arm", "neck", "trunk")   # 다리 제외


def is_static_posture(samples, delta=STATIC_DELTA, n_min=STATIC_MIN):
    """식 (10): 1분 버퍼에서 목 · 몸통 · 위팔의 범위가 모두 δ 미만."""
    if len(samples) < n_min:                  # 1분(30샘플)이 안 되면 아님
        return False
    return bool(np.all(angle_spread(samples, *STATIC_JOINTS) < delta))


def is_repetitive(samples, delta=STATIC_DELTA, min_repeats=REPEAT_MIN):
    """식 (11): 한 관절이라도 |Δθ| ≥ δ인 인접 변화가 m번 이상."""
    if len(samples) < 2:
        return False
    counts = jump_counts(samples, *REPEAT_JOINTS, delta=delta)
    return bool(np.any(counts >= min_repeats))


def reba_adjusted(samples, averaged, weight=0):
    """식 (12): R = REBA(⟨θ⟩) + [정적] + [반복] — 평균 전 버퍼로 판정."""
    static = is_static_posture(samples)
    repetitive = is_repetitive(samples)
    base = reba_score(averaged, weight).score
    return base + int(static) + int(repetitive), base, static, repetitive
# [end:reba_adj]


class RebaEvaluator:
    """1분 버퍼 → REBA + 정적 · 반복 가산, 8점 이상이면 캡처.

    capacity(= M = 30)는 예시 값 — 앱의 isReady 조건은 자료에 없다.
    정적 판정이 최소 30샘플을 요구하므로 그에 맞췄다.
    """

    def __init__(self, weight=0, capacity=WINDOW):
        self.weight = weight
        self.buffer = AngleBuffer(capacity)
        self.captures = []

    def push(self, angles):
        """샘플 하나를 넣는다. 버퍼가 차면 RebaReport."""
        self.buffer.append(angles)
        if not self.buffer.is_ready():
            return None
        averaged = self.buffer.averaged()
        score, base, static, rep = reba_adjusted(
            self.buffer.samples, averaged, self.weight)
        self.buffer.reset()
        if score >= REBA_CAPTURE:
            self.captures.append(("REBA", score))
        # 원 코드와 같이 등급 문구는 가산 전 점수, 캡처는 가산 후 점수로.
        return RebaReport(reba_grade(base), score, base, static, rep)


# ── 합성 키포인트 (데모 · 테스트용 막대 인형, 실제 사람 아님) ────────────
SEG = {   # 분절 길이 [px] (예시 값)
    "trunk": 220.0, "neck": 70.0, "upper": 130.0, "fore": 115.0,
    "thigh": 200.0, "shank": 190.0,
}
HIP = np.array([300.0, 420.0])    # 왼엉덩이 위치 [px] (예시)
OFFSET = np.array([24.0, 0.0])    # 오른쪽 몸 = 왼쪽 + OFFSET (예시) —
                                  # 측면에서 조금 돌아간 카메라의 직교 투영


@dataclasses.dataclass(frozen=True)
class SynthPose:
    """막대 인형 자세 [°] — 사람은 +x 방향을 본다. 모든 값 예시."""
    trunk: float      # 몸통: 수직 위에서 앞으로 숙인 각
    neck: float       # 어깨 중앙 → 귀 중앙 선의 수직 대비 각 (음수 = 뒤)
    shoulder: float   # 위팔: 몸통 아래 방향에서 앞으로 든 각
    elbow: float      # 팔꿈치 굽힘
    knee: float = 0.0  # 무릎 굽힘 — 허벅지를 앞으로, 정강이는 수직


def _down(deg):
    """아래 방향 (0, 1)을 앞(+x)으로 deg만큼 돌린 단위 벡터."""
    t = math.radians(deg)
    return np.array([math.sin(t), math.cos(t)])


def _up(deg):
    """위 방향 (0, −1)을 앞(+x)으로 deg만큼 돌린 단위 벡터."""
    t = math.radians(deg)
    return np.array([math.sin(t), -math.cos(t)])


def synth_keypoints(pose, rng=None, sigma=0.0, round_px=False):
    """SynthPose → 17개 키포인트 {이름: (x, y)} (합성 데이터).

    sigma > 0이면 좌표마다 N(0, σ²) 잡음을 더한다 (rng 필요).
    round_px이면 정수 px로 반올림한다.
    """
    hip = HIP
    sho = hip + SEG["trunk"] * _up(pose.trunk)
    arm = pose.shoulder - pose.trunk          # 몸통 아래 방향 기준 → 절대
    elb = sho + SEG["upper"] * _down(arm)
    wri = elb + SEG["fore"] * _down(arm + pose.elbow)
    kne = hip + SEG["thigh"] * _down(pose.knee)
    ank = kne + SEG["shank"] * _down(0.0)
    ear = sho + SEG["neck"] * _up(pose.neck)
    fwd = np.array([math.cos(math.radians(pose.neck)),
                    math.sin(math.radians(pose.neck))])  # 얼굴 앞 방향
    left = {"ear": ear, "shoulder": sho, "elbow": elb, "wrist": wri,
            "hip": hip, "knee": kne, "ankle": ank,
            "eye": ear + 20 * fwd + 8 * _up(pose.neck)}
    kp = {"nose": ear + 30 * fwd + OFFSET / 2}
    for part, xy in left.items():
        kp[f"left_{part}"] = xy
        kp[f"right_{part}"] = xy + OFFSET
    kp = {name: kp[name] for name in KEYPOINTS}
    if sigma > 0.0:
        kp = {k: v + rng.normal(0.0, sigma, 2) for k, v in kp.items()}
    if round_px:
        kp = {k: np.round(v) for k, v in kp.items()}
    return kp


# ── 데모 ────────────────────────────────────────────────────────────────
SIGMA = 1.0     # 키포인트 잡음 σ [px] (예시 값)
SEED = 0        # 난수 시드 (예시 값)

POSES = (   # (기호, 설명, 자세) — 합성 예시
    ("P1", "선 자세", SynthPose(4, 5, 15, 80)),
    ("P2", "가볍게 숙임", SynthPose(15, 15, 40, 70)),
    ("P3", "깊이 숙여 뻗기", SynthPose(60, 45, 100, 20, knee=15)),
    ("P4", "머리 위 작업", SynthPose(3, -25, 120, 30)),     # 고개 젖힘
)
SQUAT = SynthPose(45, 30, 20, 80, knee=50)   # REBA 데모 자세 P5 (예시)


def reba_sequences():
    """1분(2초 × 30) 합성 자세 시계열 3개 — (기호, 설명, [SynthPose])."""
    n = np.arange(WINDOW)
    hold = [SQUAT] * WINDOW
    reach = [dataclasses.replace(SQUAT, shoulder=20 + 8 * math.sin(x))
             for x in 2 * np.pi * n / 6]                   # 주기 12 s
    drift = [dataclasses.replace(SQUAT, trunk=40 + 10 * x / (WINDOW - 1))
             for x in n]                                   # 40° → 50°
    return (("S1", "자세 유지", hold), ("S2", "위팔 반복", reach),
            ("S3", "몸통 천천히", drift))


def noise_sensitivity(sigmas=(1.0, 2.0, 3.0), seeds=range(5)):
    """자세 유지(S1) 1분을 잡음 σ · 시드별로 다시 만들어 (정적 수, 반복 수)."""
    out = {}
    for sigma in sigmas:
        flags = []
        for seed in seeds:
            rng = np.random.default_rng(seed)
            samples = [measure_joint_angles(synth_keypoints(SQUAT, rng, sigma))
                       for _ in range(WINDOW)]
            flags.append((is_static_posture(samples), is_repetitive(samples)))
        out[sigma] = tuple(sum(f[i] for f in flags) for i in (0, 1))
    return out


def _fmt(x):
    """소수 한 자리 문자열 — 음수 기호는 U+2212(−)로 바꾼다."""
    return f"{x:.1f}".replace("-", "\u2212")


def demo_angles():
    """=== angles === 정수 px 합성 키포인트 → 관절 각도."""
    label, _, pose = POSES[2]
    kp = synth_keypoints(pose, round_px=True)
    xy = {p: "({:.0f}, {:.0f})".format(*kp[f"left_{p}"]) for p in PARTS}
    lines = [f"합성 키포인트 {label} 왼쪽 (정수 px, y 아래) · 오른쪽 = 왼쪽"
             f" + ({OFFSET[0]:.0f}, {OFFSET[1]:.0f})",
             f"귀 {xy['ear']}  어깨 {xy['shoulder']}  팔꿈치 {xy['elbow']}"
             f"  손목 {xy['wrist']}",
             f"엉덩이 {xy['hip']}  무릎 {xy['knee']}  발목 {xy['ankle']}",
             f"{label} 생성 값 몸통 {pose.trunk:g}° · 무릎 {pose.knee:g}°"
             " → θ_T는 엉덩이–발목 선 기준"]
    lines.append("측정 각도 [°] — θ_K · γ는 좌우 평균")
    heads = ("θ_N", "θ_T", "θ_UA", "θ_LA", "θ_K", "γ")
    lines.append("  " + "".join(f"{h:>7}" for h in heads))
    for label, name, pose in POSES:
        a = measure_joint_angles(synth_keypoints(pose, round_px=True))
        row = (a.neck, a.trunk, a.upper_arm, a.lower_arm,
               (a.leg_left + a.leg_right) / 2,
               (a.groin_left + a.groin_right) / 2)
        lines.append(f"{label}" + "".join(f"{_fmt(v):>7}" for v in row)
                     + f"  {name}")
    kp = synth_keypoints(POSES[0][2])
    del kp["right_ear"]
    lines.append(f"누락 검사: right_ear를 지우면 → {measure_joint_angles(kp)}")
    return lines


def demo_rula():
    """=== rula === 자세마다 30프레임 → 버퍼 평균 → RULA (한 평가기)."""
    rng = np.random.default_rng(SEED)
    ev = RulaEvaluator(weight=0)
    lines = [f"합성 데이터: 자세마다 {WINDOW}프레임 (잡음 σ {SIGMA:g} px,"
             f" seed {SEED}) → 평균",
             "w = 0 · 손목 1 · 비틀림 +1 · TwistAndBending 보정 제외",
             "  " + "".join(f"{h:>3}" for h in ("UA", "LA", "N", "T", "L"))
             + f"  {'A':>3}{'B':>3}  {'C':>3}  등급"]
    for label, _, pose in POSES:
        out = None
        for _ in range(WINDOW):
            kp = synth_keypoints(pose, rng, SIGMA)
            out = ev.push(measure_joint_angles(kp))
        grade, r = out                       # 30번째 프레임에서 평가
        cap = " · 캡처" if r.score >= RULA_CAPTURE else ""
        lines.append(f"{label}" + "".join(f"{s:>3}" for s in r.parts)
                     + f"  {r.score_a:>3}{r.score_b:>3}  {r.score:>3}"
                     f"  {grade}{cap}")
    shots = ", ".join(f"{m} {s}점" for m, s in ev.captures)
    lines.append(f"캡처 기록 (C ≥ {RULA_CAPTURE}): {shots or '없음'}")
    lo, hi = rula_score_range(0)
    lines.append(f"부위 점수 192조합 전수 (w = 0): C ∈ [{lo}, {hi}]")
    return lines


def demo_reba():
    """=== reba === 1분 버퍼 3개 → REBA + 정적 · 반복 가산."""
    rng = np.random.default_rng(SEED + 1)
    ev = RebaEvaluator(weight=0)
    rows, first = [], None
    for label, name, seq in reba_sequences():
        samples = [measure_joint_angles(synth_keypoints(p, rng, SIGMA))
                   for p in seq]
        if first is None:                    # S1의 평균 부위 점수를 보인다
            first = reba_score(average_angles(samples))
        rep = None
        for ang in samples:
            rep = ev.push(ang)               # 30번째 샘플에서 평가
        spread = angle_spread(samples, *STATIC_JOINTS)
        c_max = jump_counts(samples, *REPEAT_JOINTS).max()
        cap = "캡처" if rep.score >= REBA_CAPTURE else "-"
        rows.append(
            f"{label}  " + "/".join(f"{s:4.1f}" for s in spread)
            + f"  {c_max:>5}  {'+1' if rep.static else ' 0':>4}"
            f"  {'+1' if rep.repetitive else ' 0':>4}"
            f"  {rep.base} → {rep.score}  {cap}  {name}")
    r, p = first, first.parts
    return [
        f"합성 데이터: 자세 P5 (무릎 굽혀 숙인 작업) · 2초 × {WINDOW} = 1분",
        f"S1 평균 부위: 목 {p.neck} · 몸통 {p.trunk} · 다리 {p.legs}"
        f" · 위팔 {p.upper} · 아래팔 {p.lower} · 손목 {p.wrist}",
        f"Table A {r.score_a} · Table B {r.score_b}"
        f" → Table C {r.score} (무게 · 손잡이 0)",
        "     θ_N/ θ_T/θ_UA  c_max    정적    반복  R",
        *rows,
        "θ_N/θ_T/θ_UA = 1분 max − min [°] · c_max = 최다 |Δθ| ≥ 5° 횟수",
        f"캡처 기록 (R ≥ {REBA_CAPTURE}): "
        + (", ".join(f"{m} {s}점" for m, s in ev.captures) or "없음"),
        "잡음 민감도: 자세 유지 1분 × 시드 0–4 → 정적 / 반복 횟수",
        " · ".join(f"σ {s:g} px {st} / {rp}"
                   for s, (st, rp) in noise_sensitivity().items()),
    ]


def main():
    for title, fn in (("angles", demo_angles), ("rula", demo_rula),
                      ("reba", demo_reba)):
        print(f"=== {title} ===")
        print("\n".join(fn()))


if __name__ == "__main__":
    main()
