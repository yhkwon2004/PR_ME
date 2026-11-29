#!/usr/bin/env python3
"""AirSim End-to-End 자율주행 — 실시간 조향 제어 루프와 충돌 평가 프로토콜.

포트폴리오 TECH NOTES(airsim-driving)에 적힌 주행 스크립트(test.py)의 제어
흐름을 Python 3 + NumPy로 다시 구현한 코드입니다. 포트폴리오를 위해 새로 쓴
구현이며, 원 프로젝트의 test.py나 학습 코드가 아닙니다.

    python3 -I drive_loop.py         # Mock 데모 (몇 초)
    python3 -I test_drive_loop.py    # 단위 테스트

의존성 주입(dependency injection)
    drive()는 시뮬레이터 클라이언트 · 조향 모델 · 이미지 요청을 인자로 받습니다.
    이 파일은 airsim 패키지와 Keras 모델을 쓰지 않고, AirSim Python API의
    이름(airsim 1.8.1 기준)을 흉내 낸 FakeCarClient(Mock)와 모델 대역
    LaneCentreMock(Mock)을 넣어 돌립니다. 실제 환경에 연결한다면 대략 다음과
    같습니다(여기서는 실행하지 않음).

        client = airsim.CarClient()
        model = keras.models.load_model(...)   # 원 프로젝트: model-010.keras
        req = airsim.ImageRequest("0", airsim.ImageType.Scene, False, False)
        drive(client, model, req, K, controls=airsim.CarControls)

    카메라 이름 "0"은 예시입니다. ImageRequest의 compress 기본값은 True(PNG)
    이므로, image_data_uint8을 화소 배열로 reshape하려면 compress=False로
    요청합니다. 모델 입력 전처리(크기 · 정규화 · 채널 순서)는 자료에 없으므로,
    필요하면 전처리를 포함한 래퍼 객체를 model로 넣습니다.

처리 흐름 (식 번호는 포트폴리오 페이지의 번호)
    confirmConnection → enableApiControl(True) → CarControls(a = 0.3, β = 0)
    매 프레임  simGetImages → image_data_uint8 → (h, w, n_c)     식 (1)
               f_θ(I_k) 1/1 배치 추론 → δ_k → setCarControls      식 (2)
    평가       reset() 뒤 위 루프를 N = 10회, 충돌한 주행 수 C     식 (3)

자료에 있는 것: CarClient → confirmConnection → enableApiControl(True) →
CarControls 순서, simGetImages · image_data_uint8 · NumPy reshape(높이 ×
너비), 프레임마다 한 장씩(1/1 배치) 추론, 가속 0.3 · 브레이크 0 고정과 조향만
매 프레임 갱신, 안정적 주행 환경 10회 동작 중 충돌 횟수로 평가.
자료에 없어 이 구현이 정한 것(예시): 모델 구조 · 입력 크기 · 전처리 · 출력
형태(출력의 첫 값을 조향으로 읽음), 조향 클립 [−1, 1]과 NaN 출력 거부, 충돌
판정(simGetCollisionInfo)과 충돌 시 중단, 종료 시 안전 정지, 주행 사이
reset(), 에피소드당 프레임 수 K, 카메라 요청.
Mock 전용 예시 값: 합성 도로 모양 · 폭, 차량 동역학(운동학적 자전거 모델) ·
명령 1회당 진행 시간, 카메라 해상도 · 시야각 · 높이, 모델 대역의 이득 · 관찰
행, 시작 자세의 흔들림 범위. 데모의 모든 화면과 주행은 합성 데이터입니다.
"""
import dataclasses

import numpy as np

# ── 상수 ────────────────────────────────────────────────────────────────
THROTTLE = 0.3       # 가속 a — 주행 중 HUD Accel 0.3 고정 (TECH NOTES)
BRAKE = 0.0          # 브레이크 β — 주행 중 HUD Break 0 고정 (TECH NOTES)
N_RUNS = 10          # 평가 주행 횟수 N — 10회 동작 기준 (TECH NOTES)
K_STEPS = 450        # 에피소드당 최대 프레임 수 K — 예시 값


