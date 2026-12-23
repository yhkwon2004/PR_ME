"""움직이는 설명 화면(src/demos/gps-waypoint.js)의 답(expect) — 사이트에 실린 public/code/pixhawk-drone/gps_waypoint.py를
그대로 불러 합성 임무(wrap 있음 · 없음)를 돌린 결과를 적는다. 화면은 같은 계산을 브라우저에서 다시 한다.

    python3 scripts/demos/gps_waypoint.py    → src/demos/data/gps-waypoint.json
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
# 이 파일과 원본의 이름이 같으므로 원본 폴더를 맨 앞에 둔다
sys.path.insert(0, str(ROOT / "public/code/pixhawk-drone"))
import gps_waypoint as gps  # noqa: E402

out = gps.run_demo()


def pack(r, every):
    return {"done": r["done"], "t_end": round(r["t_end"], 6), "flown": round(r["flown"], 6), "max_r": r["max_abs_r"],
            "switches": [[i, round(t, 6), round(d, 6)] for i, t, d in r["switches"]], "p_end": [round(x, 12) for x in r["p_end"]],
            "every": every, "trace": [[round(float(x), 9) for x in row] for row in r["trace"][::every]]}


nw = out["nowrap"]
data = {
    "cfg": {k: getattr(gps.CFG, k) for k in ("v", "dt", "k_psi", "r_max", "r_acc", "t_max")},
    "home": gps.HOME, "psi0": gps.PSI0, "mission": gps.MISSION,
    "expect": {"wrap": pack(out["run"], 20), "raw": pack(nw, 100), "e0": [out["e0_wrap"], out["e0_raw"]],
               "d_raw": round(float(gps.haversine(nw["p_end"], gps.MISSION[len(nw["switches"])])), 6)},
}
dst = ROOT / "src/demos/data/gps-waypoint.json"
dst.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf8")
print(dst, dst.stat().st_size, data["expect"]["wrap"]["switches"], data["expect"]["d_raw"])
