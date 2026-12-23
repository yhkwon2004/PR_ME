"""저장소 원본(src/drone_lab/flight.py)을 고치지 않고 불러와 합성 입력으로 돌려 본다 — 시뮬레이터 · PyTorch 없이 NumPy만.

  python3 -I demo.py

여기 나오는 값은 모두 합성 입력의 계산값이다. AirSim 실행 기록은 저장소의 README.md에 있다.
"""
from math import cos, radians, sin
from pathlib import Path
import sys
import types

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE / "src"))
# msgpack(시뮬레이터 통신) · Pillow(PNG 읽기)는 여기서 쓰지 않으므로 빈 모듈로 대신한다
sys.modules.setdefault("msgpack", types.ModuleType("msgpack"))
sys.modules.setdefault("PIL", types.ModuleType("PIL"))
sys.modules["PIL"].Image = types.ModuleType("PIL.Image")

import numpy as np  # noqa: E402
from drone_lab import flight  # noqa: E402
from drone_lab.sim import State, Z_TARGET  # noqa: E402

FAR = 20.0  # 앞이 트인 깊이 [m]


def expert():
    print("=== expert ===")
    print("yaw   target    goal(body)     ahead   forward right   yaw")
    print("[deg] [deg]   fwd    right      [m]     [m/s] [m/s] [deg/s]")
    cases = [(0, 0, FAR), (0, 20, FAR), (30, 20, FAR), (0, -45, FAR), (0, 100, FAR), (0, 0, 2.6), (0, 0, 1.1)]
    for yaw, bearing, ahead in cases:
        state = State(0.0, 0.0, Z_TARGET, radians(yaw), 0)
        target = np.array([6.0 * cos(radians(bearing)), 6.0 * sin(radians(bearing))])
        goal = flight.local_goal(target, state)
        forward, right, rate = flight.expert(goal, np.array([FAR, ahead, FAR], dtype=np.float32)) + 0.0
        print(f"{yaw:4d} {bearing:6d} {goal[0]:7.2f} {goal[1]:+7.2f} {ahead:9.1f} {forward:9.2f} {right:+5.2f} {rate:+7.1f}")


def guard():
    print("=== guard ===")
    print("proposed          depth L/C/R [m]   dist  sent              cut")
    cases = [
        ((1.8, 0.2, 10.0), (20.0, 20.0, 20.0), 6.0),   # 그대로 통과
        ((1.8, 0.2, 10.0), (20.0, 20.0, 20.0), 1.2),   # 목표가 1.2 m 앞 — 속도 상한이 거리로 내려간다
        ((1.8, 0.2, 10.0), (20.0, 1.4, 20.0), 6.0),    # 앞이 1.45 m보다 가깝다
        ((1.8, -0.5, 0.0), (1.2, 20.0, 20.0), 6.0),    # 왼쪽이 막혔는데 왼쪽으로 가려 한다
        ((1.8, 0.5, 0.0), (1.2, 20.0, 20.0), 6.0),     # 왼쪽이 막혔지만 오른쪽으로 간다
        ((2.6, 1.4, -60.0), (20.0, 20.0, 20.0), 6.0),  # 세 값 모두 한계 밖
    ]
    for proposed, depth, distance in cases:
        sent, cut = flight.bounded_action(proposed, np.array(depth, dtype=np.float32), distance)
        row = " ".join(f"{v:+5.1f}" for v in proposed)
        out = " ".join(f"{v:+5.1f}" for v in sent + 0.0)
        print(f"{row}  {' '.join(f'{d:4.1f}' for d in depth)} {distance:6.1f}  {out} {'yes' if cut else 'no'}")


if __name__ == "__main__":
    expert()
    guard()