# ── AirSim 자료형 Mock (이름 · 인자 순서는 airsim 1.8.1과 같게) ──────────
@dataclasses.dataclass
class CarControls:
    """airsim.CarControls Mock — 앞의 필드 3개만 (순서 같음)."""
    throttle: float = 0.0
    steering: float = 0.0
    brake: float = 0.0


@dataclasses.dataclass(frozen=True)
class ImageRequest:
    """airsim.ImageRequest Mock — 인자 4개, 기본값도 airsim과 같음."""
    camera_name: str
    image_type: int
    pixels_as_float: bool = False
    compress: bool = True            # True면 응답 버퍼가 PNG (화소 아님)


SCENE = 0                            # airsim.ImageType.Scene
REQUEST = ImageRequest("0", SCENE, False, False)   # 비압축 uint8 — 예시


@dataclasses.dataclass(frozen=True)
class ImageResponse:
    """simGetImages 응답 Mock — AirSim ImageResponse의 필드 3개만."""
    image_data_uint8: bytes
    height: int
    width: int


@dataclasses.dataclass(frozen=True)
class CollisionInfo:
    """simGetCollisionInfo 응답 Mock — has_collided 필드만."""
    has_collided: bool


# ── Algorithm 1 · End-to-End 실시간 조향 제어 루프 ──────────────────────
# [region:loop]
def get_screen_rgb(client, request):
    """식 (1): simGetImages → image_data_uint8 → (h, w, n_c) 배열."""
    r = client.simGetImages([request])[0]           # 카메라 응답 1장
    b = np.frombuffer(r.image_data_uint8, dtype=np.uint8)
    return b.reshape(r.height, r.width, -1)         # n_c = |b|/(hw), view


def drive(client, model, request, n_steps, controls=CarControls):
    """Algorithm 1 → (조향 열 [δ_0, …, δ_{n−1}], 충돌 여부 c)."""
    client.confirmConnection()                      # 연결 확인
    client.enableApiControl(True)                   # Control Mode: API
    u, steer = controls(throttle=THROTTLE, brake=BRAKE), []  # a, β 고정
    try:
        for _ in range(n_steps):
            frame = get_screen_rgb(client, request)
            y = model.predict(frame[np.newaxis])    # 1/1 배치 추론
            u.steering = float(np.clip(np.ravel(y)[0], -1.0, 1.0))
            if np.isnan(u.steering):                # clip은 NaN을 못 거름
                raise ValueError("모델 출력이 NaN — 명령을 보내지 않음")
            client.setCarControls(u)                # 식 (2): 조향만 갱신
            steer.append(u.steering)
            if client.simGetCollisionInfo().has_collided:
                return steer, True                  # 충돌 → 중단
        return steer, False
    finally:                                        # 안전 정지 (이 구현)
        client.setCarControls(controls(throttle=0.0, brake=1.0))
# [end:loop]


# ── Algorithm 2 · 충돌 평가 프로토콜 ────────────────────────────────────
# [region:protocol]
def evaluate_collisions(client, model, request, n_runs=N_RUNS,
                        n_steps=K_STEPS, controls=CarControls):
    """Algorithm 2 → (충돌 횟수 C, 주행별 c_j, 주행별 프레임 n_j).

    주행마다 reset()으로 시작 조건을 되돌린 뒤 Algorithm 1을 한 번 부른다.
    AirSim reset() 뒤에는 API 제어를 다시 켜야 하며, drive()가 켠다.
    """
    flags, frames = [], []
    for _ in range(n_runs):
        client.reset()                              # 주행 j 시작
        steer, collided = drive(client, model, request, n_steps, controls)
        flags.append(int(collided))                 # c_j ∈ {0, 1}
        frames.append(len(steer))                   # n_j ≤ K
    C = sum(flags)                                  # 식 (3)
    assert 0 <= C <= n_runs and all(n <= n_steps for n in frames)
    return C, flags, frames
