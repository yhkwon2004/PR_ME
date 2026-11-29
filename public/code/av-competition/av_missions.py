#!/usr/bin/env python3
"""자율주행 SW경진대회 — 주행 로직 · YOLOv2 신호등 인식 · 라이다 장애물 회피 · 라이다 주차.

제3회 미래형자동차 자율주행 SW경진대회(2024.08.16, 가천대학교 실내체육관)에 나간
자율주행 전동차의 로직 — 차선을 따라 달리는 주행 로직, 신호등 인식, 장애물 회피,
라이다를 활용한 수직 주차, YOLOv2를 활용한 인식 로직 — 을 Python 3 + NumPy로 다시
구현한 코드입니다. 포트폴리오를 위해 새로 쓴 구현이며, 대회 때 팀이 차량에 올린
코드가 아닙니다(팀 코드는 기록에 남아 있지 않음). YOLOv2를 신호등 판단에, 라이다를
장애물 회피에 쓴 것은 이 구현의 선택(예시)입니다.

    python3 -I av_missions.py          # 데모 (합성 데이터 · 합성 시뮬레이션)
    python3 -I test_av_missions.py     # 단위 테스트

처리 흐름 (식 번호는 포트폴리오 페이지의 번호)
    차선 측정 (e, ψ) ─ 횡오차 · 방향 캐스케이드 조향 → δ → 조향 서보   식 (1) ~ (3)
    카메라 ─ YOLOv2 출력 디코딩 · NMS → 신호 · 거리 → 프레임 투표   식 (4) ~ (8)
    라이다 ─ 차선 좌표 → 차선 통로 여유 거리 → 회피 · 복귀 차선      식 (9) ~ (11)
    라이다 ─ 옆 점들의 간격 → 빈 주차 칸 → 후진 원호 · 정렬 단계   식 (12) ~ (14)
    상태 기계: (차선 주행 ⇄ 장애물 회피) → 빨간불 정지 → 초록불 출발 → 끝

자료에 있는 것
  · 본인 진술: 주행 로직, 라이다를 활용한 주차, 장애물 회피, 신호등 인식 알고리즘을
    만들었고 YOLOv2를 활용해 로직을 작성했다.
  · 규정집 ver4.1(2024.7.2) — 대회 공식 사전교육 저장소
    github.com/SKKUAutoLab/FutureCar_AutoDriving_SW_Competition: 도로 폭 850 mm,
    주차 공간 950 × 1500 mm, 오른쪽 차선 · 반시계 방향, 장애물 차량 3대(첫째는
    1차선 고정, 둘째 · 셋째는 좌우 차선 후보 3곳씩 9가지),
    출발은 2차선, 횡단보도 접근 시 늘 빨간불 → 심판이 초록불로 바꾸면 5초 안에 출발,
    두 차량 사이 후진 수직 주차 · 조향으로만(차동 회전 금지) · 2초 이상 정차 뒤
    2~10초 안에 빠져나와 OUT 라인 통과.
  · 공식 교육 코드의 인터페이스(코드는 옮기지 않고 뜻만 따름): Python이 카메라 · RPLIDAR
    를 읽고 시리얼로 아두이노 메가에 명령, 가변저항 potentiometer_Read =
    analogRead / 4 → 0~255, 모터 motor_forward / motor_backward / motor_hold, 라이다 점
    (각도°, 거리 mm)과 getAngleDistanceRange(scan, 각도 창, 거리 창), 거리 창 최소값
    150 mm 이상.
  · YOLOv2 논문(Redmon · Farhadi, YOLO9000, CVPR 2017): 416 입력 → 13 × 13 격자,
    앵커 k = 5, b_x = σ(t_x) + c_x, b_y = σ(t_y) + c_y, b_w = p_w·e^{t_w},
    b_h = p_h·e^{t_h}, σ(t_o), VOC는 5 × (5 + 20) = 125 필터.
자료에 없는 것: 팀의 제어 식 · 이득 · 속도 · 임계값, 라이다 기종(A1M8 R6 · A2M8 중
택1) · 장착 각, YOLOv2의 클래스 · 학습 데이터 · 앵커 값 · 실행 속도, 차체 치수.
그래서 아래 '예시 값'은 코드를 돌리려고 고른 값이고, 장애물 · 주차 칸 배치와 대회
코스(곡선 트랙을 펴서 직선으로)도 예시입니다. YOLOv2 출력은 학습된 가중치 없이
참값 박스를 식 (4)의 역으로 심은 합성 텐서, 라이다 점은 사각형 장애물에 빔을 쏜
합성 스캔, 차선 측정은 참값에 잡음을 더한 합성 측정입니다. 난수는 시드를 고정해
결과는 항상 같습니다. 대회 점수 · 순위와 관계없는 합성 시뮬레이션입니다.
"""
import math
from types import SimpleNamespace

import numpy as np

# ── 규정 · 공식 플랫폼 · 논문에서 온 값 ─────────────────────────────────────
LANE_W = 850.0          # 도로 폭 [mm] — 규정 4.1 (도면 비율상 차선 하나 폭)
SLOT_W, SLOT_D = 950.0, 1500.0   # 주차 공간 [mm] — 규정 4.1
GO_LIMIT = 5.0          # 초록불 뒤 출발 한도 [s] — 규정 5.2 i4
HOLD_MIN, EXIT_MAX = 2.0, 10.0   # 주차 뒤 정차 ≥ 2 s, 2~10 s 안에 출차 (g6)
POT_MAX = 255           # potentiometer_Read = analogRead / 4 → 0~255
LIDAR_MIN = 150.0       # 거리 창 최소값 150 이상 [mm] (공식 라이다 교육 자료)
YOLO_IN, YOLO_S, YOLO_B = 416, 13, 5   # 416 입력 → 13 × 13 격자, 앵커 5개
STRIDE = YOLO_IN / YOLO_S              # 칸 한 변 = 32 px
VOC_C = 20              # 논문의 VOC 클래스 수 → 5 × (5 + 20) = 125 필터

