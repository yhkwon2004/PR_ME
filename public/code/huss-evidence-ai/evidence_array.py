"""HUSS 학교폭력 증거 전처리 — 3차원 배열 저장과 포인터 연결.

포트폴리오 TECH NOTES에 적은 방식을 Python으로 새로 구현한 코드입니다.
대회 당시의 원본 코드가 아니며, LLM 호출은 범위 밖입니다. LLM이 붙인
라벨(관계어 · 명사 · 동사 등)과 역할(시간 · 장소 · 주체 · 행위 · 대상 ·
결과)은 이미 주어진 입력으로 받고, 입력 문장은 파이프라인 첫 단계인
비식별 처리를 거친 것으로 가정합니다.

  Algorithm 1  라벨 기반 3차원 배열 저장  A[p, e, t]  (인물 × 사건 × 시간)
  Algorithm 2  포인터 연결                관계도 G · 타임라인 L  (생성 없음)
  Algorithm 3  누락 정보 탐지             고정 질문 표 Q  (생성 없음)

명제 1 (출력 ⊆ 입력): G와 L을 화면에 옮길 때 쓰는 토큰은 모두 입력 토큰
집합 V의 원소입니다. 배열 칸에는 V의 토큰 객체만 들어가고, 포인터는 칸을
가리키기만 하며, 연결 판단 J가 돌려줄 수 있는 값은 bool뿐이기 때문입니다.
connect()가 이 포함 관계를 실행 중에 검사합니다.

명제 2 (J는 간선만 고른다): 주체 칸은 J의 답과 관계없이 모두 G의 시작점으로
남습니다. J가 이을 대상을 하나도 고르지 않으면 반쪽 간선 (π_a, ∅)이 됩니다.

실행: python3 -I evidence_array.py   (NumPy만 사용, 난수 없음)
"""
from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
from typing import NamedTuple

import numpy as np

# 역할 ρ: TECH NOTES의 여섯 요소 + 대화로 모은 증거 정보
ROLES = ("시간", "장소", "주체", "행위", "대상", "결과", "증거")
PERSON_ROLES = ("주체", "대상")

# 접속 · 시간 표현 → 시간 칸 이동량 Δ.
# 표현 다섯 개는 TECH NOTES의 예시이고, 이동량 값은 이 구현의 예시 값이다.
# 표에 없는 문장은 Δ = 0 (앞 문장과 같은 칸) — 순서를 지어내지 않는다.
DELTA = {"그날": 0, "그리고": 0, "하지만": 0, "이후": 1, "다음 날": 1}

# 메시지형 사건의 장소 어휘 M (예시 값)
MESSAGE_PLACES = frozenset({"단체 채팅방", "단톡방", "채팅방"})


class Token(NamedTuple):
    """입력 토큰 v ∈ V — LLM 라벨이 붙은 원문 조각.

    관계어는 이 구현에서 조사 · 접속 표현 · 상대 시간 표현을 묶는 라벨로
    쓴다 (원 시스템의 전체 라벨 목록은 기록이 없어 예시 분류).
    """

    e: int        # 문장 번호 = 사건 번호 (문장 하나 = 사건 하나, 이 구현의 단순화)
    k: int        # 문장 안 순서
    a: int        # 원문 시작 위치
    b: int        # 원문 끝 위치 (반열린 구간 [a, b))
    surface: str  # 표층형 w — 원문 text[a:b] 그대로
    label: str    # 라벨 λ: 명사 · 동사 · 관계어 …
    role: str     # 역할 ρ ∈ ROLES


Pointer = tuple[int, int, int]                   # π = (p, e, t)
Labelled = tuple[str, list[tuple[str, str, str]]]  # (원문, [(w, λ, ρ), …])


# ── 입력 경계: LLM 라벨링 결과 검사 ─────────────────────────────────────

