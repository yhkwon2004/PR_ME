"""저장소 원본(src/car_lab)을 고치지 않고 불러와 합성 입력으로 돌려 본다 — 시뮬레이터 없이 NumPy만.

  python3 -I demo.py

여기 나오는 값은 모두 합성 입력 · 예시 차량 모델의 계산값이다. AirSim 실측 기록은 저장소의 STUDY.md에 있다.
"""
from contextlib import redirect_stdout
from math import cos, inf, sin, tan
from pathlib import Path
import csv
import io
import sys
import tempfile
import types

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE / "src"))
# sim.py가 부르는 msgpack은 시뮬레이터 통신용 — 여기서는 통신하지 않으므로 빈 모듈로 대신한다
sys.modules.setdefault("msgpack", types.ModuleType("msgpack"))

import numpy as np  # noqa: E402
from car_lab import drive as drive_module  # noqa: E402
from car_lab.predict import Predictor  # noqa: E402
from car_lab.route import Route  # noqa: E402
from car_lab.sim import State  # noqa: E402

ROUTE = Route()


def pursuit():
    print("=== pursuit ===")
    print(f"route {ROUTE.length:.1f} m, {len(ROUTE.points)} points")
    print("  x[m]  y[m]  v[m/s] offset  look[m]  kappa[1/m]  steer")
    cases = [
        (30.0, -0.55, 6.0, 0.0),     # 직선, 경로 위
        (30.0, 0.45, 6.0, 0.0),      # 직선, 경로에서 오른쪽으로 1 m
        (30.0, -0.55, 4.0, -1.85),   # 왼쪽 회피 경로
        (30.0, -0.55, 4.0, 1.85),    # 오른쪽 회피 경로
        (119.0, -0.55, 4.0, 0.0),    # 첫 코너 진입
    ]
    for x, y, v, offset in cases:
        state = State(x, y, -0.58, 0.0, v, 0)
        s, _ = ROUTE.locate(state)
        steering, kappa = ROUTE.steer(state, s, offset)
        print(f"{x:6.1f} {y:5.2f} {v:7.1f} {offset:+6.2f} {2.7 + 0.46 * v:8.2f}"
              f" {kappa:+11.4f} {steering:+6.3f}")


def block(x, ys):
    """한 줄로 늘어선 표면점 — 칸마다 2점이 넘어야 물체로 묶인다"""
    return np.array([(x, y) for y in ys for _ in range(3)])


def choose():
    print("=== choose ===")
    print("scene                v TTC[s] move mode            offset target")
    lane = np.arange(-3.75, 3.75, 0.5)
    scenes = [
        ("clear road", 6.0, []),
        ("cube 12 m ahead", 6.0, [block(42.0, [-0.75, -0.25])]),
        ("cube, left taken", 6.0, [block(42.0, [-2.75, -2.25, -0.75, -0.25])]),
        ("wall 6 m ahead", 6.0, [block(36.0, lane)]),
        ("wall 10 m, slow", 3.0, [block(40.0, lane)]),
        ("cube at 10 m/s", 6.0, [block(x, [-0.55]) for x in (52.25, 50.25, 48.25)]),
        ("same cube, parked", 6.0, [block(48.25, [-0.55])]),
    ]
    for name, v, frames in scenes:
        state = State(30.0, -0.55, -0.58, 0.0, v, 0)
        s, _ = ROUTE.locate(state)
        predictor = Predictor()
        for k, points in enumerate(frames):
            predictor.observe(points, 1_000_000_000 + k * 200_000_000, state)
        d = predictor.choose(ROUTE, state, s, 8.2, 8.2)
        ttc = "clear" if d.ttc == inf else f"{d.ttc:.1f}"
        print(f"{name:17} {v:4.1f} {ttc:>6} {d.moving:4d} {d.mode:15} {d.offset:+6.2f} {d.speed:6.1f}")


class ToyCar:
    """예시 차량 모델 — 가속 5.0·gas, 감속 7.0·brake, 구름 저항 0.10·v, 조향은 예측기와 같은 자전거 모델"""
    port = 0

    def __init__(self, x):
        self.now = State(x, -0.55, -0.58, 0.0, 0.0, 0)
        self.command = (0.0, 0.0, 1.0)

    def enable(self): pass
    def collision(self): return None
    def state(self): return self.now
    def obstacles(self, _): return np.empty((0, 2)), self.now.time_ns
    def control(self, steering=0.0, throttle=0.0, brake=0.0): self.command = (steering, throttle, brake)
    def park(self): self.command = (0.0, 0.0, 1.0)

    def advance(self, dt):
        c, (steering, throttle, brake) = self.now, self.command
        speed = max(0.0, c.speed + dt * (5.0 * throttle - 7.0 * brake - 0.10 * c.speed))
        step = (c.speed + speed) / 2 * dt
        turn = step * tan(steering * 0.61) / 2.75
        self.now = State(c.x + step * cos(c.yaw + turn / 2), c.y + step * sin(c.yaw + turn / 2), c.z,
                         c.yaw + turn, speed, c.time_ns + round(dt * 1e9))


def speed():
    """원본 drive()를 그대로 부르고, 시계와 차량만 합성으로 바꿔 넣는다"""
    print("=== speed ===")
    car = ToyCar(60.0)
    drive_module.monotonic = lambda: car.now.time_ns / 1e9
    drive_module.sleep = car.advance
    with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()):
        out = Path(folder) / "run"
        drive_module.drive(car, ROUTE, 0, drive_module.CRUISE_MPS, out, timeout=12.0)
        with (out / "telemetry.csv").open(encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream))
    print("t[s]  x[m]   v[m/s] target   gas  brake  mode")
    for t in (0.0, 0.5, 1.0, 2.0, 4.0, 6.0, 8.0, 9.0, 10.0, 11.0):
        r = min(rows, key=lambda row: abs(float(row["elapsed_s"]) - t))
        print(f"{float(r['elapsed_s']):4.1f} {float(r['x_ned_m']):6.1f} {float(r['speed_mps']):7.2f}"
              f" {float(r['target_speed_mps']):6.2f} {float(r['throttle']):6.2f} {float(r['brake']):5.2f}  {r['decision']}")


if __name__ == "__main__":
    pursuit()
    choose()
    speed()