# ── 예시 값 (팀의 실제 값은 기록에 없음) ────────────────────────────────────
CAR_L, CAR_W = 1050.0, 580.0   # 차체 길이 · 폭 [mm]
WB = 700.0              # 축간거리 L [mm]
R_OH = 200.0            # 뒷바퀴 축 → 차체 뒤 끝 [mm]
F_OH = CAR_L - R_OH     # 뒷바퀴 축 → 차체 앞 끝 = 850 mm
LIDAR_X = 750.0         # 뒷바퀴 축 → 라이다(차체 앞 가운데, 0° = 정면) [mm]
CAM_X, CAM_H = 600.0, 650.0    # 뒷바퀴 축 → 카메라, 카메라 높이 [mm]
D_MAX = math.radians(30.0)     # 최대 조향각 δ_max
R_MIN = WB / math.tan(D_MAX)   # 최소 회전 반경 (뒷바퀴 축) ≈ 1212 mm
DT = 0.1                # 제어 주기 [s] — 카메라 · 라이다 10 Hz
V0 = 400.0              # 주행 속도 [mm/s]
V_P = 300.0             # 주차 속도 [mm/s]
TAU_V = 0.25            # 구동 속도 1차 지연 τ [s]
ODO_ERR = 0.02          # 주행 거리 추정 배율 오차 (추측 항법)
K_E = 1.0 / 1000.0      # 횡오차 이득 k [1/mm]
K_H = 4.0 * K_E * V0    # 방향 이득 k_h [1/s] — V0에서 임계 감쇠
PSI_MAX = math.radians(20.0)   # 목표 방향 오차 상한
P_C, P_SPAN, P_DB, P_RATE = 128, 60, 2, 12  # 서보: 가운데 · ±δ_max · 불감대 · 주기당 [count]
SERVO_TOL = (P_DB + 0.5) / P_SPAN * D_MAX   # 서보가 목표에 닿았다고 볼 각
SIG_E, SIG_PSI = 10.0, math.radians(0.5)    # 합성 차선 측정 잡음
SIG_L = 8.0             # 합성 라이다 거리 잡음 [mm]
L_MAX = 6000.0          # 라이다 최대 거리 [mm]
ANGLES = np.arange(0.0, 360.0, 1.0)   # 1° 간격 360 빔 (시계 방향 +)

# YOLOv2 신호등 — 클래스 · 앵커 · 임계값 · 투표 · 카메라는 예시
CLASSES = ("red", "yellow", "green")  # C = 3
LABEL = "RYG"                         # 프레임 라벨 R · Y · G (없으면 None)
ANCHORS = np.array([[0.5, 0.2], [1.0, 0.35], [1.6, 0.55], [2.6, 0.9],
                    [4.2, 1.4]])      # (p_w, p_h) [칸] — 가로형 3구 신호등
TAU = 0.30              # 점수 임계값 τ
NMS_IOU = 0.45          # NMS IoU 임계값 λ
VOTE_N, VOTE_M = 5, 4   # 최근 N 프레임 중 M 이상이면 그 신호
F_PX, C_PX = 300.0, YOLO_IN / 2       # 초점 거리 · 영상 가운데 [px]
W_BOX, H_BOX = 450.0, 150.0           # 신호등 몸통 폭 · 높이 [mm]
H_LIGHT = 1300.0        # 신호등 높이 [mm]
H_MIN_PX = 6.0          # 이보다 작으면 합성 네트워크도 못 찾음 [px]
RED, GREEN = "R", "G"

# 미션 A — 장애물 회피 + 횡단보도(신호등), 곡선 트랙을 편 직선 코스 (예시 배치)
HOME = 0                           # 차선 0 = 2차선(외측, 출발 차선)
Y_LANE = (0.0, LANE_W)             # 차선 중심 [mm] — 1 = 1차선(내측, 왼쪽)
X_START = -F_OH - 50.0             # 앞 끝이 출발선 50 mm 뒤
X1 = 1200.0                        # 장애물 1 — 1차선 고정 위치
X2S = (6000.0, 7000.0, 8000.0)     # 장애물 2 — 2차선 후보 3곳
X3S = (13000.0, 14000.0, 15000.0)  # 장애물 3 — 1차선 후보 3곳 → 3 × 3 = 9가지
X_PASS = 17000.0                   # 장애물 회피 통과선
X_SL, CW_D = 20000.0, 1000.0       # 정지선 · 횡단보도 깊이
X_LIGHT, Y_LIGHT = X_SL + CW_D / 2, LANE_W / 2   # 신호등 (도로 가운데 위)
M_LAT = 100.0           # 통로 반폭 = CAR_W / 2 + M_LAT = 390 mm
M_BACK = 150.0          # 옆 확인 — 차 뒤 끝보다 더 뒤까지
D_TRIG = 2400.0         # 앞 여유가 이보다 짧으면 회피
D_RET = 2500.0          # 바깥 차선 여유가 이보다 길면 복귀
D_SAFE = 500.0          # 이보다 짧으면 멈춤
D_STOP = 1600.0         # 빨간불까지 추정 거리 Ẑ가 이하면 정지
D_GO = 3000.0           # 출발 뒤 이만큼 달리고 정지
T_REFEREE = 3.0         # 정차 뒤 심판이 초록불로 바꾸는 시간 (합성)
T_MAX_A = 120.0

# 미션 B — 수직 주차 (예시 배치: 4칸 중 후보 2칸, 나머지 칸에 차량)
X_P0 = 3000.0           # 첫 칸 왼쪽 선
SLOT_X = X_P0 + SLOT_W * (np.arange(4) + 0.5)   # 칸 가운데
CANDIDATES = (1, 2)     # 당일 둘 중 한 칸을 고름
Y_INS = (1500.0, 1650.0, 1800.0, 1950.0)        # IN 출발 위치 4곳 (주사위)
ROW_FRONT = -(SLOT_D - CAR_L) / 2               # 세워진 차량 앞면 = −225 mm
M_SLOT = 150.0          # 빈 칸 판정 여유 — 간격 ≥ CAR_W + 2·M_SLOT
N_SLOT = 3              # 이만큼 같은 빈칸을 본 뒤 확정
X_VIEW = 2500.0         # 빈칸 탐색 앞뒤 범위 [mm]
D_BRAKE = V_P * TAU_V   # 정지 명령 뒤 밀리는 거리
PSI_PRE = math.radians(4.0)    # 조향을 풀며 더 도는 각 — 미리 끝냄
D_IN_LAT, D_IN = 900.0, 250.0  # 옆 창에 차량 → 그 뒤 더 후진할 거리
T_HOLD = 3.0            # 정차 시간 (규정 2~10 s 안)
M_EXIT = 150.0          # 차 뒤 끝이 세워진 차 앞면보다 이만큼 나오면 회전
D_OUT = 2600.0          # 출차 뒤 직진 거리
X_OUT = SLOT_X[-1] + SLOT_W / 2 + 1000.0   # OUT 라인
T_MAX_B = 120.0