# [end:protocol]


# ── Mock 세계: 합성 도로 · 차량 · 카메라 (모두 예시 값, 실측 아님) ────────
DT = 0.1             # 명령 1회당 Mock 시뮬레이터 진행 시간 [s] — 예시 값
WHEELBASE = 2.6      # 축간거리 L [m] — 예시 값
MAX_WHEEL = 0.6      # steering = ±1일 때 앞바퀴 각 [rad] — 예시 값
V_PER_THROTTLE = 7.5  # 정상상태 속도 = 7.5 × throttle [m/s] — 예시 값
#                      (throttle 0.3 → 2.25 m/s: 시연 영상 HUD 2.2–2.3 m/s 근처)
T_V = 1.5            # 속도 1차 지연 시간상수 [s] — 예시 값
BRAKE_DECEL = 6.0    # brake = 1일 때 감속 [m/s²] — 예시 값
ROAD_HALF = 3.0      # 도로 반폭 [m] — 예시 값
CAR_HALF = 0.9       # 차량 반폭 [m] — 예시 값
E_HIT = ROAD_HALF - CAR_HALF   # |e| > 2.1 m → 도로 이탈 = 충돌로 간주 (Mock)
START_S = 2.0        # 출발점의 중심선 위치 s [m] — 예시 값
DS = 0.05            # 중심선 샘플 간격 [m]

IMG_H, IMG_W = 40, 64  # 카메라 해상도 — 예시 값 (원 해상도는 자료에 없음)
HORIZON = 14         # 수평선 행: 0 ~ 13행은 하늘
F_PX = IMG_W / 2     # 초점거리 [px] — 수평 시야각 90° (예시)
CAM_H = 1.4          # 카메라 높이 [m] — 예시 값
VIEW = 30.0          # 렌더링하는 앞쪽 거리 [m] — 예시 값
SKY, GRASS, ROAD = (150, 180, 215), (70, 130, 60), (95, 95, 100)  # RGB

# 구간: (길이 [m], 곡률 κ [1/m], 이름). κ > 0 좌회전, κ < 0 우회전 — 예시
SEGMENTS = (
    (10.0, 0.0, "직진"),
    (np.pi / 2 * 10.0, -1 / 10.0, "우회전"),      # 반지름 10 m, 90°
    (12.0, 0.0, "직진"),
    (np.pi / 2 * 12.0, 1 / 12.0, "좌회전"),       # 반지름 12 m, 90°
    (8.0, 0.0, "직진"),
    (np.radians(35) * 18.0, 1 / 18.0, "S자(좌)"),  # 반지름 18 m, 35°
    (np.radians(35) * 18.0, -1 / 18.0, "S자(우)"),
    (50.0, 0.0, "직진"),
)


