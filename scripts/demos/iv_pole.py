"""움직이는 설명 화면(src/demos/iv-pole.js)이 쓰는 값 — 사이트에 실린 public/code/iot-iv-pole/iv_anomaly.py를 그대로 불러
같은 합성 신호와 같은 예시 가중치를 꺼내고, 브라우저 쪽 계산과 견줄 답(expect)을 함께 적는다.

    python3 scripts/demos/iv_pole.py    → src/demos/data/iv-pole.json
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "public/code/iot-iv-pole"))
import numpy as np  # noqa: E402
import iv_anomaly as iv  # noqa: E402

out = iv.run_demo()
rng_demo, _ = map(np.random.default_rng, np.random.SeedSequence(0).spawn(2))
z = iv.demo_trace(rng_demo)
w = iv.kalman_filter(z)
s = iv.encode_states(w, out["v_n"])
labels = {t: iv.classify(out["params"], iv.fold_pattern(s, t))[0] for t in range(out["t_ready"] + 16, len(z))}
data = {
    "z": [round(float(x), 4) for x in z],
    "params": {k: [round(float(x), 5) for x in v.ravel()] for k, v in out["params"].items()},
    "expect": {"v_n": round(out["v_n"], 4), "t_ready": out["t_ready"],
               "attempts": [[a, round(v, 3), ok] for a, v, ok in out["attempts"]],
               "states": "".join("-0+"[int(x) + 1] for x in s), "labels": "".join({"정상": "n", "급속": "r", "폐색": "o"}[labels[t]] for t in sorted(labels))},
}
dst = ROOT / "src/demos/data/iv-pole.json"
dst.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf8")
print(dst, dst.stat().st_size, data["expect"]["attempts"], data["expect"]["labels"])