# ── 공용: 기하 · 운동 모델 · 서보 ─────────────────────────────────────────
def wrap(a):
    """각을 (−π, π]로."""
    return math.atan2(math.sin(a), math.cos(a))


def rect(cx, cy, th, length, width):
    """가운데 (cx, cy) · 방향 th인 사각형의 네 꼭짓점 (4, 2)."""
    c, s = math.cos(th), math.sin(th)
    hl, hw = length / 2, width / 2
    loc = ((hl, hw), (hl, -hw), (-hl, -hw), (-hl, hw))
    return np.array([(cx + a * c - b * s, cy + a * s + b * c) for a, b in loc])


def body(pose):
    """뒷바퀴 축 자세 (x, y, θ) → 차체 사각형."""
    x, y, th = pose
    off = CAR_L / 2 - R_OH
    return rect(x + off * math.cos(th), y + off * math.sin(th), th, CAR_L, CAR_W)


def edges(poly):
    """다각형 → 변 (M, 2, 2)."""
    return np.stack([poly, np.roll(poly, -1, axis=0)], axis=1)


def point_seg(P, S):
    """점 P (N, 2)에서 선분 S (M, 2, 2)까지 최소 거리."""
    a, b = S[:, 0], S[:, 1]
    ab = b - a
    lam = ((P[:, None] - a) * ab).sum(-1) / (ab * ab).sum(-1)
    foot = a + np.clip(lam, 0.0, 1.0)[..., None] * ab
    return float(np.hypot(*(P[:, None] - foot).transpose(2, 0, 1)).min())


def poly_gap(A, B):
    """볼록 다각형 A, B 사이 최소 거리 [mm] — 겹치면 0 (분리축 정리)."""
    for Q in (A, B):
        e = np.roll(Q, -1, axis=0) - Q
        n = np.column_stack([-e[:, 1], e[:, 0]])
        pa, pb = A @ n.T, B @ n.T
        if np.any((pa.max(0) < pb.min(0)) | (pb.max(0) < pa.min(0))):
            return min(point_seg(A, edges(B)), point_seg(B, edges(A)))
    return 0.0


def min_gap(poly, others, best=math.inf):
    """poly와 others 중 가장 가까운 것까지 거리 — best보다 멀 수밖에 없는
    것(가운데 거리 − 외접원 반지름 합 ≥ best)은 건너뛴다."""
    c, r = poly.mean(0), np.hypot(*(poly - poly.mean(0)).T).max()
    for q in others:
        cq = q.mean(0)
        if math.dist(c, cq) - r - np.hypot(*(q - cq).T).max() < best:
            best = min(best, poly_gap(poly, q))
    return best


def bicycle(pose, v, delta, dt=DT):
    """식 (2): 뒷바퀴 축 자전거 모형 — δ 일정한 한 주기를 원호로 정확 적분."""
    x, y, th = pose
    ds, k = v * dt, math.tan(delta) / WB
    if abs(k) < 1e-12:
        return (x + ds * math.cos(th), y + ds * math.sin(th), th)
    th2 = th + k * ds
    return (x + (math.sin(th2) - math.sin(th)) / k,
            y - (math.cos(th2) - math.cos(th)) / k, th2)


def speed_lag(v, v_cmd):
    """구동 모터 속도의 1차 지연 (τ = TAU_V)."""
    return v + (v_cmd - v) * (1.0 - math.exp(-DT / TAU_V))


def servo_step(p, delta_cmd):
    """식 (3): 목표 count로 조향 모터를 돌린다. 반환 (새 count, 모터 명령)."""
    target = P_C + P_SPAN * max(-1.0, min(1.0, delta_cmd / D_MAX))
    err = target - p
    if abs(err) <= P_DB:
        return p, "motor_hold"
    step = math.copysign(min(P_RATE, round(abs(err))), err)
    p = int(max(0, min(POT_MAX, p + step)))
    return p, "motor_forward" if step > 0 else "motor_backward"


def pot_to_delta(p):
    """가변저항 count (0~255) → 조향각 δ (왼쪽 +)."""
    return (p - P_C) / P_SPAN * D_MAX


# ── Algorithm 1 · 주행 로직: 조향 법칙과 미션 상태 기계 ────────────────────
LANE, AVOID, STOP, GO, DONE = "LANE", "AVOID", "STOP", "GO", "DONE"


# [region:drive]
def steer_law(e, psi, v):
    """식 (1): 횡오차 e [mm](기준선 왼쪽 +) · 방향 오차 ψ → δ.

    전진 · 후진 모두: ψ_d = −sgn(v)·atan(k·e)를 목표로, ψ를 k_h로 당긴다.
    """
    psi_d = -math.copysign(1.0, v) * max(-PSI_MAX,
                                         min(PSI_MAX, math.atan(K_E * e)))
    delta = math.atan(-WB * K_H * (psi - psi_d) / v)
    return max(-D_MAX, min(D_MAX, delta))


def mission_step(st, lane, light, z, gone):
    """미션 A 상태 전이. lane: 고른 차선(Alg. 3), light: 투표 신호,
    z: 신호등까지 추정 거리 Ẑ(Alg. 2), gone: 출발 뒤 달린 거리."""
    if st in (LANE, AVOID):
        if light == RED and z is not None and z <= D_STOP:
            return STOP                        # 빨간불 → 정지선 앞 정지
        return LANE if lane == HOME else AVOID
    if st == STOP:
        return GO if light == GREEN else STOP  # 초록불 투표 → 출발
    if st == GO:
        return DONE if gone >= D_GO else GO
    return DONE
# [end:drive]


def closed_loop_poles(v):
    """식 (1)·(2)를 작은 각으로 선형화한 ë + k_h ė + k_h k |v| e = 0의 극."""
    return np.roots([1.0, K_H, K_H * K_E * abs(v)])


# ── Algorithm 2 · YOLOv2 출력 디코딩과 신호 판단 ──────────────────────────
def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-z))


def iou(a, b):
    """식 (6): 두 박스 [x1, y1, x2, y2]의 IoU."""
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = w * h
    area = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1])
    return inter / (area - inter) if inter > 0 else 0.0


