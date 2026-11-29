#!/usr/bin/env python3
"""drive_loop.py 단위 테스트 — 외부 라이브러리 없이 plain assert로 확인합니다.

    python3 -I test_drive_loop.py    # 모두 통과하면 마지막 줄에 ok

확인하는 성질
  · 식 (1): 버퍼 → (h, w, n_c) 복원은 행 우선, 채널 수는 버퍼 크기로 정하고
    복사 없는 view (프레임당 추가 복사 없음)
  · Algorithm 1: confirmConnection → enableApiControl(True)가 먼저,
    프레임마다 simGetImages → setCarControls → simGetCollisionInfo 한 번씩,
    요청 q는 그대로 전달
  · 불변식: 보낸 주행 명령은 모두 throttle 0.3 · brake 0, |δ_k| ≤ 1
    (±inf는 잘리고 NaN은 보내지 않음), steering만 프레임마다 다시 계산
  · 추론: 프레임 1장당 predict 1회, 입력은 1/1 배치 (1, h, w, n_c)
  · 충돌이 보고된 프레임에서 멈추고, 어떤 경로로 끝나든 안전 정지를 보냄
  · 주입: airsim.CarControls처럼 키워드로 만드는 명령 클래스를 그대로 받음
  · Mock이 쓰는 이름은 airsim 1.8.1에 실제로 있는 이름
  · Algorithm 2: 주행마다 reset() 뒤 Algorithm 1, C = Σ c_j, n_j ≤ K
  · Mock 세계 · 모델 대역의 기본 성질, 데모 출력이 계산값과 일치 · 결정성 ·
    페이지 표시 제한, algo.json이 가리키는 구간 · 메서드가 코드에 있음
"""
import contextlib
import io
import json
import os
import re
import sys

import numpy as np

# -I(격리 모드)에서는 스크립트 폴더가 sys.path에 없으므로 직접 넣는다.
# 공개 폴더에 __pycache__를 남기지 않도록 바이트코드는 쓰지 않는다.
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import drive_loop as m  # noqa: E402

REQ = m.REQUEST

# airsim 1.8.1(PyPI 배포본)의 client.py · types.py에서 확인한 이름.
# Mock은 이 이름만 흉내 내야 실제 CarClient를 그대로 주입할 수 있다.
AIRSIM_CAR_CLIENT = {"confirmConnection", "enableApiControl", "reset",
                     "simGetImages", "setCarControls", "simGetCollisionInfo"}
AIRSIM_CAR_CONTROLS = ("throttle", "steering", "brake", "handbrake",
                       "is_manual_gear", "manual_gear", "gear_immediate")
AIRSIM_IMAGE_REQUEST = (("camera_name", None), ("image_type", None),
                        ("pixels_as_float", False), ("compress", True))


# ── 테스트용 대역 ───────────────────────────────────────────────────────
class StubClient:
    """고정 화면을 주고, collide_at번째 프레임에서 충돌을 보고하는 최소 대역."""

    def __init__(self, h=3, w=4, n_c=3, collide_at=None):
        self.h, self.w = h, w
        self.buf = (np.arange(h * w * n_c) % 256).astype(np.uint8).tobytes()
        self.collide_at, self.frames = collide_at, 0
        self.calls, self.sent, self.requests = [], [], []

    def confirmConnection(self):
        self.calls.append("confirmConnection")

    def enableApiControl(self, flag):
        self.calls.append(("enableApiControl", flag))

    def simGetImages(self, requests):
        self.calls.append("simGetImages")
        self.requests.append(list(requests))
        self.frames += 1
        return [m.ImageResponse(self.buf, self.h, self.w)]

    def setCarControls(self, u):
        self.calls.append("setCarControls")
        self.sent.append((u.throttle, u.steering, u.brake))

    def simGetCollisionInfo(self):
        self.calls.append("simGetCollisionInfo")
        return m.CollisionInfo(self.frames == self.collide_at)


class StubClientWithReset(StubClient):
    """reset()으로 프레임 수를 0으로 되돌리는 대역 (Algorithm 2용)."""

    def reset(self):
        self.calls.append("reset")
        self.frames = 0


