"""움직이는 설명 화면(src/demos/nav2-astar.js · pure-pursuit.js)이 쓰는 값 — 사이트에 실린
public/code/ros2-nav2/nav_grid.py를 그대로 불러 실제 지도(map.pgm)를 줄여 적고, 브라우저 쪽 계산과 견줄 답(expect)을 함께 둔다.

    python3 scripts/demos/nav2_astar.py    → src/demos/data/nav2-astar.json · pure-pursuit.json
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "public/code/ros2-nav2"))
import numpy as np  # noqa: E402
import nav_grid as nav  # noqa: E402

out = nav.run_demo()
grid, cost, d, path = out["grid"], out["cost"], out["d"], out["path"]


def runs(flat):
    """같은 값이 이어지는 칸 수 — 글자(u 미확인 · f 빈 곳 · o 벽) + 길이(1이면 생략)."""
    cut = np.r_[0, np.flatnonzero(np.diff(flat)) + 1, flat.size]
    name = {nav.UNKNOWN: "u", nav.FREE: "f", nav.OCC: "o"}
    return "".join(name[int(flat[a])] + (str(b - a) if b - a > 1 else "") for a, b in zip(cut[:-1], cut[1:]))


def moves(cells):
    """셀 경로 → 이동 번호(nav.MOVES의 순서) 글자열."""
    key = {(di, dj): str(k) for k, (di, dj, _) in enumerate(nav.MOVES)}
    return "".join(key[(b[0] - a[0], b[1] - a[1])] for a, b in zip(cells[:-1], cells[1:]))


def save(name, data):
    dst = ROOT / f"src/demos/data/{name}.json"
    dst.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf8")
    print(dst, dst.stat().st_size)


free, ok = grid == nav.FREE, np.isfinite(cost)
save("nav2-astar", {
    "w": grid.shape[1], "h": grid.shape[0], "map": runs(grid.ravel()), "start": nav.START, "goal": nav.GOAL,
    "expect": {"free": int(free.sum()), "inscribed": int((free & ~ok).sum()), "band": int((ok & (cost > 1)).sum()),
               "cost_sum": float(cost[ok].sum()), "g": out["g_cost"], "n_astar": out["n_astar"], "n_dij": out["n_dij"],
               "path": moves(path), "len": nav.path_length(path), "d_min": float(min(d[c] for c in path))},
})
sweep = out["sweep"]
save("pure-pursuit", {
    "path": moves(path),
    "expect": {str(int(l)): {"steps": r["steps"], "reached": r["reached"], "max_e": r["max_cte"], "mean_e": r["mean_cte"],
                             "max_k": r["max_abs_k"], "blocked": r["blocked_steps"],
                             "min_d": nav.min_clearance(r["traj"][:, :2], d),
                             "traj": [[round(float(v), 6) for v in r["traj"][k]] for k in range(0, len(r["traj"]), 60)]}
               for l, r in sweep.items()},
})