# [region:yolo]
def decode(t, anchors=ANCHORS, tau=TAU):
    """식 (4)·(5): 출력 t (S, S, B, 5 + C) → 박스 [x1 y1 x2 y2] px,
    점수, 클래스 — 점수가 τ 이상인 것만."""
    S = t.shape[0]
    cy, cx = np.mgrid[0:S, 0:S].astype(float)    # 칸 왼쪽 위 (c_x, c_y)
    bx = (sigmoid(t[..., 0]) + cx[..., None]) * STRIDE
    by = (sigmoid(t[..., 1]) + cy[..., None]) * STRIDE
    bw = anchors[:, 0] * np.exp(t[..., 2]) * STRIDE   # p_w·e^{t_w}
    bh = anchors[:, 1] * np.exp(t[..., 3]) * STRIDE
    z = np.exp(t[..., 5:] - t[..., 5:].max(-1, keepdims=True))
    prob = z / z.sum(-1, keepdims=True)          # softmax → Pr(class|obj)
    score = sigmoid(t[..., 4])[..., None] * prob  # × σ(t_o)
    cls, sc = score.argmax(-1), score.max(-1)
    keep = sc >= tau
    box = np.stack([bx - bw / 2, by - bh / 2, bx + bw / 2, by + bh / 2], -1)
    return box[keep], sc[keep], cls[keep]


def nms(boxes, scores, classes, lam=NMS_IOU):
    """같은 클래스끼리 점수 순으로, IoU > λ인 뒤 박스를 지운다."""
    keep = []
    for i in np.argsort(-scores, kind="stable"):
        if all(classes[i] != classes[j] or iou(boxes[i], boxes[j]) <= lam
               for j in keep):
            keep.append(int(i))
    return keep                                  # 점수 높은 순
# [end:yolo]


def vote(hist, prev, n=VOTE_N, m=VOTE_M):
    """식 (7): 최근 n 프레임 중 m 이상이면 그 신호, 아니면 이전 판단 유지.

    노란불은 정지 쪽(RED)으로 센다. 라벨이 없는 프레임(None)은 어느 쪽도 아님.
    """
    last = hist[-n:]
    if sum(c == "G" for c in last) >= m:
        return GREEN
    if sum(c in ("R", "Y") for c in last) >= m:
        return RED
    return prev


def light_distance(box):
    """식 (8): 박스 높이 h [px] → 신호등까지 거리 Ẑ = f·H / h [mm]."""
    return F_PX * H_BOX / (box[3] - box[1])


def best_anchor(w, h, anchors=ANCHORS):
    """가운데를 맞춘 (w, h)와 앵커의 IoU 순서 (높은 것부터) — w, h는 [칸]."""
    inter = np.minimum(w, anchors[:, 0]) * np.minimum(h, anchors[:, 1])
    union = w * h + anchors[:, 0] * anchors[:, 1] - inter
    return np.argsort(-(inter / union), kind="stable")


def implant(t, box, cls, b, t_o, cls_logit=4.0):
    """식 (4)의 역: 박스 (u, v, w, h) [px]를 칸 · 앵커 b의 t에 심는다(합성)."""
    gx, gy = box[0] / STRIDE, box[1] / STRIDE
    j = int(min(max(gx, 0.0), YOLO_S - 1e-6))
    i = int(min(max(gy, 0.0), YOLO_S - 1e-6))
    fx = min(max(gx - j, 0.02), 0.98)
    fy = min(max(gy - i, 0.02), 0.98)
    t[i, j, b, 0] = math.log(fx / (1 - fx))               # σ⁻¹
    t[i, j, b, 1] = math.log(fy / (1 - fy))
    t[i, j, b, 2] = math.log(box[2] / STRIDE / ANCHORS[b, 0])
    t[i, j, b, 3] = math.log(box[3] / STRIDE / ANCHORS[b, 1])
    t[i, j, b, 4] = t_o
    t[i, j, b, 5:] = 0.0
    t[i, j, b, 5 + cls] = cls_logit
    return i, j


def synth_output(box, cls, rng, mode=None, noise=0.02):
    """합성 YOLOv2 출력 (S, S, B, 5 + C) — 학습된 가중치 대신.

    배경 칸은 객체 확률이 낮은 잡음, 참값 박스는 가장 맞는 앵커에 심고
    두 번째 앵커에 조금 큰 중복 박스를 심는다(NMS가 지울 것).
    mode: None · 'miss'(놓침) · 'swap'(빨강 ↔ 초록 오분류).
    """
    C = len(CLASSES)
    t = np.empty((YOLO_S, YOLO_S, YOLO_B, 5 + C))
    t[..., :4] = rng.normal(0.0, 0.3, t[..., :4].shape)
    t[..., 4] = -5.0 + rng.normal(0.0, 0.3, t[..., 4].shape)
    t[..., 5:] = rng.normal(0.0, 0.5, t[..., 5:].shape)
    jitter = rng.normal(0.0, noise, 8)
    if box is None or mode == "miss":
        return t
    if mode == "swap":
        cls = len(CLASSES) - 1 - cls
    order = best_anchor(box[2] / STRIDE, box[3] / STRIDE)
    i, j = implant(t, box, cls, order[0], 3.0)
    t[i, j, order[0], :4] += jitter[:4]
    dup = np.array([box[0], box[1], box[2] * 1.12, box[3] * 1.12])
    i, j = implant(t, dup, cls, order[1], 1.0)
    t[i, j, order[1], :4] += jitter[4:]
    return t


def flicker(k):
    """합성 프레임 k의 흔들림 — 11번에 한 번 놓침, 23번에 한 번 오분류."""
    if k % 11 == 5:
        return "miss"
    if k % 23 == 17:
        return "swap"
    return None


def project_light(pose):
    """핀홀 카메라: 신호등 몸통 → 영상 박스 (u, v, w, h) [px]. 안 보이면 None."""
    x, y, th = pose
    dx = X_LIGHT - (x + CAM_X * math.cos(th))
    dy = Y_LIGHT - (y + CAM_X * math.sin(th))
    Z = dx * math.cos(th) + dy * math.sin(th)          # 앞 방향 거리
    X = -dx * math.sin(th) + dy * math.cos(th)         # 왼쪽 +
    if Z < 100.0:
        return None
    w, h = F_PX * W_BOX / Z, F_PX * H_BOX / Z
    u = C_PX - F_PX * X / Z
    v = C_PX - F_PX * (H_LIGHT - CAM_H) / Z
    if (h < H_MIN_PX or u - w / 2 < 0 or u + w / 2 > YOLO_IN
            or v - h / 2 < 0 or v + h / 2 > YOLO_IN):
        return None
    return np.array([u, v, w, h])