class ConstModel:
    """항상 같은 값을 내는 모델 — 호출과 입력 모양을 기록."""

    def __init__(self, value):
        self.value, self.shapes = value, []

    def predict(self, x):
        self.shapes.append(np.shape(x))
        return np.array([[self.value]], dtype=np.float32)


class ScriptedModel:
    """n번째 호출(1부터)에서 예외를 내거나 NaN을 내고, 그 밖에는 0."""

    def __init__(self, fail_at=None, nan_at=None):
        self.fail_at, self.nan_at, self.n = fail_at, nan_at, 0

    def predict(self, x):
        self.n += 1
        if self.n == self.fail_at:
            raise RuntimeError("추론 실패 (테스트)")
        return np.full((1, 1), np.nan if self.n == self.nan_at else 0.0)


class KeywordOnlyControls:
    """airsim.CarControls처럼 키워드 인자로 만드는 명령 클래스."""

    def __init__(self, *, throttle=0.0, steering=0.0, brake=0.0):
        self.throttle, self.steering, self.brake = throttle, steering, brake


def expect_raises(exc, fn, *args, **kw):
    try:
        fn(*args, **kw)
    except exc:
        return
    raise AssertionError(f"{exc.__name__}가 나지 않음")


# ── 식 (1) · get_screen_rgb ────────────────────────────────────────────
def test_screen_rgb_row_major():
    h, w = 3, 4
    for n_c in (3, 4):                                # RGB · RGBA 버퍼 모두
        img = m.get_screen_rgb(StubClient(h, w, n_c), REQ)
        assert img.shape == (h, w, n_c) and img.dtype == np.uint8
        r, c, ch = np.indices(img.shape)
        assert np.array_equal(img, ((r * w + c) * n_c + ch) % 256)


def test_screen_rgb_is_zero_copy_view():
    client = StubClient(3, 4, 3)
    img = m.get_screen_rgb(client, REQ)
    assert not img.flags.owndata and not img.flags.writeable
    assert np.shares_memory(img, np.frombuffer(client.buf, dtype=np.uint8))


def test_screen_rgb_rejects_bad_buffer():
    client = StubClient(3, 4, 3)
    client.buf = client.buf[:-1]                      # 크기가 h·w로 안 나뉨
    expect_raises(ValueError, m.get_screen_rgb, client, REQ)


# ── Algorithm 1 · drive ────────────────────────────────────────────────
def test_call_order():
    client = StubClient()
    q = m.ImageRequest("front", m.SCENE, False, False)  # 기본 요청과 다른 것
    steer, hit = m.drive(client, ConstModel(0.1), q, 5)
    assert (len(steer), hit) == (5, False)
    assert client.calls[:2] == ["confirmConnection",
                                ("enableApiControl", True)]
    frame_calls = ["simGetImages", "setCarControls", "simGetCollisionInfo"]
    assert client.calls[2:-1] == frame_calls * 5
    assert client.calls[-1] == "setCarControls"       # 안전 정지
    assert client.requests == [[q]] * 5               # 요청 q 그대로


def test_fixed_throttle_brake_and_steering_updates():
    client, model = m.FakeCarClient(), m.LaneCentreMock()
    steer, hit = m.drive(client, model, REQ, m.K_STEPS)
    assert not hit and len(steer) == m.K_STEPS
    drive_cmds, stop = client.log[:-1], client.log[-1]
    assert len(drive_cmds) == m.K_STEPS
    assert all(a == m.THROTTLE == 0.3 for a, *_ in drive_cmds)
    assert all(b == m.BRAKE == 0.0 for _, _, b, *_ in drive_cmds)
    assert all(abs(s) <= 1.0 for _, s, *_ in drive_cmds)
    assert [s for _, s, *_ in drive_cmds] == steer
    assert len(set(steer)) > 50                       # 프레임마다 다시 계산
    assert (stop[0], stop[2]) == (0.0, 1.0)           # 끝에 안전 정지
    # 곡선 구간에서 조향 부호가 곡률과 반대(우회전 κ < 0 → δ > 0)
    for j, (_, kappa, _) in enumerate(m.SEGMENTS):
        s_j = [s for _, s, _, _, g in drive_cmds if g == j]
        if kappa != 0 and s_j:
            assert np.sign(np.median(s_j)) == -np.sign(kappa), j