class SyntheticRoad:
    """구간별 상수 곡률 κ(s)로 만든 합성 도로 중심선과 전방 카메라 렌더러."""

    def __init__(self, segments=SEGMENTS, ds=DS):
        n_per = [int(round(length / ds)) for length, _, _ in segments]
        kappa = np.repeat([k for _, k, _ in segments], n_per)
        seg = np.repeat(np.arange(len(segments)), n_per)
        self.names = tuple(name for _, _, name in segments)
        self.seg = np.append(seg, seg[-1])          # 샘플 i가 속한 구간
        self.psi = np.concatenate([[0.0], np.cumsum(kappa * ds)])
        mid = self.psi[:-1] + kappa * ds / 2        # 중점 방향으로 적분
        step = ds * np.stack([np.cos(mid), np.sin(mid)], axis=1)
        self.xy = np.vstack([[0.0, 0.0], np.cumsum(step, axis=0)])
        self.ds = ds

    def __len__(self):
        return len(self.psi)

    def offset_pose(self, i, e):
        """샘플 i에서 오른쪽으로 e [m] 떨어진 위치와 도로 방향."""
        p = self.psi[i]
        return self.xy[i] + e * np.array([np.sin(p), -np.cos(p)]), p

    def locate(self, x, y, i_hint):
        """i_hint 근처의 가장 가까운 샘플 i와 부호 있는 횡오차 e (오른쪽 +)."""
        lo, hi = max(0, i_hint - 40), min(len(self), i_hint + 200)
        d2 = (self.xy[lo:hi, 0] - x) ** 2 + (self.xy[lo:hi, 1] - y) ** 2
        i = lo + int(np.argmin(d2))
        p = self.psi[i]
        e = (x - self.xy[i, 0]) * np.sin(p) - (y - self.xy[i, 1]) * np.cos(p)
        return i, float(e)

    def render(self, x, y, psi, i):
        """차량 자세 (x, y, ψ)에서 본 합성 전방 화면 (H, W, 3) uint8.

        지면 행 r의 거리 d = F·h_cam / (r − 수평선 + ½)에서, 차량 좌표로 옮긴
        중심선의 횡위치를 보간해 도로 폭만큼 도로 색으로 칠한다(Mock).
        """
        img = np.empty((IMG_H, IMG_W, 3), dtype=np.uint8)
        img[:HORIZON], img[HORIZON:] = SKY, GRASS
        last = min(i + int(VIEW / self.ds), len(self) - 1)
        idx = np.arange(i, last + 1, 10)
        dx, dy = self.xy[idx, 0] - x, self.xy[idx, 1] - y
        fwd = dx * np.cos(psi) + dy * np.sin(psi)       # 차량 앞쪽 거리
        right = dx * np.sin(psi) - dy * np.cos(psi)     # 차량 오른쪽 거리
        cos_rel = np.cos(self.psi[idx] - psi)
        back = np.flatnonzero(np.diff(fwd) <= 1e-6)     # 앞으로 가는 부분만
        m = back[0] + 1 if back.size else len(fwd)
        fwd, right, cos_rel = fwd[:m], right[:m], cos_rel[:m]
        d = F_PX * CAM_H / (np.arange(HORIZON, IMG_H) - HORIZON + 0.5)
        seen = (d >= fwd[0]) & (d <= fwd[-1])
        yc = np.interp(d, fwd, right)                   # 행별 도로 중심
        half = ROAD_HALF / np.maximum(np.interp(d, fwd, cos_rel), 0.25)
        lat = (np.arange(IMG_W) + 0.5 - IMG_W / 2) * d[:, None] / F_PX
        on_road = (np.abs(lat - yc[:, None]) <= half[:, None]) & seen[:, None]
        img[HORIZON:][on_road] = ROAD
        return img


