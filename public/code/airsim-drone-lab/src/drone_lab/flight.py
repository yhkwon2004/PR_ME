"""Collect scripted flights and evaluate policies with the same waypoint interface."""
from dataclasses import asdict
from math import atan2, cos, degrees, hypot, radians, sin
from pathlib import Path
from time import perf_counter_ns
import json

import numpy as np
from PIL import Image

from .sim import AirSim, Z_TARGET

STEP_S = 0.24
ARRIVAL_M = 0.85
TRAIN = ((-44, 5.5), (-29, 6.4), (-15, 5.4), (0, 7.0), (14, 6.2), (28, 5.5), (45, 5.8))
VAL = ((-37, 6.0), (7, 5.8), (36, 6.4))
TEST = ((-22, 6.0), (20, 6.2), (39, 5.5))
PATROL = ((-18, 3.2), (-5, 5.8), (10, 8.0))
INTENT = "지정한 웨이포인트로 비행"


def local_goal(target, state):
    x, y = target - (state.x, state.y)
    c, s = cos(state.yaw), sin(state.yaw)
    return np.array([c * x + s * y, -s * x + c * y], dtype=np.float32)


def clearance(depth):
    height, width = depth.shape
    band = depth[height * 3 // 8: height * 5 // 8, width // 8: width * 7 // 8]
    sectors = []
    for patch in np.array_split(band, 3, axis=1):
        valid = patch[np.isfinite(patch) & (patch > 0.05)]
        if len(valid) < patch.size / 3:
            raise RuntimeError("AirSim depth frame is incomplete")
        sectors.append(np.percentile(valid, 15))
    return np.array(sectors, dtype=np.float32)


def waypoint_prior(goal):
    heading = atan2(goal[1], goal[0])
    speed = min(2.0, 0.85 * hypot(*goal)) * max(0.0, cos(heading))
    right = np.clip(0.24 * goal[1], -0.60, 0.60)
    yaw = np.clip(1.55 * degrees(heading), -42.0, 42.0)
    return np.array([speed, right, yaw], dtype=np.float32)


def expert(goal, depth):
    action = waypoint_prior(goal)
    action[0] *= np.clip((depth[1] - 1.1) / 3.0, 0.0, 1.0)
    return action


def bounded_action(action, depth, distance):
    # This independent near-field guard is used by both evaluation and collection.
    action = np.asarray(action, dtype=np.float32).copy()
    if action.shape != (3,) or not np.isfinite(action).all():
        raise ValueError("Expected three finite body-frame action values")
    previous = action.copy()
    action[0] = np.clip(action[0], 0, min(2.0, distance))
    action[1] = np.clip(action[1], -1.0, 1.0)
    action[2] = np.clip(action[2], -42.0, 42.0)
    if depth[1] < 1.45:
        action[0] = 0.0
    if (depth[0] < 1.45 and action[1] < 0) or (depth[2] < 1.45 and action[1] > 0):
        action[1] = 0.0
    return action, not np.allclose(action, previous)


def run_episode(sim, waypoints, max_steps, policy=None):
    sim.prepare()
    origin = sim.state()
    targets = [np.array([origin.x + length * cos(origin.yaw + radians(bearing)),
                         origin.y + length * sin(origin.yaw + radians(bearing))])
               for bearing, length in waypoints]
    target_index = 0
    rows, frames = [], []
    outcome = "step_limit"
    last_stamp = 0
    for step in range(max_steps + 1):
        frame = sim.observe()
        state = frame.state
        goal = local_goal(targets[target_index], state)
        distance = hypot(*goal)
        if sim.collision():
            outcome = "collision"
            break
        if hypot(state.x - origin.x, state.y - origin.y) > 13 or abs(state.z - Z_TARGET) > 1.5:
            outcome = "flight_boundary"
            break
        if distance <= ARRIVAL_M:
            target_index += 1
            if target_index == len(targets):
                outcome = "reached"
                break
            goal = local_goal(targets[target_index], state)
            distance = hypot(*goal)
        if step == max_steps:
            break
        if frame.time_ns <= last_stamp:
            raise RuntimeError("AirSim returned a repeated or out-of-order RGB timestamp")
        last_stamp = frame.time_ns
        depth = clearance(frame.depth)
        t = perf_counter_ns()
        proposed = expert(goal, depth) if policy is None else policy(frame.rgb, goal)
        inference_ms = (perf_counter_ns() - t) / 1e6
        action, guarded = bounded_action(proposed, depth, distance)
        if policy is None:
            frames.append(frame.rgb)
        row = {
            "step": step, "waypoint": target_index + 1, "rgb_time_ns": frame.time_ns, "state": asdict(state),
            "goal_body_m": goal.tolist(), "clearance_m": depth.tolist(),
            "action": action.tolist(), "policy_action": proposed.tolist(),
            "guarded": guarded, "inference_ms": inference_ms,
        }
        rows.append(row)
        sim.move(action, STEP_S, heading=state.yaw)
    summary = {"intent": INTENT, "waypoints_bearing_deg_range_m": waypoints,
               "targets_ned_xy_m": [target.tolist() for target in targets], "waypoints_reached": target_index,
               "start": asdict(origin), "end": asdict(state),
               "final_range_m": distance, "outcome": outcome, "steps": len(rows),
               "limited_steps": sum(row["guarded"] for row in rows)}
    if rows:
        summary["inference_p95_ms"] = float(np.percentile([row["inference_ms"] for row in rows], 95))
    return summary, rows, frames, frame.rgb


def save_json(path, value):
    pending = path.with_suffix(".pending")
    pending.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    pending.replace(path)


def save_data(folder, name, rows, frames):
    pending = folder / f"{name}.pending"
    with pending.open("xb") as stream:
        np.savez_compressed(
            stream, rgb=np.stack(frames),
            rgb_time_ns=np.array([r["rgb_time_ns"] for r in rows], dtype=np.uint64),
            state_time_ns=np.array([r["state"]["time_ns"] for r in rows], dtype=np.uint64),
            pose_ned_radians=np.array([[r["state"][k] for k in ("x", "y", "z", "yaw")] for r in rows],
                                      dtype=np.float32),
            **{k: np.array([r[k] for r in rows], dtype=np.float32)
               for k in ("goal_body_m", "clearance_m", "action")},
        )
    pending.replace(folder / f"{name}.npz")


def run(port: int, out: Path, max_steps: int, policy=None, patrol=False):
    cases_by_split = (("test", TEST),) if policy else (("train", TRAIN), ("val", VAL))
    routes = (("patrol", (PATROL,)),) if patrol else (
        (split, tuple((goal,) for goal in cases)) for split, cases in cases_by_split
    )
    summaries = []
    with AirSim(port) as sim:
        sim.verify()
        out.mkdir(parents=True, exist_ok=False)
        try:
            for split, cases in routes:
                for number, waypoints in enumerate(cases, 1):
                    name = f"{split}-{number:02}"
                    summary, rows, frames, last = run_episode(sim, waypoints, max_steps, policy)
                    summaries.append({"name": name, **summary})
                    save_json(out / f"{name}.json", {"summary": summary, "steps": rows})
                    if frames:
                        save_data(out, name, rows, frames)
                    if number == 1 or split == "test":
                        Image.fromarray(last).save(out / f"{name}-camera.png")
                    print(f"{name} {summary['outcome']} steps={summary['steps']} "
                          f"final={summary['final_range_m']:.2f} m", flush=True)
        finally:
            sim.finish()
    report = {"step_s": STEP_S, "arrival_m": ARRIVAL_M, "flight_z_ned_m": Z_TARGET, "sim_port": port,
              "episodes": summaries, "total_samples": sum(s["steps"] for s in summaries),
              "reached": sum(s["outcome"] == "reached" for s in summaries),
              "collisions": sum(s["outcome"] == "collision" for s in summaries)}
    save_json(out / "report.json", report)
    return report