def recognize(t):
    """한 프레임: 디코딩 → NMS → 점수가 가장 높은 박스의 (라벨, Ẑ, 박스)."""
    boxes, sc, cl = decode(t)
    keep = nms(boxes, sc, cl)
    if not keep:
        return None, None, None
    i = keep[0]
    return LABEL[cl[i]], light_distance(boxes[i]), boxes[i]


# ── Algorithm 3 · 라이다 장애물 회피 ─────────────────────────────────────
def raycast(origin, heading, segs, ang_deg, d_max=L_MAX):
    """시계 방향 각도 ang_deg [°]로 쏜 빔이 선분 segs에 처음 닿는 거리.

    RPLIDAR처럼 각도는 시계 방향 +, 0° = 차량 정면. 닿지 않으면 0(무효).
    """
    phi = heading - np.radians(ang_deg)
    d = np.column_stack([np.cos(phi), np.sin(phi)])        # (N, 2)
    p, e = segs[:, 0], segs[:, 1] - segs[:, 0]             # (M, 2)
    w = p - np.asarray(origin)
    den = d[:, None, 1] * e[None, :, 0] - d[:, None, 0] * e[None, :, 1]
    with np.errstate(divide="ignore", invalid="ignore"):
        tt = (e[None, :, 0] * w[None, :, 1] - e[None, :, 1] * w[None, :, 0]) / den
        ss = (d[:, None, 0] * w[None, :, 1] - d[:, None, 1] * w[None, :, 0]) / den
    hit = (np.abs(den) > 1e-12) & (tt > 0) & (ss >= 0) & (ss <= 1)
    r = np.where(hit, tt, np.inf).min(axis=1)
    return np.where(r <= d_max, r, 0.0)


def lidar_scan(pose, segs, rng):
    """합성 RPLIDAR 한 바퀴 → (N, 2) [각도°, 거리 mm] — 무효 · 150 mm 미만 제외."""
    x, y, th = pose
    o = (x + LIDAR_X * math.cos(th), y + LIDAR_X * math.sin(th))
    d = raycast(o, th, segs, ANGLES)
    noisy = d + rng.normal(0.0, SIG_L, d.shape)
    keep = (d > 0) & (noisy >= LIDAR_MIN)
    return np.column_stack([ANGLES[keep], noisy[keep]])


def window(scan, a0, a1, d0, d1):
    """getAngleDistanceRange와 같은 뜻: a0 < 각 < a1, d0 < 거리 < d1인 점.

    a0 > a1이면 0°를 지나는 창(예: 350° → 10°)으로 본다.
    """
    a, d = scan[:, 0], scan[:, 1]
    ina = (a > a0) & (a < a1) if a0 <= a1 else (a > a0) | (a < a1)
    return scan[ina & (d > d0) & (d < d1)]


def scan_to_xy(scan):
    """[각도°, 거리] → 라이다 좌표 (x 앞, y 왼쪽) — 시계 방향 + 이므로 y = −d sin θ."""
    a = np.radians(scan[:, 0])
    return np.column_stack([scan[:, 1] * np.cos(a), -scan[:, 1] * np.sin(a)])


# [region:avoid]
def to_lane_frame(pts, y_lidar, psi):
    """식 (9): 라이다 점 → 차선 좌표 (X 도로 방향, Y 2차선 중심 기준 왼쪽 +)."""
    c, s = math.cos(psi), math.sin(psi)
    X = pts[:, 0] * c - pts[:, 1] * s
    Y = y_lidar + pts[:, 0] * s + pts[:, 1] * c
    return np.column_stack([X, Y])


def clearance(P, lane, x_lo, half=CAR_W / 2 + M_LAT):
    """식 (10): 차선 통로 안 점 중 X > x_lo인 가장 가까운 X (없으면 ∞)."""
    sel = (np.abs(P[:, 1] - Y_LANE[lane]) <= half) & (P[:, 0] > x_lo)
    return float(P[sel, 0].min()) if sel.any() else math.inf


def choose_lane(P, cur):
    """식 (11): 바깥 차선 복귀 → 현재 차선 유지 → 여유가 큰 차선으로 회피."""
    back = -(LIDAR_X + R_OH + M_BACK)         # 차 뒤 끝 너머까지 옆 확인
    if cur != HOME and clearance(P, HOME, back) >= D_RET:
        return HOME                            # 지나왔으면 2차선으로 복귀
    c_cur = clearance(P, cur, 0.0)
    if c_cur >= D_TRIG:
        return cur                             # 앞이 비었으면 그대로
    other = 1 - cur
    return other if clearance(P, other, back) > c_cur else cur
# [end:avoid]


# ── 미션 A 합성 시뮬레이션 (Algorithm 1 ~ 3을 함께) ────────────────────────
def mission_a_cars(x2, x3):
    """장애물 차량 3대 (예시 배치): 1차선 X1 고정, 2차선 x2, 1차선 x3."""
    return [rect(X1, Y_LANE[1], 0.0, CAR_L, CAR_W),
            rect(x2, Y_LANE[0], 0.0, CAR_L, CAR_W),
            rect(x3, Y_LANE[1], 0.0, CAR_L, CAR_W)]