class FakeCarClient:
    """airsim.CarClient의 메서드 이름(camelCase 그대로)을 흉내 낸 Mock.

    Mock 규약: setCarControls 한 번에 세계가 DT만큼 진행하고, 차량은 운동학적
    자전거 모델로 움직인다(steering > 0이면 오른쪽). 도로 중심에서 |e| > E_HIT
    로 벗어나면 충돌로 보고한다. airsim의 reset() 설명("reset 뒤에는
    enableApiControl을 다시 불러야 한다")에 맞춰, reset() 뒤에는 API 제어가
    꺼지고 그 상태의 명령은 거부한다.
    """

    def __init__(self, road=None, seed=0, e0_max=0.0, psi0_max=0.0):
        self.road = SyntheticRoad() if road is None else road
        self.rng = np.random.default_rng(seed)
        self.e0_max, self.psi0_max = e0_max, psi0_max
        self.calls, self.starts = [], []    # 호출 기록, 주행별 시작 자세
        self.reset()                        # 첫 자세 — 기록에서는 지운다
        self.calls.clear()
        self.starts.clear()

    # AirSim 메서드 ----------------------------------------------------------
    def confirmConnection(self):
        self.calls.append("confirmConnection")
        return True

    def enableApiControl(self, is_enabled):
        self.calls.append(f"enableApiControl({is_enabled})")
        self.api = bool(is_enabled)

    def reset(self):
        """출발점으로 되돌린다. 시작 횡오차 · 방향 흔들림은 seed 고정 난수."""
        e0 = float(self.rng.uniform(-self.e0_max, self.e0_max))
        dpsi = float(self.rng.uniform(-self.psi0_max, self.psi0_max))
        self.i = int(round(START_S / self.road.ds))
        (self.x, self.y), psi = self.road.offset_pose(self.i, e0)
        self.psi, self.v, self.e = psi + dpsi, 0.0, e0
        self.api, self.collided = False, False
        self.log = []          # 명령마다 (throttle, steering, brake, e, 구간)
        self.calls.append("reset")
        self.starts.append((e0, dpsi))

    def simGetImages(self, requests):
        self.calls.append("simGetImages")
        if any(q.compress or q.pixels_as_float for q in requests):
            raise ValueError("Mock은 비압축 uint8 요청만 받음 (compress=False)")
        img = self.road.render(self.x, self.y, self.psi, self.i)
        return [ImageResponse(img.tobytes(), IMG_H, IMG_W) for _ in requests]

    def setCarControls(self, controls):
        self.calls.append("setCarControls")
        if not self.api:
            raise RuntimeError("API 제어가 꺼져 있음: enableApiControl(True) 먼저")
        a, s, b = controls.throttle, controls.steering, controls.brake
        self.v += DT * (V_PER_THROTTLE * a - self.v) / T_V
        self.v = max(0.0, self.v - BRAKE_DECEL * b * DT)
        wheel = MAX_WHEEL * float(np.clip(s, -1.0, 1.0))
        self.psi -= self.v / WHEELBASE * np.tan(wheel) * DT
        self.x += self.v * np.cos(self.psi) * DT
        self.y += self.v * np.sin(self.psi) * DT
        self.i, self.e = self.road.locate(self.x, self.y, self.i)
        self.collided |= abs(self.e) > E_HIT        # 도로 이탈 = 충돌 (Mock)
        self.log.append((a, s, b, self.e, int(self.road.seg[self.i])))

    def simGetCollisionInfo(self):
        self.calls.append("simGetCollisionInfo")
        return CollisionInfo(self.collided)


# ── 모델 대역 (Mock) — 원 Keras 모델이 아님 ─────────────────────────────
class LaneCentreMock:
    """루프를 돌리려고 손으로 쓴 조향 규칙. 원 Keras 모델의 구조가 아니다.

    관찰 행(지면 약 3.5 ~ 8 m 앞)마다 도로 색 픽셀의 가운데가 화면 중심에서
    벗어난 정도 o ∈ [−1, 1]을 구하고, 평균에 이득을 곱해 조향을 낸다.
    Keras Model.predict처럼 (B, h, w, n_c) 배치를 받아 (B, 1)을 돌려준다.
    """
    gain = 1.5                                  # 이득 — 예시 값
    rows = slice(HORIZON + 5, HORIZON + 13)     # 관찰 행 — 예시 값

    def row_centres(self, frame):
        """관찰 행마다 도로 색 픽셀의 가운데 열 [px] (도로가 없는 행은 NaN)."""
        rgb = frame[self.rows, :, :3].astype(int)
        road = np.abs(rgb - np.array(ROAD)).sum(axis=-1) <= 12
        n = road.sum(axis=1)
        total = (road * (np.arange(frame.shape[1]) + 0.5)).sum(axis=1)
        return np.divide(total, n, out=np.full(len(n), np.nan), where=n > 0)

    def steering(self, frame):
        """프레임 1장 → 조향 (도로가 안 보이면 0)."""
        half_w = frame.shape[1] / 2
        c = self.row_centres(frame)
        o = (c[~np.isnan(c)] - half_w) / half_w     # o ∈ [−1, 1], 오른쪽 +
        return self.gain * float(o.mean()) if o.size else 0.0

    def predict(self, x):
        """(B, h, w, n_c) 배치 → (B, 1) — 장마다 steering()."""
        x = np.asarray(x)
        return np.array([[self.steering(f)] for f in x], dtype=np.float32)