def label_tokens(e: int, text: str,
                 labelled: list[tuple[str, str, str]]) -> list[Token]:
    """LLM 라벨링 결과를 원문 위치에 맞춰 Token 열로 바꾼다.

    토큰이 원문의 부분 문자열이 아니거나, 비었거나 앞뒤에 공백이 붙었거나,
    라벨 없이 건너뛴 원문이 있으면 ValueError — 원문에 없는 말은 배열에
    들어오기 전에 걸러진다.
    """
    out: list[Token] = []
    cur = 0
    for k, (w, label, role) in enumerate(labelled):
        if role not in ROLES:
            raise ValueError(f"알 수 없는 역할: {role!r}")
        if not w or w != w.strip():
            raise ValueError(f"빈 토큰 또는 앞뒤 공백: {w!r}")
        a = text.find(w, cur)
        if a < 0:
            raise ValueError(f"원문에 없는 토큰: {w!r}")
        if text[cur:a].strip():
            raise ValueError(f"라벨 없이 건너뛴 원문: {text[cur:a]!r}")
        out.append(Token(e, k, a, a + len(w), w, label, role))
        cur = a + len(w)
    if text[cur:].strip():
        raise ValueError(f"라벨이 붙지 않은 원문: {text[cur:]!r}")
    return out


def is_person(v: Token) -> bool:
    """인물 명사 — 주체 · 대상 역할을 맡은 명사가 인물 축 P를 이룬다."""
    return v.label == "명사" and v.role in PERSON_ROLES


def acts(cell: tuple[Token, ...], role: str) -> bool:
    """칸의 인물 명사가 그 역할(주체 · 대상)을 맡았는가."""
    return any(is_person(v) and v.role == role for v in cell)


def owners(toks: list[Token]) -> list[str]:
    """o(v) — 각 토큰을 놓을 인물 행(인물 명사의 표층형)을 정한다.

    인물 명사는 자기 행, 주체 · 대상 역할의 다른 토큰(조사 등)은 같은
    역할의 직전 인물 행, 나머지 역할(시간 · 장소 · 행위 …)은 문장의 첫
    주체 행에 놓는다. 주체가 없는 문장은 첫 인물 행을 쓴다.
    """
    people = [v for v in toks if is_person(v)]
    if not people:
        raise ValueError("인물이 없는 문장은 인물 축에 놓을 수 없음")
    anchor = next((v for v in people if v.role == "주체"), people[0])
    last: dict[str, Token] = {}
    out = []
    for v in toks:
        if is_person(v):
            last[v.role] = v
        out.append((v if is_person(v) else last.get(v.role, anchor)).surface)
    return out


def connective(toks: list[Token],
               delta: Mapping[str, int] = DELTA) -> Token | None:
    """문장의 첫 접속 · 시간 표현 c_e (Δ 표에 있는 토큰)."""
    return next((v for v in toks if v.surface in delta), None)


def slots(sents: list[list[Token]],
          delta: Mapping[str, int] = DELTA) -> list[int]:
    """식 (2) — 사건마다 시간 칸 t_e를 정한다.

    t′_0 = 0,  t′_e = t′_{e−1} + Δ(c_e)  (c_e가 없으면 Δ = 0),
    t_e = t′_e − min_j t′_j  — 음수 이동량이 있는 표여도 칸은 0부터.
    """
    if not sents:
        raise ValueError("저장할 문장이 없음")
    t, out = 0, []
    for e, toks in enumerate(sents):
        c = connective(toks, delta)
        if e > 0 and c is not None:
            t += delta[c.surface]
        out.append(t)
    low = min(out)
    return [t - low for t in out]


# ── Algorithm 1 ─────────────────────────────────────────────────────────

