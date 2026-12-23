"""움직이는 설명 화면(src/demos/clicker-dft.js)이 쓰는 값 — 사이트에 실린 public/code/pressure-clicker/behavior_score.py를 그대로 불러
합성 세션 A · B · C의 4채널 압력(시드 0)을 꺼내고, 브라우저 쪽 계산과 견줄 답(expect)을 함께 적는다.

    python3 scripts/demos/clicker_dft.py    → src/demos/data/clicker-dft.json
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # public/code 안에 __pycache__를 남기지 않는다
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "public/code/pressure-clicker"))
import numpy as np  # noqa: E402
import behavior_score as bs  # noqa: E402

demo = bs.run_demo()
data = {
    "fs": bs.FS, "pMin": bs.P_MIN, "pMax": bs.P_MAX, "tau": bs.TAU, "tStim": bs.T_STIM, "tauHigh": bs.TAU_HIGH,
    "sessions": [{"id": s["name"], "rate": s["rate"], "delay": s["delay"],
                  "P": [[round(float(v) * 100) for v in ch] for ch in s["P"]]} for s in demo],   # 1/100 kPa
    "expect": [{"f_peak": s["f_peak"], "latency": float(s["latency"]), "mu": round(float(s["mu"]), 4),
                "mag": [round(float(v), 3) for v in bs.dft_magnitude(s["xbar"])[:41]],
                "none": bs.response_latency(s["xbar"], bs.T_STIM, tau=bs.TAU_HIGH) is None} for s in demo],
}
dst = ROOT / "src/demos/data/clicker-dft.json"
dst.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf8")
print(dst, dst.stat().st_size)
for s in demo:
    x = s["xbar"]
    m = bs.dft_magnitude(x)
    print(s["name"], s["rate"], s["f_peak"], s["delay"], s["latency"], "xmax", x.max().round(3), "Pmax", s["P"].max().round(1),
          "mag", m[:8].round(1), m[1:].max().round(2), "8Hz 뒤 최대", m[41:].max().round(2), "다음", np.sort(m[1:])[-3:].round(1))
