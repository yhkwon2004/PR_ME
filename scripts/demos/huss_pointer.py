"""움직이는 설명 화면(src/demos/huss-pointer.js)이 쓰는 값 — 사이트에 실린 public/code/huss-evidence-ai/evidence_array.py를
그대로 불러 예시 문장 · 라벨 · 이동량 표를 꺼내고, 브라우저 쪽 계산과 견줄 답(expect)을 함께 적는다.

    python3 scripts/demos/huss_pointer.py    → src/demos/data/huss-pointer.json
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "public/code/huss-evidence-ai"))
import numpy as np  # noqa: E402
import evidence_array as ev  # noqa: E402

A, P, V, t_of = ev.store(ev.DEMO)
G, L = ev.connect(A, V, ev.rule_judge)
used = {id(v) for q in ev.pointers(G, L) for v in ev.deref(A, q)}
data = {
    "sents": [[text, [list(x) for x in lab]] for text, lab in ev.DEMO],
    "delta": ev.DELTA,
    "expect": {
        "shape": list(A.shape), "P": P, "t": t_of,
        "cells": [[list(map(int, i)), [[v.e, v.k, v.a, v.b, v.surface] for v in A[i]]] for i in np.ndindex(A.shape) if A[i]],
        "G": [[list(a), None if b is None else list(b)] for a, b in G],
        "acts": [ev.render(v for v in ev.deref(A, a) if v.role == "행위") for a, _ in G],
        "L": [[list(q) for q in ptrs] for ptrs in L],
        "lines": [ev.render(v for q in ptrs for v in ev.deref(A, q)) for ptrs in L],
        "used": len(used), "outside": len(used - {id(v) for v in V}),
    },
}
dst = ROOT / "src/demos/data/huss-pointer.json"
dst.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf8")
print(dst, dst.stat().st_size, data["expect"]["G"], data["expect"]["lines"])
