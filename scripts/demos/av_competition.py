"""움직이는 설명 화면 av-mission · av-yolo · av-parking이 쓰는 값 — 사이트에 실린 public/code/av-competition/av_missions.py를
그대로 불러 돌리면서 매 주기의 합성 센서 측정값만 받아 적는다(원본은 고치지 않고 함수를 감싸서 엿본다).
브라우저는 이 측정값을 받아 차선 선택 · 상태 전이 · 조향 · 차 움직임을 다시 계산하고, 결과를 expect와 견준다.

    python3 scripts/demos/av_competition.py [av-mission|av-yolo|av-parking]
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True  # public 폴더에 __pycache__를 남기지 않게
sys.path.insert(0, str(ROOT / "public/code/av-competition"))
import numpy as np  # noqa: E402
import av_missions as av  # noqa: E402

B36 = "0123456789abcdefghijklmnopqrstuvwxyz"
two = lambda n: B36[n // 36] + B36[n % 36]  # noqa: E731  정수 0~1295 → 두 글자


def pack(vals, off):
    """정수 열 → 두 글자씩. 범위를 벗어나면 멈춘다."""
    out = [int(v) + off for v in vals]
    assert min(out) >= 0 and max(out) < 1296, (min(out), max(out))
    return "".join(two(v) for v in out)


def runs(vals):
    """None이 섞인 정수 열 → [[시작, "두 글자 열"], …]"""
    out, k = [], 0
    while k < len(vals):
        if vals[k] is None:
            k += 1
            continue
        a = k
        while k < len(vals) and vals[k] is not None:
            k += 1
        out.append([a, pack(vals[a:k], 0)])
    return out


class Spy:
    """av 모듈의 함수를 잠깐 감싸 부를 때마다 fn(결과, *인자)를 부른다."""

    def __init__(self, **hooks):
        self.hooks, self.old = hooks, {}

    def __enter__(self):
        for name, fn in self.hooks.items():
            f = self.old[name] = getattr(av, name)

            def wrap(*a, _f=f, _fn=fn, **k):
                r = _f(*a, **k)
                _fn(r, *a)
                return r
            setattr(av, name, wrap)

    def __exit__(self, *_):
        for name, f in self.old.items():
            setattr(av, name, f)


def save(name, data):
    dst = ROOT / f"src/demos/data/{name}.json"
    dst.write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf8")
    print(dst.relative_to(ROOT), dst.stat().st_size)


def mission(x2, x3):
    S = dict(pose=[], ny=[], np=[], c0=[], c1=[], side=[], lab=[], z=[], d=[], lane=[], st=[])
    back = -(av.LIDAR_X + av.R_OH + av.M_BACK)

    def frame(_, pts, y_lidar, psi):
        y, th = S["pose"][-1][1:]
        S["ny"].append(round((y_lidar - av.LIDAR_X * math.sin(psi) - y) * 10))
        S["np"].append(round(math.degrees(psi - th) * 200))

    def lane(r, P, cur):
        flag = 0
        for j, key in ((0, "c0"), (1, "c1")):
            c = av.clearance(P, j, 0.0)
            S[key].append(None if math.isinf(c) else int(c // 10))          # 10 mm로 내림: 문턱 비교는 그대로
            if av.clearance(P, j, back) <= 0.0:                             # 차 옆(뒤 끝 ~ 라이다)에 장애물
                flag |= 1 << j
        S["side"].append(flag)
        S["lane"].append(r)

    def step(r, st, lane_, light, z, gone):
        S["st"].append(r)
        S["lab"].append(S["_lab"] or "-")
        S["z"].append(None if z is None else math.ceil(z / 10))             # 10 mm로 올림: Ẑ ≤ 1600 비교는 그대로

    with Spy(lidar_scan=lambda r, pose, *_: S["pose"].append(pose), to_lane_frame=frame, choose_lane=lane,
             vote=lambda r, hist, *_: S.__setitem__("_lab", hist[-1]), mission_step=step,
             servo_step=lambda r, *_: S["d"].append(r[0])):
        out = av.run_mission_a(x2, x3)
    n = len(S["st"])
    side = [[k, S["side"][k]] for k in range(n) if k == 0 or S["side"][k] != S["side"][k - 1]]
    lab = "".join(S["lab"])
    first = len(lab) - len(lab.lstrip("-"))
    P = S["pose"]
    return {
        "x2": x2, "x3": x3, "n": n, "ny": pack(S["ny"], 648), "np": pack(S["np"], 648),
        "c0": runs(S["c0"]), "c1": runs(S["c1"]), "side": side, "lab": [first, lab[first:]], "z": runs(S["z"]),
        "expect": {
            "events": [[round(t, 1), round(xf), st] for t, xf, st, _ in out["events"]],
            "pose": [[k, round(P[k][0], 1), round(P[k][1], 1), round(math.degrees(P[k][2]), 2)] for k in range(0, n, 40)],
            "stop_gap": round(out["stop_gap"]), "t_green": round(out["t_green"], 1), "t_go": round(out["t_go"], 1),
            "changes": out["n_change"], "gaps": [round(g) for g in out["gaps"]], "edge": round(out["edge_min"]),
        },
    }


def av_mission():
    save("av-mission", {"cases": {f"{x2 / 1000:.0f}-{x3 / 1000:.0f}": mission(x2, x3) for x2, x3 in ((7e3, 14e3), (6e3, 15e3), (8e3, 13e3))}})


def av_yolo():
    outs, boxes = [], []
    with Spy(synth_output=lambda r, *_: outs.append(r.copy()), decode=lambda r, *_: boxes.append(r)):
        r = av.yolo_demo()
    entry = lambda t, nd: [[int(i), int(j), int(b)] + [round(float(x), nd) for x in t[i, j, b]]  # noqa: E731
                           for i, j, b in np.argwhere(t[..., 4] > -3)]
    one = outs[0]
    b, sc, cl = boxes[0]
    save("av-yolo", {
        "t": pack(np.clip(np.round(one.ravel() * 100), -648, 647).astype(int).tolist(), 648),   # 13 × 13 × 5 × 8, 0.01 간격
        "obj": entry(one, 4),                                                                     # 신호등을 심은 칸은 넉넉한 자릿수로
        "frames": [entry(t, 3) for t in outs[1:]],                                                # 20프레임: τ를 넘을 수 있는 칸만
        "expect": {"n_cand": r["n_cand"], "n_keep": r["n_keep"], "score": round(r["score"], 4), "cls": r["cls"],
                   "cands": [[round(float(v), 2) for v in x] + [round(float(s), 4), int(c)] for x, s, c in zip(b, sc, cl)],
                   "z": round(r["z"], 1), "iou_truth": round(av.iou(r["det"], r["truth"]), 4),
                   "truth": [round(float(v), 2) for v in r["truth"]],
                   "raw": "".join(c or "-" for c in r["raw"]), "voted": "".join(c or "-" for c in r["voted"])},
    })


def parking(slot, y_in):
    S = dict(pose=[], found=[], near=[], both=[], sp=[], p=[])

    def scan(r, pose, *_):
        S["pose"].append(pose)
        pts = av.scan_to_xy(r)
        near = pts[(pts[:, 1] < -500.0) & (np.abs(pts[:, 0]) < 800.0)]
        S["near"].append(round(float(np.median(near[:, 1])), 1) if len(near) else None)
        S["both"].append(bool(len(av.window(r, 75, 105, av.LIDAR_MIN, av.D_IN_LAT)) and len(av.window(r, 255, 285, av.LIDAR_MIN, av.D_IN_LAT))))
        S["found"].append(None)
        S["sp"].append(None)

    def found(r, *_):
        S["found"][-1] = None if r is None else [round(float(r[0]), 1), round(float(r[1]), 1)]

    def pose_of(r, *_):
        S["sp"][-1] = None if r is None else [round(float(r[0]), 1), round(math.degrees(r[1]), 2)]

    with Spy(lidar_scan=scan, find_slot=found, slot_pose=pose_of, servo_step=lambda r, *_: S["p"].append(r[0])):
        out = av.run_parking(slot, y_in)
    P, n = S["pose"], len(S["pose"])
    search = round(dict((b, a) for a, b in out["log"])["PASS"] / av.DT)
    t_in, t_out = (round(dict((b, a) for a, b in out["log"])[k] / av.DT) for k in ("BACK", "HOLD"))
    return {
        "slot": slot, "y_in": y_in, "n": n, "found": S["found"][:search], "near": S["near"][:search],
        "from": t_in, "both": "".join("01"[b] for b in S["both"][t_in:t_out]), "sp": S["sp"][t_in:t_out],
        "expect": {"width": round(out["width"], 1), "lat0": round(out["lat0"], 1), "lat": round(out["lat"], 1),
                   "head": round(out["head"], 2), "gap": round(out["gap_min"]), "hold": round(out["hold"], 1), "inside": out["inside"],
                   "out": bool(out["out"]), "log": [[round(t, 1), s] for t, s in out["log"]],
                   "pose": [[k, round(P[k][0], 1), round(P[k][1], 1), round(math.degrees(P[k][2]), 2)] for k in range(0, n, 20)]},
    }


def av_parking():
    save("av-parking", {"cases": {str(s): parking(s, 1650.0) for s in av.CANDIDATES}})


jobs = {"av-mission": av_mission, "av-yolo": av_yolo, "av-parking": av_parking}
for key in sys.argv[1:] or jobs:
    jobs[key]()
