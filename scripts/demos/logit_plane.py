"""움직이는 설명 화면(src/demos/logit-plane.js)이 쓰는 값 — 사이트에 실린 public/code/ai-detector/logit_detector.py를
그대로 불러 합성 예시 벡터 · 예시 가중치 · 문턱을 꺼내고, 브라우저 쪽 계산과 견줄 답(expect)을 함께 적는다.
half는 그 코드가 bias를 고른 까닭으로 적어 둔 입력(모든 x_i = 0.5일 때 z = 0)이다.

    python3 scripts/demos/logit_plane.py    → src/demos/data/logit-plane.json
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "public/code/ai-detector"))
import numpy as np  # noqa: E402
import logit_detector as ld  # noqa: E402

xs = {"demo": ld.EXAMPLE_X, "half": np.full(ld.D, 0.5)}
data = {
    "features": list(ld.FEATURES), "bands": list(ld.BANDS), "theta": [ld.THETA_REAL, ld.THETA_AI],
    "w": ld.EXAMPLE_W.tolist(), "b": ld.EXAMPLE_B, "x": {k: v.tolist() for k, v in xs.items()}, "expect": {},
}
for k, x in xs.items():
    z, p, name = ld.decide(x, ld.EXAMPLE_W, ld.EXAMPLE_B)
    data["expect"][k] = {"s": round(float(x @ ld.EXAMPLE_W), 6), "z": round(float(z), 6), "p": round(float(p), 6), "band": str(name)}
dst = ROOT / "src/demos/data/logit-plane.json"
dst.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf8")
print(dst, dst.stat().st_size, data["expect"])