def run_mission_a(x2, x3, seed=1):
    """미션 A(장애물 회피 → 횡단보도 신호등)를 한 번 달린 기록."""
    cars = mission_a_cars(x2, x3)
    segs = np.concatenate([edges(c) for c in cars])
    centres = [X1, x2, x3]
    rng = np.random.default_rng(seed)
    pose, p, v, d_cmd = (X_START, 0.0, 0.0), P_C, 0.0, 0.0
    st, lane, light, hist, gone = LANE, HOME, None, [], 0.0
    t_stop = t_green = t_go = t_pass = t_cross = None
    stop_gap = None
    events = [(0.0, X_START + F_OH, LANE, "2차선(외측) 출발")]
    gaps, edge_min, n_change, errs = [math.inf] * 3, math.inf, 0, []
    for k in range(int(T_MAX_A / DT)):
        t = k * DT
        x, y, th = pose
        y_hat = y + rng.normal(0.0, SIG_E)               # 합성 차선 측정
        psi = th + rng.normal(0.0, SIG_PSI)
        scan = lidar_scan(pose, segs, rng)
        P = to_lane_frame(scan_to_xy(scan), y_hat + LIDAR_X * math.sin(psi), psi)
        new_lane = choose_lane(P, lane)
        if new_lane != lane:
            n_change += 1
        old_lane, lane = lane, new_lane
        box = project_light(pose)
        green = t_green is not None and t >= t_green
        lab = z = None
        if box is not None:
            out = synth_output(box, 2 if green else 0, rng, flicker(k))
            lab, z, _ = recognize(out)
        hist.append(lab)
        light = vote(hist, light)
        new = mission_step(st, lane, light, z, gone)
        if new != st:
            xf = x + F_OH * math.cos(th)
            if new == AVOID:
                ahead = [c for c in range(3) if centres[c] > x and
                         abs(Y_LANE[old_lane] - cars[c][:, 1].mean()) < 1]
                n = min(ahead, key=lambda c: centres[c]) + 1 if ahead else 0
                note = f"#{n} 앞 {clearance(P, old_lane, 0.0):.0f} mm → 1차선"
            elif new == LANE:
                note = "지나온 뒤 2차선 복귀"
            elif new == STOP:
                note = f"빨간불 · Ẑ = {z:.0f} mm → 정지"
            elif new == GO:
                note = f"초록 {VOTE_M}/{VOTE_N} 프레임 → 출발"
            else:
                note = f"{D_GO:.0f} mm 달린 뒤 정지"
            events.append((t, xf, new, note))
        st = new
        c_ahead = clearance(P, lane, 0.0)
        moving = st in (LANE, AVOID, GO) and c_ahead >= D_SAFE
        v_cmd = V0 if moving else 0.0
        if v_cmd:
            d_cmd = steer_law(y_hat - Y_LANE[lane], psi, v_cmd)
        p, _ = servo_step(p, d_cmd)
        v = speed_lag(v, v_cmd)
        pose = bicycle(pose, v, pot_to_delta(p))
        if st == GO:
            gone += v * DT * (1.0 + ODO_ERR)
        t += DT
        x, y, th = pose
        xf = x + WB * math.cos(th)                       # 앞바퀴 축
        poly = body(pose)
        gaps = [min_gap(poly, [c], g) for c, g in zip(cars, gaps)]
        edge_min = min(edge_min, poly[:, 1].min() + LANE_W / 2,
                       Y_LANE[1] + LANE_W / 2 - poly[:, 1].max())
        if X_PASS <= x <= X_SL - 2500.0:              # 회피 뒤 직선 구간
            errs.append(y - Y_LANE[HOME])
        if t_pass is None and xf >= X_PASS:
            t_pass = t
        if st == STOP and t_stop is None and abs(v) < 1.0:
            t_stop, t_green = t, t + T_REFEREE
            stop_gap = X_SL - (x + F_OH * math.cos(th))
        if t_green is not None and t_go is None and t >= t_green and v > 20.0:
            t_go = t
        if t_cross is None and xf >= X_SL + CW_D:
            t_cross = t
        if st == DONE and abs(v) < 1.0:
            break
    return dict(events=events, gaps=gaps, edge_min=edge_min,
                n_change=n_change, final_lane=lane, t_stop=t_stop,
                t_green=t_green, t_go=t_go, t_pass=t_pass, t_cross=t_cross,
                stop_gap=stop_gap, state=st, pose=pose,
                rms=float(np.sqrt(np.mean(np.square(errs)))) if errs else 0.0)


# ── Algorithm 4 · 라이다 수직 주차 ───────────────────────────────────────
# [region:park]
def find_slot(pts, need=CAR_W + 2 * M_SLOT):
    """식 (12): 오른쪽 점을 앞뒤 X로 줄 세워, 이웃한 두 점 사이가 need
    이상인 첫 간격 → (가운데 X, 폭). 양쪽에 점이 있어야 빈칸."""
    side = pts[(pts[:, 1] < -500.0) & (np.abs(pts[:, 0]) < X_VIEW)]
    xs = np.sort(side[:, 0])
    k = np.flatnonzero(np.diff(xs) >= need)
    if not len(k):
        return None
    return (xs[k[0]] + xs[k[0] + 1]) / 2, xs[k[0] + 1] - xs[k[0]]


def slot_pose(pts, band=60.0):
    """식 (14): 양옆 차량의 안쪽 면에 직선 y = a + b·x를 맞춰, 뒷바퀴 축
    (x = −LIDAR_X)에서 칸 중심선 기준 횡오차 e와 방향 오차 ψ를 잰다."""
    back = pts[(pts[:, 0] < -100.0) & (np.abs(pts[:, 1]) < 1200.0)]
    fit = []
    for side in (1.0, -1.0):                    # 왼쪽 · 오른쪽 차량
        q = back[side * back[:, 1] > 0]
        q = q[side * q[:, 1] <= (side * q[:, 1]).min(initial=1e9) + band]
        q = q[q[:, 0] < q[:, 0].max(initial=0.0) - band]   # 앞면 모서리 빼기
        if len(q) < 5 or np.ptp(q[:, 0]) < 300.0:
            return None
        fit.append(np.polyfit(q[:, 0], q[:, 1], 1))     # (b, a)
    b, a = (fit[0] + fit[1]) / 2                # 두 면 가운데 직선
    psi = -math.atan(b)
    return -(a - LIDAR_X * b) * math.cos(psi), psi
# [end:park]


PARK_SEQ = (   # (단계, 속도 부호, 조향, 끝 조건) — m: 추측 항법 · 라이다 기억
    ("SEARCH", +1, "line", lambda m: len(m.slots) >= N_SLOT),
    ("PASS", +1, "line", lambda m: m.x >= m.slot + R_MIN - D_BRAKE),  # 식 13
    ("TURN", -1, "lock", lambda m: m.th >= math.pi / 2 - PSI_PRE),
    ("BACK", -1, "slot", lambda m: m.inside >= D_IN),
    ("HOLD", 0, "keep", lambda m: m.still >= T_HOLD),
    ("PULL", +1, "line", lambda m: m.y - R_OH >= m.row + M_EXIT),
    ("EXIT", +1, "lock", lambda m: m.th <= PSI_PRE),
    ("OUT", +1, "line", lambda m: m.travel >= D_OUT),
)