class ZeroSteerMock:
    """직진 고정 대조군(Mock) — 화면과 상관없이 조향 0."""

    def predict(self, x):
        return np.zeros((len(x), 1), dtype=np.float32)


class RecordingModel:
    """predict의 입력 프레임과 출력을 기록하는 래퍼(데모 · 테스트용).

    전처리를 넣어야 할 때도 이렇게 model을 감싸 drive()에 주입한다.
    """

    def __init__(self, inner):
        self.inner, self.inputs, self.outputs = inner, [], []

    def predict(self, x):
        y = self.inner.predict(x)
        self.inputs.append(np.array(x, copy=True))
        self.outputs.append(np.array(y, copy=True))
        return y


# ── 데모 (Mock · 합성 데이터) ───────────────────────────────────────────
E0_MAX = 0.6                  # 평가 시작 횡오차 범위 [m] — 예시 값
PSI0_MAX = np.radians(6.0)    # 평가 시작 방향 오차 범위 [rad] — 예시 값
SEED = 0                      # 시작 자세 난수 seed — 예시 값


def run_demo(seed=SEED):
    """데모 전체를 계산해 dict로 돌려준다(출력은 main에서)."""
    client, model = FakeCarClient(seed=seed), RecordingModel(LaneCentreMock())
    steer, collided = drive(client, model, REQUEST, K_STEPS)
    loop = {"client": client, "model": model, "steer": steer,
            "collided": collided}
    protocol = {}
    for key, policy in (("A", LaneCentreMock()), ("B", ZeroSteerMock())):
        c = FakeCarClient(seed=seed, e0_max=E0_MAX, psi0_max=PSI0_MAX)
        C, flags, frames = evaluate_collisions(c, policy, REQUEST)
        protocol[key] = {"C": C, "flags": flags, "frames": frames,
                         "starts": c.starts, "resets": c.calls.count("reset"),
                         "drives": c.calls.count("confirmConnection")}
    return {"loop": loop, "protocol": protocol}