def test_one_inference_per_frame_batch_of_one():
    client = m.FakeCarClient()
    model = m.RecordingModel(m.LaneCentreMock())
    steer, _ = m.drive(client, model, REQ, 30)
    assert len(model.inputs) == len(steer) == client.calls.count(
        "simGetImages") == 30
    assert all(x.shape == (1, m.IMG_H, m.IMG_W, 3) for x in model.inputs)
    outs = [float(y[0, 0]) for y in model.outputs]
    assert np.allclose(outs, steer, atol=1e-6)        # 출력 첫 값 = 조향


def test_steering_clipped():
    for value, expect in ((5.0, 1.0), (-7.0, -1.0), (0.25, 0.25),
                          (np.inf, 1.0), (-np.inf, -1.0)):
        client = StubClient()
        steer, _ = m.drive(client, ConstModel(value), REQ, 3)
        assert np.allclose(steer, expect)
        assert all(abs(s) <= 1.0 for _, s, _ in client.sent)


def test_nan_output_never_sent():
    client = StubClient()
    expect_raises(ValueError, m.drive, client, ScriptedModel(nan_at=3),
                  REQ, 10)
    assert client.frames == 3                         # 3번째 프레임에서 멈춤
    assert len(client.sent) == 3                      # 주행 2개 + 안전 정지
    assert not any(np.isnan(s) for _, s, _ in client.sent)
    assert (client.sent[-1][0], client.sent[-1][2]) == (0.0, 1.0)


def test_stops_at_first_collision():
    client = StubClient(collide_at=4)
    steer, hit = m.drive(client, ConstModel(0.0), REQ, 100)
    assert hit and len(steer) == 4 and client.frames == 4
    assert client.sent[-1][0] == 0.0 and client.sent[-1][2] == 1.0


def test_collision_on_last_frame():
    # c = 1이어도 n = K일 수 있다: "c = 0이면 n = K"는 한 방향만 성립
    steer, hit = m.drive(StubClient(collide_at=5), ConstModel(0.0), REQ, 5)
    assert hit and len(steer) == 5


def test_zero_steps():
    client = StubClient()
    assert m.drive(client, ConstModel(0.3), REQ, 0) == ([], False)
    assert client.sent == [(0.0, 0.0, 1.0)]           # 안전 정지만


def test_collision_frame_matches_mock_physics():
    client = m.FakeCarClient()
    steer, hit = m.drive(client, m.ZeroSteerMock(), REQ, m.K_STEPS)
    errs = [e for _, _, _, e, _ in client.log[:-1]]
    n = len(steer)
    assert hit and n == len(errs) < m.K_STEPS
    assert abs(errs[-1]) > m.E_HIT                    # 이 프레임에서 이탈
    assert all(abs(e) <= m.E_HIT for e in errs[:-1])  # 그 전에는 도로 안


def test_safe_stop_on_exception():
    client = StubClient()
    expect_raises(RuntimeError, m.drive, client, ScriptedModel(fail_at=3),
                  REQ, 10)
    assert len(client.sent) == 3                      # 주행 2개 + 안전 정지
    assert client.sent[-1][0] == 0.0 and client.sent[-1][2] == 1.0


def test_injected_controls_factory():
    client = StubClient()
    m.drive(client, ConstModel(-0.2), REQ, 2, controls=KeywordOnlyControls)
    assert client.sent[:2] == [(0.3, np.float32(-0.2).item(), 0.0)] * 2
    assert client.sent[2] == (0.0, 0.0, 1.0)


def test_fake_client_requires_api_control():
    client = m.FakeCarClient()                        # 만든 직후: 꺼짐
    expect_raises(RuntimeError, client.setCarControls, m.CarControls())
    client.enableApiControl(True)
    client.setCarControls(m.CarControls(throttle=0.3))
    client.reset()                                    # airsim처럼 다시 꺼짐
    expect_raises(RuntimeError, client.setCarControls, m.CarControls())


def test_fake_client_rejects_compressed_request():
    client = m.FakeCarClient()
    for q in (m.ImageRequest("0", m.SCENE),           # airsim 기본: PNG
              m.ImageRequest("0", m.SCENE, True, False)):
        expect_raises(ValueError, client.simGetImages, [q])
    (r,) = client.simGetImages([REQ])
    assert len(r.image_data_uint8) == r.height * r.width * 3