# [region:store]
def store(labelled: list[Labelled], delta: Mapping[str, int] = DELTA):
    """Algorithm 1 — LLM 라벨 토큰을 A[p, e, t]에 저장한다.

    labelled: [(원문, [(w, λ, ρ), …]), …] — 문장 하나가 사건 e 하나.
    반환: A (|P|×|E|×|T| object 배열), 인물 축 P, 입력 V, 시간 칸 t_e.
    """
    sents = [label_tokens(e, text, lab)         # 원문에 없는 토큰은 거부
             for e, (text, lab) in enumerate(labelled)]
    V = [v for toks in sents for v in toks]     # 입력 토큰 집합 V
    P: dict[str, int] = {}                      # 인물 축 (처음 나온 순서)
    for v in V:
        if is_person(v):
            P.setdefault(v.surface, len(P))
    t_of = slots(sents, delta)                  # 식 (2)
    A = np.empty((len(P), len(sents), max(t_of) + 1), dtype=object)
    for idx in np.ndindex(A.shape):
        A[idx] = ()                             # 모든 칸 ∅ 으로 시작
    for e, toks in enumerate(sents):
        for v, who in zip(toks, owners(toks)):  # o(v): 인물 행
            A[P[who], e, t_of[e]] += (v,)       # 토큰 객체 그대로, 복사 없음
    return A, list(P), V, t_of
# [end:store]


# ── 포인터 ──────────────────────────────────────────────────────────────

def deref(A: np.ndarray, pi: Pointer) -> tuple[Token, ...]:
    """A[π] — 포인터가 가리키는 칸의 토큰을 그대로 꺼낸다 (새 객체 없음)."""
    return A[pi]


def person_of(A: np.ndarray, pi: Pointer) -> Token:
    """칸 A[π]에 저장된 인물 명사 토큰 (관계도의 꼭짓점 이름)."""
    return next(v for v in deref(A, pi) if is_person(v))


def pointers(G, L) -> Iterator[Pointer]:
    """G · L에 들어 있는 모든 포인터 (∅ 제외)."""
    for a, b in G:
        yield a
        if b is not None:
            yield b
    for ptrs in L:
        yield from ptrs


def render(tokens) -> str:
    """토큰을 원문 순서로 잇는다 — 띄어쓰기만 되살리고 글자는 더하지 않음."""
    toks = sorted(tokens, key=lambda v: (v.e, v.k))
    s, prev = "", None
    for v in toks:
        gap = prev is not None and (v.e != prev.e or v.a > prev.b)
        s += (" " if gap else "") + v.surface
        prev = v
    return s


def rule_judge(a: Pointer, b: Pointer) -> bool:
    """연결 판단 J의 규칙 대역 (예시).

    원 시스템에서는 AI가 저장된 항목끼리 이을지를 판단했지만, 그 판단
    기준은 기록이 없다. 여기서는 같은 사건 · 같은 시간 칸에 있는 서로 다른
    인물 행의 주체 → 대상 쌍을 잇는다. 어떤 판단기로 바꿔 끼워도 connect()는
    bool 외의 답을 받지 않는다.
    """
    return a[1:] == b[1:] and a[0] != b[0]


# ── Algorithm 2 ─────────────────────────────────────────────────────────

# [region:connect]
def connect(A, V, judge: Callable[[Pointer, Pointer], bool]):
    """Algorithm 2 — 포인터 π = (p, e, t)만으로 관계도 G · 타임라인 L.

    judge는 두 칸을 이을지 bool로만 답한다. 글자는 deref로만 꺼낸다.
    주체 칸은 judge의 답과 관계없이 G에 남는다 (명제 2).
    """
    filled = np.vectorize(len, otypes=[int])(A) > 0     # 채워진 칸
    G, L = [], []
    for t in range(A.shape[2]):                         # 시간 축 순회
        for e in np.flatnonzero(filled[:, :, t].any(axis=0)).tolist():
            rows = np.flatnonzero(filled[:, e, t]).tolist()
            ptrs = [(p, e, t) for p in rows]
            L.append(ptrs)                              # 타임라인 한 칸
            S = [q for q in ptrs if acts(deref(A, q), "주체")]
            O = [q for q in ptrs if acts(deref(A, q), "대상")]
            for a in S:
                ok = [judge(a, b) for b in O]           # 식 (4)
                if not all(isinstance(x, bool) for x in ok):
                    raise TypeError("judge는 bool만 답할 수 있음")
                N = [b for b, x in zip(O, ok) if x]
                G += [(a, b) for b in N] or [(a, None)]  # N = ∅ → 반쪽 간선
    used = {id(v) for q in set(pointers(G, L)) for v in deref(A, q)}
    if not used <= {id(v) for v in V}:                  # 명제 1
        raise AssertionError("출력 ⊄ 입력")
    return G, L
