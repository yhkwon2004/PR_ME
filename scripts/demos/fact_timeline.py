"""움직이는 설명 화면(src/demos/fact-timeline.js)이 쓰는 값 — 사이트에 실린 public/code/factline/fact_checks.py를
그대로 불러 예시 사건 E1–E6을 꺼내고, 브라우저 쪽 계산과 견줄 답(expect)을 함께 적는다.

    python3 scripts/demos/fact_timeline.py    → src/demos/data/fact-timeline.json
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "public/code/factline"))
import fact_checks as fc  # noqa: E402


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M") if t else None


evs = fc.DEMO_EVENTS
data = {
    "sixw": [list(x) for x in fc.SIX_W],
    "window": int(fc.OVERLAP_WINDOW.total_seconds() // 60),
    "events": [{"id": e.id, "summary": e.summary, "when": iso(e.when), "approx": e.approximate, "approxText": e.approx_text,
                "location": e.location, "actor": e.actor, "action": e.action, "damage": e.damage,
                "evidence": list(e.evidence_ids), "created": iso(e.created_at)} for e in evs],
    "expect": {
        "gaps": [[g.event_id, g.field] for g in fc.missing_info(evs)],
        "order": [e.id for e in fc.timeline(evs)],
        "conflicts": [[c.kind, list(c.event_ids), None if c.gap is None else int(c.gap.total_seconds() // 60)]
                      for c in fc.check_consistency(evs)],
    },
}
dst = ROOT / "src/demos/data/fact-timeline.json"
dst.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf8")
print(dst, dst.stat().st_size, data["expect"])