def test_mock_names_exist_in_airsim():
    public = {k for k, v in vars(m.FakeCarClient).items()
              if callable(v) and not k.startswith("_")}
    assert public == AIRSIM_CAR_CLIENT, public ^ AIRSIM_CAR_CLIENT
    fields = [f.name for f in m.dataclasses.fields(m.CarControls)]
    assert tuple(fields) == AIRSIM_CAR_CONTROLS[:len(fields)]
    req = [(f.name, None if f.default is m.dataclasses.MISSING else f.default)
           for f in m.dataclasses.fields(m.ImageRequest)]
    assert tuple(req) == AIRSIM_IMAGE_REQUEST
    assert not REQ.compress and not REQ.pixels_as_float and REQ.image_type == 0


# ── Algorithm 2 · evaluate_collisions ──────────────────────────────────
def test_protocol_counts():
    kw = {"seed": 3, "e0_max": m.E0_MAX, "psi0_max": m.PSI0_MAX}
    cz = m.FakeCarClient(**kw)
    C, flags, frames = m.evaluate_collisions(cz, m.ZeroSteerMock(), REQ)
    assert C == m.N_RUNS == 10 and flags == [1] * 10
    assert cz.calls.count("reset") == 10
    assert cz.calls.count("enableApiControl(True)") == 10
    ca = m.FakeCarClient(**kw)
    C2, flags2, frames2 = m.evaluate_collisions(ca, m.LaneCentreMock(), REQ)
    assert C2 == sum(flags2) and 0 <= C2 <= m.N_RUNS
    assert all(n <= m.K_STEPS for n in frames + frames2)
    assert all(n == m.K_STEPS for n, c in zip(frames2, flags2) if not c)
    assert cz.starts == ca.starts                     # 같은 시작 자세 10개
    assert len(set(cz.starts)) == 10                  # 주행마다 다른 자세
    assert all(abs(e) <= m.E0_MAX and abs(p) <= m.PSI0_MAX
               for e, p in cz.starts)


def test_protocol_call_order_per_run():
    client = StubClientWithReset(collide_at=2)
    m.evaluate_collisions(client, ConstModel(0.0), REQ, n_runs=3, n_steps=5)
    head = ["reset", "confirmConnection", ("enableApiControl", True)]
    starts = [k for k, c in enumerate(client.calls) if c == "reset"]
    assert len(starts) == 3
    assert all(client.calls[k:k + 3] == head for k in starts)


def test_protocol_small_n():
    C, flags, frames = m.evaluate_collisions(
        StubClientWithReset(collide_at=2), ConstModel(0.0), REQ, n_runs=3,
        n_steps=5)
    assert (C, flags, frames) == (3, [1, 1, 1], [2, 2, 2])


# ── Mock 세계 · 모델 대역 ───────────────────────────────────────────────
def test_road_geometry():
    road = m.SyntheticRoad()
    steps = np.linalg.norm(np.diff(road.xy, axis=0), axis=1)
    assert np.allclose(steps, m.DS, atol=1e-9)        # 호 길이 매개화
    total_turn = sum(length * k for length, k, _ in m.SEGMENTS)
    assert abs(road.psi[-1] - total_turn) < 1e-2
    assert abs(total_turn) < 1e-9                     # 우 90° · 좌 90° · S자
    i, e = road.locate(*road.offset_pose(500, 1.25)[0], 480)
    assert i == 500 and abs(e - 1.25) < 1e-9          # 오른쪽 + 규약


def test_renderer_and_mock_sign():
    road, model = m.SyntheticRoad(), m.LaneCentreMock()
    i = 100                                           # 첫 직진 구간
    deltas = {}
    for e in (-1.0, 0.0, 1.0):                        # 중심 왼쪽 · 위 · 오른쪽
        (x, y), psi = road.offset_pose(i, e)
        img = road.render(x, y, psi, i)
        assert img.shape == (m.IMG_H, m.IMG_W, 3)
        assert (img[:m.HORIZON] == m.SKY).all()
        deltas[e] = float(model.predict(img[None])[0, 0])
    assert abs(deltas[0.0]) < 0.05                    # 가운데면 거의 0
    assert deltas[-1.0] > 0.1 and deltas[1.0] < -0.1  # 중심 쪽으로 조향