# [end:connect]


# ── Algorithm 3 ─────────────────────────────────────────────────────────

class Facts(NamedTuple):
    """사건 e의 칸에서 읽은 사실 f_e — 질문 조건 φ_k의 입력."""

    time: bool      # f_T  시간 역할 토큰이 있는가
    msg: bool       # f_M  장소 명사가 메시지형 어휘 M에 속하는가
    generic: bool   # f_G  장소 명사가 M의 일반 어휘뿐인가 (방 이름 없음)
    people: int     # f_P  사건에 걸린 인물 행 수
    evidence: bool  # f_E  증거 역할 토큰이 있는가
    later: bool     # f_L  주체 인물이 이후 시간 칸에서 다시 주체인가


def facts(A: np.ndarray, e: int, t: int) -> Facts:
    """A[:, e, t]와 주체 행의 이후 칸 A[p, :, t+1:]에서 f_e를 센다."""
    rows = [p for p in range(A.shape[0]) if A[p, e, t]]
    toks = [v for p in rows for v in A[p, e, t]]
    roles = {v.role for v in toks}
    W = {v.surface for v in toks if v.role == "장소" and v.label == "명사"}
    subj = [p for p in rows if acts(A[p, e, t], "주체")]
    later = any(acts(c, "주체")       # 대상으로만 다시 나오면 반복이 아님
                for p in subj for c in A[p, :, t + 1:].ravel())
    return Facts("시간" in roles, bool(W & MESSAGE_PLACES),
                 W <= MESSAGE_PLACES, len(rows), "증거" in roles, later)


# [region:questions]
# 질문 표 Q — (질문 q_k, 근거, 조건 φ_k). 문장은 TECH NOTES 예시 그대로.
# f = facts(A, e, t_e): time · msg · generic · people · evidence · later
Q = (
    ("언제 발생했는가?", "시간 역할 ∅",
     lambda f: not f.time),
    ("어떤 단체 채팅방이었는가?", "장소가 일반 명사뿐",
     lambda f: f.msg and f.generic),
    ("참여자는 누구였는가?", "사건 인물 ≤ 1",
     lambda f: f.msg and f.people <= 1),
    ("해당 메시지의 캡처가 존재하는가?", "증거 역할 ∅",
     lambda f: f.msg and not f.evidence),
    ("이후 비슷한 행동이 반복되었는가?", "이후 칸에 같은 주체 없음",
     lambda f: f.msg and not f.later),
)


def ask(A, t_of):
    """Algorithm 3 — 사건마다 φ_k(f_e)가 참인 질문 번호 k를 고른다.

    고르기만 하므로 출력 질문은 모두 Q의 원소다 (문장 생성 없음).
    """
    asked = []
    for e, t in enumerate(t_of):
        f = facts(A, e, t)
        asked.append([k for k, (_, _, phi) in enumerate(Q) if phi(f)])
    return asked
# [end:questions]


# ── 데모 ────────────────────────────────────────────────────────────────

# LLM 라벨링 결과(예시). LLM 호출은 범위 밖이라 라벨은 손으로 붙였다.
DEMO = [
    # s0: TECH NOTES의 예문
    ("친구가 단체 채팅방에서 욕을 했다", [
        ("친구", "명사", "주체"), ("가", "관계어", "주체"),
        ("단체 채팅방", "명사", "장소"), ("에서", "관계어", "장소"),
        ("욕", "명사", "행위"), ("을", "관계어", "행위"),
        ("했다", "동사", "행위"),
    ]),
    # s1: 시간 축 두 칸을 보이려고 덧붙인 합성 예문 (실제 사건 아님)
    ("다음 날 나는 담임 선생님께 말했다", [
        ("다음 날", "관계어", "시간"), ("나", "명사", "주체"),
        ("는", "관계어", "주체"), ("담임 선생님", "명사", "대상"),
        ("께", "관계어", "대상"), ("말했다", "동사", "행위"),
    ]),
]