def parking_cars(slot):
    """세워진 차량 (예시 배치): 고른 칸을 뺀 나머지 칸 가운데, 앞면 = ROW_FRONT."""
    return [rect(SLOT_X[i], -SLOT_D / 2, math.pi / 2, CAR_L, CAR_W)
            for i in range(len(SLOT_X)) if i != slot]


def run_parking(slot, y_in, seed=2):
    """미션 B(수직 주차)를 한 번: IN 출발 → 빈칸 탐색 → 후진 주차 → OUT.

    제어기는 출발 자세를 원점으로 한 추측 항법(배율 오차 ODO_ERR)과 라이다만
    쓰고, 참값 자세는 세계(시뮬레이터)만 안다.
    """
    cars = parking_cars(slot)
    segs = np.concatenate([edges(c) for c in cars])
    rng = np.random.default_rng(seed)
    pose, p, v, d_cmd = (0.0, y_in, 0.0), P_C, 0.0, 0.0
    m = SimpleNamespace(x=0.0, y=0.0, th=0.0, slots=[], widths=[], rows=[],
                        slot=None, row=None, inside=-math.inf, mark=None,
                        s=0.0, still=0.0, travel=0.0, ref=(0.0, 0.0, 0.0))
    phase, t, t_still, gap_min, max_delta = 0, 0.0, None, math.inf, 0.0
    log, rec = [(0.0, "SEARCH")], {}
    while phase < len(PARK_SEQ) or abs(v) >= 1.0:
        if t > T_MAX_B:
            raise RuntimeError(f"주차 시간 초과: 칸 {slot}, IN {y_in}")
        name, sgn, mode, done = (PARK_SEQ[phase] if phase < len(PARK_SEQ)
                                 else ("END", 0, "keep", None))
        scan = lidar_scan(pose, segs, rng)
        pts = scan_to_xy(scan)
        if name == "SEARCH":                          # 빈칸 · 줄 앞면 거리
            found = find_slot(pts)
            if found is not None and abs(found[0]) <= 1500.0:
                m.slots.append(m.x + LIDAR_X + found[0])
                m.widths.append(found[1])
            near = pts[(pts[:, 1] < -500.0) & (np.abs(pts[:, 0]) < 800.0)]
            if len(near):
                m.rows.append(m.y + float(np.median(near[:, 1])))
        if name == "BACK":                            # 양옆 창에 세워진 차
            both = (len(window(scan, 75, 105, LIDAR_MIN, D_IN_LAT)) and
                    len(window(scan, 255, 285, LIDAR_MIN, D_IN_LAT)))
            if both and m.mark is None:
                m.mark = m.s
            m.inside = abs(m.s - m.mark) if m.mark is not None else -math.inf
        if mode == "lock":
            d_cmd = -D_MAX                            # 오른쪽 끝까지
        elif mode == "line":                          # 단계 시작 자세의 직선
            xr, yr, phi = m.ref
            e = -(m.x - xr) * math.sin(phi) + (m.y - yr) * math.cos(phi)
            d_cmd = steer_law(e, wrap(m.th - phi), sgn * V_P)
        elif mode == "slot":                          # 라이다로 칸 중심선 정렬
            g = slot_pose(pts)
            if g is None:                             # 면이 안 보이면 추측 항법
                g = (-(m.x - m.ref[0]), wrap(m.th - math.pi / 2))
            d_cmd = steer_law(g[0], g[1], -V_P)
        v_cmd = sgn * V_P
        if mode == "lock" and abs(pot_to_delta(p) - d_cmd) > SERVO_TOL:
            v_cmd = 0.0                               # 조향을 다 돌린 뒤 출발
        if v_cmd * v < 0 and abs(v) > 5.0:
            v_cmd = 0.0                               # 멈춘 뒤 방향 전환
        p, _ = servo_step(p, d_cmd)
        delta = pot_to_delta(p)
        max_delta = max(max_delta, abs(delta))
        v = speed_lag(v, v_cmd)
        pose = bicycle(pose, v, delta)
        v_hat = v * (1.0 + ODO_ERR)                   # 추측 항법
        m.x, m.y, m.th = bicycle((m.x, m.y, m.th), v_hat, delta)
        m.s += v_hat * DT
        m.travel += abs(v_hat) * DT
        t += DT
        if name == "HOLD" and abs(v) < 1.0:
            t_still = t if t_still is None else t_still
            m.still = t - t_still
        poly = body(pose)
        gap_min = min_gap(poly, cars, gap_min)
        if done is not None and done(m):
            if name == "SEARCH":
                m.slot, m.row = float(np.mean(m.slots)), float(np.mean(m.rows))
            if name == "TURN":                        # 라이다 정렬 전 오차
                rec["lat0"] = pose[0] - SLOT_X[slot]
                rec["head0"] = math.degrees(wrap(pose[2] - math.pi / 2))
            if name == "HOLD":
                rec["final"], rec["hold"] = pose, m.still
            phase += 1
            m.travel, m.mark, m.inside = 0.0, None, -math.inf
            m.ref = (m.x, m.y, round(m.th / (math.pi / 2)) * (math.pi / 2))
            if phase < len(PARK_SEQ):
                log.append((t, PARK_SEQ[phase][0]))
    x, y, th = rec["final"]
    c = body(rec["final"])
    inside = bool(np.all((np.abs(c[:, 0] - SLOT_X[slot]) <= SLOT_W / 2)
                         & (c[:, 1] <= 0.0) & (c[:, 1] >= -SLOT_D)))
    return dict(width=float(np.mean(m.widths)), lat0=rec["lat0"],
                head0=rec["head0"], lat=x - SLOT_X[slot],
                head=math.degrees(wrap(th - math.pi / 2)), gap_min=gap_min,
                hold=rec["hold"], inside=inside, front=y + F_OH * math.sin(th),
                rear=y - R_OH * math.sin(th), max_delta=max_delta,
                out=pose[0] + WB * math.cos(pose[2]) >= X_OUT, log=log,
                d_row=-m.row, t_end=t)


# ── 데모 ────────────────────────────────────────────────────────────────
DRIVE_CASE = (7000.0, 14000.0)    # 'drive' 구간에 보일 예시 추첨