def test_mock_model_no_road():
    img = np.zeros((1, m.IMG_H, m.IMG_W, 3), dtype=np.uint8)
    assert m.LaneCentreMock().predict(img).shape == (1, 1)
    assert m.LaneCentreMock().predict(img)[0, 0] == 0.0


def test_mock_model_batch():
    road, model = m.SyntheticRoad(), m.LaneCentreMock()
    frames = [road.render(*road.offset_pose(100, e)[0], 0.0, 100)
              for e in (-1.0, 1.0)]
    y = model.predict(np.stack(frames))
    assert y.shape == (2, 1) and y[0, 0] > 0 > y[1, 0]
    assert m.ZeroSteerMock().predict(np.stack(frames)).shape == (2, 1)


def test_demo_road_margin():
    # 데모 주행이 끝나도 앞쪽에 렌더링 거리 VIEW 이상의 도로가 남는다
    client = m.run_demo()["loop"]["client"]
    assert (len(client.road) - 1 - client.i) * m.DS > m.VIEW


# ── 데모 출력 · 결정성 · 페이지 표시 제한 ──────────────────────────────
def _run_main():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        m.main()
    return buf.getvalue()


def _sections(out):
    parts = re.split(r"^=== (.+) ===$", out, flags=re.M)[1:]
    return dict(zip(parts[0::2], (p.strip("\n").split("\n")
                                  for p in parts[1::2])))


def test_demo_deterministic_and_section_limits():
    out = _run_main()
    assert out == _run_main()
    sec = _sections(out)
    assert list(sec) == ["loop", "frame", "protocol"], list(sec)
    for lines in sec.values():
        assert 1 <= len(lines) <= 12, len(lines)
        assert all(len(line) <= 64 for line in lines)
    assert "Mock" in sec["loop"][0] and "Mock" in sec["protocol"][0]
    assert "원 프로젝트 결과 아님" in sec["protocol"][0]
    assert "ms" not in out                            # 시간 수치는 찍지 않음
    assert "%" not in out                             # 정확도 등 비율도 없음


def test_demo_output_matches_state():
    demo, sec = m.run_demo(), _sections(_run_main())
    client, steer = demo["loop"]["client"], demo["loop"]["steer"]
    n = len(steer)
    assert client.calls[2:-1] == ["simGetImages", "setCarControls",
                                  "simGetCollisionInfo"] * n
    assert any(line.startswith(f"반복 ×{n} simGetImages")
               for line in sec["loop"])
    assert f"steering 값 {len(set(steer))}가지" in sec["loop"][-1]
    assert "끝에 안전 정지" in sec["loop"][-2]
    for key in ("A", "B"):
        r = demo["protocol"][key]
        assert any(f"C = {r['C']} / {m.N_RUNS}" in line
                   for line in sec["protocol"])
        assert r["resets"] == r["drives"] == m.N_RUNS


def test_code_regions_fit_page():
    src = open(os.path.join(HERE, "drive_loop.py"), encoding="utf-8").read()
    found = re.findall(r"# \[region:(\w+)\]\n(.*?)# \[end:\1\]\n", src, re.S)
    assert [name for name, _ in found] == ["loop", "protocol"]
    for _, body in found:
        lines = body.rstrip("\n").split("\n")
        assert len(lines) <= 26 and all(len(x) <= 76 for x in lines)


def test_algo_json_refs():
    spec = json.load(open(os.path.join(HERE, "algo.json"), encoding="utf-8"))
    src = open(os.path.join(HERE, "drive_loop.py"), encoding="utf-8").read()
    sec = _sections(_run_main())
    text = json.dumps(spec, ensure_ascii=False)
    for it in spec["items"]:
        assert f"# [region:{it['code']['region']}]" in src
        assert it["run"]["section"] in sec
    # 명세에 적힌 client 메서드는 모두 Mock(= airsim 이름)에 있다
    used = set(re.findall(r"client\.(\w+)\(", text))
    assert used and used <= AIRSIM_CAR_CLIENT, used - AIRSIM_CAR_CLIENT


if __name__ == "__main__":
    tests = [(k, v) for k, v in sorted(globals().items())
             if k.startswith("test_") and callable(v)]
    for name, fn in tests:
        fn()
    print(f"{len(tests)} tests passed")
    print("ok")