def fmt(pi: Pointer | None) -> str:
    """포인터를 (p,e,t)로, 반쪽 간선의 빈 끝을 ∅로 적는다."""
    return "∅" if pi is None else "(" + ",".join(map(str, pi)) + ")"


def show_array(A, P, V, t_of) -> None:
    print("=== array ===")
    print(f"입력: LLM 라벨링 결과(예시) · 문장 {len(t_of)}개"
          f"(e1은 합성 예문) · |V| = {len(V)}")
    n = int((np.vectorize(len, otypes=[int])(A) > 0).sum())
    print(f"A.shape = (|P|, |E|, |T|) = {A.shape} · 채운 칸 {n}/{A.size}")
    steps = []
    for e in range(1, len(t_of)):
        c = connective([v for v in V if v.e == e])
        if c is not None:
            steps.append(f"Δ({c.surface}) = {DELTA[c.surface]:+d}")
    print(f"P = [{', '.join(P)}] · t_e = {t_of} · {', '.join(steps)}")
    cells = [i for i in np.ndindex(A.shape) if A[i]]
    for p, e, t in sorted(cells, key=lambda i: (i[2], i[1], i[0])):
        head = f"A[{p},{e},{t}]"
        cell = A[p, e, t]
        order = sorted({v.role for v in cell},
                       key=lambda r: min(v.k for v in cell if v.role == r))
        for j, role in enumerate(order):
            body = " ".join(f"{v.surface}/{v.label}"
                            for v in cell if v.role == role)
            print(f"{head if j == 0 else ' ' * len(head)} {role} {body}")


def show_graph(A, V, G, L, texts) -> None:
    print("=== graph · timeline ===")
    print("관계도 G · J = 규칙 대역(예시)")
    for a, b in G:
        act = render(v for v in deref(A, a) if v.role == "행위")
        dst = "∅" if b is None else person_of(A, b).surface
        print(f"  {person_of(A, a).surface} ─[{act}]→ {dst}"
              f"   {fmt(a)}→{fmt(b)}")
    print("타임라인 L · 시간 축 순회")
    same = 0
    for ptrs in L:
        _, e, t = ptrs[0]
        line = render(v for q in ptrs for v in deref(A, q))
        same += line == texts[e]
        print(f"  t{t} e{e} {line}")
    used = {id(v) for q in pointers(G, L) for v in deref(A, q)}
    outside = len(used - {id(v) for v in V})
    print(f"검사: 출력 토큰 {len(used)}개 ⊆ V · V 밖 토큰 {outside}개")
    print(f"검사: 타임라인 문장 = 원문 그대로 {same}/{len(L)}")


def show_questions(A, t_of, asked) -> None:
    print("=== questions ===")
    print(f"질문 표 Q: 고정 문장 {len(Q)}개 · 배열에서는 조건 φ만 검사")
    for e, ks in enumerate(asked):
        line = render(v for c in A[:, e, :].ravel() for v in c)
        print(f"e{e} {line}")
        for k in ks:
            print(f"  q{k + 1} {Q[k][0]}  ← {Q[k][1]}")
        if not ks:
            print(f"  질문 없음 · φ1–φ{len(Q)} 모두 거짓")
    out = [Q[k][0] for ks in asked for k in ks]
    foreign = sum(not any(q is row[0] for row in Q) for q in out)
    print(f"검사: 출력 질문 {len(out)}개 ⊆ Q · 표 밖 문장 {foreign}개")


def main() -> None:
    A, P, V, t_of = store(DEMO)
    G, L = connect(A, V, rule_judge)
    show_array(A, P, V, t_of)
    show_graph(A, V, G, L, [text for text, _ in DEMO])
    show_questions(A, t_of, ask(A, t_of))


if __name__ == "__main__":
    main()
