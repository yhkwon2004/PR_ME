"""Connect to the project's local AirSim multirotor session."""
from dataclasses import dataclass
from io import BytesIO
from math import atan2, cos, sin
from pathlib import Path
from secrets import randbelow
import socket
import sys
from time import sleep

try:
    import msgpack
except ModuleNotFoundError:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".deps"))
    import msgpack

import numpy as np
from PIL import Image

PORT = 41451
VEHICLE = "Drone"
CAMERA = "front_center"
Z_TARGET = -5.0
ACTION_LIMITS = np.array([2.0, 1.0, 42.0], dtype=np.float32)


@dataclass
class State:
    x: float
    y: float
    z: float
    yaw: float
    time_ns: int


@dataclass
class Observation:
    rgb: np.ndarray
    depth: np.ndarray
    time_ns: int
    state: State


class AirSim:
    # AirSim's synchronous MessagePack RPC wire format is shared by car and multirotor.
    def __init__(self, port=PORT):
        self.connection = None
        self.vehicle = "" if port == PORT else VEHICLE
        endpoint = ("127.0.0.1", port)
        try:
            self.connection = socket.create_connection(endpoint, 12)
        except OSError as exc:
            if getattr(exc, "winerror", None) != 10048:
                raise
            for attempt in range(8):
                try:
                    self.connection = socket.create_connection(endpoint, 12, ("127.0.0.1", 55000 + randbelow(9000)))
                    break
                except OSError as retry:
                    if getattr(retry, "winerror", None) != 10048 or attempt == 7:
                        raise
        self.inbox = msgpack.Unpacker(raw=False, strict_map_key=False, max_buffer_size=16 << 20,
                                       unicode_errors="surrogateescape")
        self.sequence = 0

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.connection.close()

    def call(self, method, *args):
        self.sequence += 1
        self.connection.sendall(msgpack.packb([0, self.sequence, method, args], use_bin_type=True))
        while True:
            for kind, sequence, error, result in self.inbox:
                if kind != 1 or sequence != self.sequence:
                    raise RuntimeError(f"Unexpected RPC response to {method}")
                if error is not None:
                    raise RuntimeError(f"{method}: {error!r}")
                return result
            block = self.connection.recv(65536)
            if not block:
                raise ConnectionError(f"AirSim disconnected during {method}")
            self.inbox.feed(block)

    def verify(self):
        if not self.call("ping"):
            raise RuntimeError("AirSim did not answer the connection probe")
        return self.state()

    def state(self):
        state = self.call("getMultirotorState", self.vehicle)
        pose = state["kinematics_estimated"]
        position = pose["position"]
        q = pose["orientation"]
        w, x, y, z = (q[f"{axis}_val"] for axis in "wxyz")
        yaw = atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))
        return State(*(position[f"{axis}_val"] for axis in "xyz"), yaw, state["timestamp"])

    def observe(self):
        requests = [
            {"camera_name": CAMERA, "image_type": 0, "pixels_as_float": False, "compress": True},
            {"camera_name": CAMERA, "image_type": 2, "pixels_as_float": True, "compress": False},
        ]
        scene, depth = self.call("simGetImages", requests, self.vehicle)
        payload = scene["image_data_uint8"]
        if isinstance(payload, str):
            payload = payload.encode("utf-8", "surrogateescape")
        if not payload or not depth["image_data_float"]:
            raise RuntimeError("AirSim did not return complete RGB and depth observations")
        with Image.open(BytesIO(bytes(payload))) as png:
            rgb = np.asarray(png.convert("RGB"))
        distances = np.asarray(depth["image_data_float"], dtype=np.float32)
        distances = distances.reshape(depth["height"], depth["width"])
        return Observation(rgb, distances, scene["time_stamp"], self.state())

    def prepare(self):
        self.call("simPause", False)
        self.call("reset")
        sleep(0.25)
        self.call("enableApiControl", True, self.vehicle)
        if not self.call("armDisarm", True, self.vehicle):
            raise RuntimeError("AirSim did not arm the multirotor")
        self.move(np.zeros(3), 3.0)
        if abs(self.state().z - Z_TARGET) > 1.0:
            raise RuntimeError("Multirotor did not reach the target altitude")

    def move(self, action, duration, heading=None):
        if not np.isfinite(action).all():
            raise ValueError("Action contains a nonfinite value")
        forward, right, yaw = np.clip(action, -ACTION_LIMITS, ACTION_LIMITS).tolist()
        heading = self.state().yaw if heading is None else heading
        north = cos(heading) * forward - sin(heading) * right
        east = sin(heading) * forward + cos(heading) * right
        self.call("moveByVelocityZ", north, east, Z_TARGET, duration, 0,
                  {"is_rate": True, "yaw_or_rate": yaw}, self.vehicle)

    def collision(self):
        return bool(self.call("simGetCollisionInfo", self.vehicle)["has_collided"])

    def finish(self):
        # Reset this isolated simulator to its start pose after a run or interruption.
        self.call("reset")