def yolo_demo(seed=3):
    """한 프레임 디코딩(참값 박스와 비교)과 20프레임 신호 투표."""
    rng = np.random.default_rng(seed)
    pose = (X_LIGHT - CAM_X - 1600.0, Y_LIGHT, 0.0)   # 신호등 1600 mm 앞
    box = project_light(pose)
    t = synth_output(box, 0, rng)
    boxes, sc, cl = decode(t)
    keep = nms(boxes, sc, cl)
    i = keep[0]
    truth = np.array([box[0] - box[2] / 2, box[1] - box[3] / 2,
                      box[0] + box[2] / 2, box[1] + box[3] / 2])
    raw, voted, light = [], [], None
    flick = {4: "miss", 7: "swap", 13: "miss"}
    for k in range(20):
        out = synth_output(box, 2 if k >= 10 else 0, rng, flick.get(k))
        lab = recognize(out)[0]
        raw.append(lab)
        light = vote(raw, light)
        voted.append(light)
    return dict(box=box, truth=truth, n_cand=len(sc), n_keep=len(keep),
                det=boxes[i], score=float(sc[i]), cls=int(cl[i]),
                z=light_distance(boxes[i]), raw=raw, voted=voted,
                t_shape=t.shape)


def run_demo():
    """네 알고리즘을 합성 데이터로 실행한 결과를 모은다."""
    combos = {(x2, x3): run_mission_a(x2, x3) for x2 in X2S for x3 in X3S}
    parks = {(s, y): run_parking(s, y) for s in CANDIDATES for y in Y_INS}
    return dict(combos=combos, parks=parks, yolo=yolo_demo())


def mm(v):
    """정수 mm, 음수는 '−'."""
    return f"{v:.0f}".replace("-", "−")


def mm2(v):
    """소수 둘째 자리, 음수는 '−'."""
    return f"{v:.2f}".replace("-", "−")


def main():
    """데모 결과를 '=== 구간 ===' 형식으로 출력한다(페이지의 실행 결과)."""
    out = run_demo()

    print("=== drive ===")
    r = out["combos"][DRIVE_CASE]
    print(f"합성 시뮬레이션 · 장애물 #2 {DRIVE_CASE[0]:.0f} · "
          f"#3 {DRIVE_CASE[1]:.0f} mm (예시)")
    print("  t [s]  앞 x [mm]  상태   사건")
    rows = list(r["events"])
    rows.append((r["t_green"], None, "", "(심판) 초록불로 바꿈 · 합성"))
    for t, xf, st, note in sorted(rows, key=lambda e: e[0]):
        xs = "-" if xf is None else mm(xf)
        print(f"{t:7.1f}  {xs:>9}  {st:<5}  {note}")
    print(f"정지선 앞 {mm(r['stop_gap'])} mm 정지 · 초록불 뒤 "
          f"{r['t_go'] - r['t_green']:.1f} s 출발 (한도 {GO_LIMIT:g} s)")
    poles = closed_loop_poles(V0)
    print(f"직선 구간 횡오차 RMS {r['rms']:.1f} mm · 선형화 극 "
          f"{mm2(poles[0].real)}, {mm2(poles[1].real)} 1/s (임계 감쇠)")

    print("=== yolo ===")
    y = out["yolo"]
    S, _, B, D = y["t_shape"]
    print(f"합성 출력 {S}×{S}×{B}×(5+{D - 5}) · 클래스 {D - 5}개 (예시)")
    print(f"VOC 기준 {B} × (5 + {VOC_C}) = {B * (5 + VOC_C)} 필터 · "
          f"이 예시 {B * D}채널")
    print(f"τ = {TAU:.2f} 넘은 후보 {y['n_cand']}개 → NMS(IoU > {NMS_IOU}) "
          f"뒤 {y['n_keep']}개")
    u, v, w, h = y["box"]
    d = y["det"]
    print(f"참값 (u, v, w, h) = ({u:.1f}, {v:.1f}, {w:.1f}, {h:.1f}) px")
    print(f"복원 (u, v, w, h) = ({(d[0] + d[2]) / 2:.1f}, "
          f"{(d[1] + d[3]) / 2:.1f}, {d[2] - d[0]:.1f}, {d[3] - d[1]:.1f}) px")
    print(f"{CLASSES[y['cls']]} · 점수 {y['score']:.2f} · IoU "
          f"{iou(d, y['truth']):.3f} · Ẑ = f·H/h = {mm(y['z'])} mm (참 1600)")
    print("프레임  " + "".join(str(k // 10) if k % 10 == 0 else " "
                             for k in range(20)))
    print("        " + "".join(str(k % 10) for k in range(20)))
    print("원시    " + "".join(c or "-" for c in y["raw"]))
    print("투표    " + "".join(c or "-" for c in y["voted"]))
    first = y["voted"].index(GREEN)
    print(f"초록 시작 10 → 투표 GREEN {first} "
          f"({(first - 10) * DT:.1f} s · 10 fps 예시)")

    print("=== avoid ===")
    print(f"합성 · 편 직선 코스 · #1 1차선 {X1:.0f} mm 고정 (예시 배치)")
    print(" #2 x   #3 x  변경  #2 여유  #3 옆 여유  바깥선  끝 차선")
    for (x2, x3), r in out["combos"].items():
        lane = "2차선" if r["final_lane"] == HOME else "1차선"
        print(f"{x2:5.0f}  {x3:5.0f}  {r['n_change']:4d}  "
              f"{mm(r['gaps'][1]):>4} mm  {mm(r['gaps'][2]):>6} mm  "
              f"{mm(r['edge_min']):>3} mm  {lane}")
    print("변경 2 = 1차선으로 피했다 2차선 복귀 · #3은 옆으로 지남")

    print("=== park ===")
    print(f"합성 · 4칸 중 후보 2칸 · IN 4곳 · 주행 거리 오차 "
          f"{ODO_ERR:.0%} (예시)")
    print("칸  IN y  빈칸 폭  횡오차 정렬 전→후  방향  최소 여유  칸 안")
    for (s, yin), r in out["parks"].items():
        print(f"{s:2d}  {yin:4.0f}  {r['width']:4.0f} mm  "
              f"{mm(r['lat0']):>5} → {mm(r['lat']):>4} mm  "
              f"{r['head']:4.1f}°  {mm(r['gap_min']):>4} mm  "
              f"{'예' if r['inside'] else '아니오'}")
    holds = {f"{r['hold']:.1f}" for r in out["parks"].values()}
    outs = all(r["out"] for r in out["parks"].values())
    print(f"정차 {'/'.join(sorted(holds))} s (규정 2~10 s) · 조향만 사용 · "
          f"OUT 라인 {'모두 통과' if outs else '미통과 있음'}")


if __name__ == "__main__":
    main()