def _pick_frames(log, names):
    """곡선 구간마다 가운데 프레임과 마지막 주행 명령의 프레임 번호."""
    segs = np.array([entry[4] for entry in log[:-1]])   # 마지막은 안전 정지
    picks = []
    for j, name in enumerate(names):
        hit = np.flatnonzero(segs == j)
        if name != "직진" and hit.size:
            picks.append(int(hit[hit.size // 2]))
    return picks + [len(segs) - 1]


def _ascii_frame(frame, centres, rows):
    """화면을 글자로: # 도로, . 잔디, | 관찰 행의 도로 중심, ^ 화면 중심."""
    out = []
    for r in range(HORIZON + 2, IMG_H, 3):
        road = np.abs(frame[r].astype(int) - np.array(ROAD)).sum(-1) <= 12
        chars = ["#" if road[c] else "." for c in range(0, IMG_W, 2)]
        k = r - rows.start                      # 관찰 행 안에서의 번호
        if 0 <= k < len(centres) and not np.isnan(centres[k]):
            chars[min(int(centres[k] // 2), len(chars) - 1)] = "|"
        out.append("".join(chars))
    out.append(" " * (IMG_W // 4) + "^")
    return out


def main():
    """Mock 데모의 세 구간(loop · frame · protocol)을 계산값 그대로 출력."""
    out = run_demo()
    lp = out["loop"]
    client, model, steer = lp["client"], lp["model"], lp["steer"]
    log, names, calls = client.log, client.road.names, client.calls
    x0, n = model.inputs[0], len(steer)
    per_frame = calls[2:5]                      # 첫 프레임의 호출 3개
    regular = calls[2:-1] == per_frame * n      # 모든 프레임이 같은 순서
    drive_cmds, stop = log[:-1], log[-1]        # 마지막 명령 = 안전 정지
    stopped = calls[-1] == "setCarControls" and (stop[0], stop[2]) == (0, 1)
    fixed = all(a == THROTTLE and b == BRAKE for a, _, b, _, _ in drive_cmds)

    print("=== loop ===")
    print("Mock 클라이언트 · 모델 대역 · 합성 도로 (실측 아님)")
    print("준비 " + " → ".join(calls[:2]))
    print((f"반복 ×{n} " + " → ".join(per_frame)) if regular
          else "프레임별 호출 순서 불규칙")
    print(f"버퍼 {x0.size} B → reshape{x0.shape[1:]} → predict {x0.shape}")
    print(f"{'k':>4}{'δ_k':>8}{'throttle':>10}{'brake':>7}{'e_k [m]':>9}"
          "  구간")
    for k in _pick_frames(log, names):
        a, s, b, e, j = log[k]
        print(f"{k:>4}{s:>+8.3f}{a:>10.2f}{b:>7.2f}{e:>+9.2f}  {names[j]}")
    print(f"프레임 {n}장 · predict {len(model.inputs)}회 · "
          f"{'충돌' if lp['collided'] else '충돌 없음'} · "
          f"{'끝에 안전 정지' if stopped else '안전 정지 없음'}")
    print(f"명령 {len(drive_cmds)}개 "
          + (f"모두 throttle {THROTTLE} · brake {BRAKE:g}" if fixed
             else "고정 값 위반")
          + f", steering 값 {len(set(steer))}가지")

    print("=== frame ===")
    k = _pick_frames(log, names)[0]
    frame = model.inputs[k][0]
    mock = LaneCentreMock()
    print(f"합성 카메라 프레임 k = {k} · {names[log[k][4]]} 중 (Mock 렌더러)")
    for line in _ascii_frame(frame, mock.row_centres(frame), mock.rows):
        print("  " + line)
    print(f"# 도로  . 잔디  | 관찰 행 도로 중심  ^ 화면 중심 → "
          f"δ = {float(model.outputs[k][0, 0]):+.3f}")

    print("=== protocol ===")
    pr = out["protocol"]
    print(f"Mock 정책 2개 · 합성 도로 · N = {N_RUNS} (원 프로젝트 결과 아님)")
    print(f"시작 자세 {len(pr['A']['starts'])}개 (예시 · seed {SEED}): "
          f"|e_0| ≤ {E0_MAX} m, |Δψ_0| ≤ {np.degrees(PSI0_MAX):.0f}°")
    titles = {"A": "모델 대역 LaneCentreMock",
              "B": "직진 고정 대조군 ZeroSteerMock (δ ≡ 0)"}
    for key in ("A", "B"):
        r = pr[key]
        print(f"[{key}] {titles[key]}")
        print("    c_j  " + " ".join(str(c) for c in r["flags"])
              + f"   C = {r['C']} / {N_RUNS}")
        print("    n_j  " + " ".join(f"{m:>3}" for m in r["frames"]))
    a, b = pr["A"], pr["B"]
    if (a["resets"], a["drives"]) == (b["resets"], b["drives"]):
        print(f"정책마다 reset() {a['resets']}회 · "
              f"Algorithm 1 {a['drives']}회")
    else:
        print("두 정책의 호출 횟수가 다름")
    print("두 정책의 시작 자세 " + ("같음" if a["starts"] == b["starts"]
                                   else "다름"))


if __name__ == "__main__":
    main()
