"""움직이는 설명 화면(src/demos/posture-rula.js)이 쓰는 값 — 사이트에 실린 public/code/worker-posture-ios/posture_rula.py를 그대로 불러
데모의 합성 4자세 · 30프레임 키포인트 잡음(시드 0, σ 1 px)을 꺼내고, 브라우저 쪽 계산과 견줄 답(expect)을 함께 적는다.

    python3 scripts/demos/posture_rula.py    → src/demos/data/posture-rula.json
"""
import dataclasses
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # public/code 안에 __pycache__를 남기지 않는다
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "public/code/worker-posture-ios"))
import numpy as np  # noqa: E402
import posture_rula as pr  # noqa: E402

rng = np.random.default_rng(pr.SEED)
ev = pr.RulaEvaluator(weight=0)
poses, expect = [], []
for label, name, pose in pr.POSES:
    clean = pr.synth_keypoints(pose)
    whole = pr.synth_keypoints(pose, round_px=True)
    samples, noise = [], []
    for _ in range(pr.WINDOW):
        kp = pr.synth_keypoints(pose, rng, pr.SIGMA)
        noise += [round(float(v) * 100) for k in pr.KEYPOINTS for v in kp[k] - clean[k]]   # 1/100 px
        samples.append(pr.measure_joint_angles(kp))
        out = ev.push(samples[-1])
    grade, r = out
    poses.append({"id": label, "name": name, "pose": list(dataclasses.astuple(pose)), "noise": noise})
    expect.append({"kp": [int(v) for k in pr.KEYPOINTS for v in whole[k]],
                   "one": [round(v, 4) for v in pr.measure_joint_angles(whole)],
                   "avg": [round(v, 4) for v in pr.average_angles(samples)],
                   "parts": list(r.parts), "A": r.score_a, "B": r.score_b, "C": r.score, "grade": grade})
data = {"poses": poses, "expect": expect, "captures": [s for _, s in ev.captures], "range": list(pr.rula_score_range(0))}
dst = ROOT / "src/demos/data/posture-rula.json"
dst.write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf8")
print(dst, dst.stat().st_size)
for p, e in zip(poses, expect):
    print(p["id"], e["one"], e["avg"], e["parts"], e["A"], e["B"], e["C"], e["grade"])
