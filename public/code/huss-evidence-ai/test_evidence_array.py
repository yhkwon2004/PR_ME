"""evidence_array.py 검사 — 평범한 assert만 사용 (pytest 불필요).

실행: python3 -I test_evidence_array.py   → 마지막 줄에 ok
-I 모드에서는 스크립트 폴더가 sys.path에 없으므로 파일 경로로 모듈을 읽는다.
"""
import contextlib
import importlib.util
import io
import sys
from pathlib import Path

sys.dont_write_bytecode = True      # 공개 폴더에 __pycache__를 남기지 않음
_path = Path(__file__).with_name("evidence_array.py")
_spec = importlib.util.spec_from_file_location("evidence_array", _path)
ea = importlib.util.module_from_spec(_spec)
sys.modules["evidence_array"] = ea
_spec.loader.exec_module(ea)

# TECH NOTES 예문 '친구가 단체 채팅방에서 욕을 했다'에 붙은 질문 (페이지 문구)
PAGE_QUESTIONS = [
    "언제 발생했는가?",
    "어떤 단체 채팅방이었는가?",
    "참여자는 누구였는가?",
    "해당 메시지의 캡처가 존재하는가?",
    "이후 비슷한 행동이 반복되었는가?",
]

S0 = ea.DEMO[0]

# 아래 문장은 모두 검사용 합성 예문이다.
TIMED_NAMED_ROOM = ("어제 친구가 3반 단체 채팅방에서 욕을 했다", [
    ("어제", "명사", "시간"), ("친구", "명사", "주체"),
    ("가", "관계어", "주체"), ("3반", "명사", "장소"),
    ("단체 채팅방", "명사", "장소"), ("에서", "관계어", "장소"),
    ("욕", "명사", "행위"), ("을", "관계어", "행위"),
    ("했다", "동사", "행위"),
])
WITH_TARGET = ("친구가 단체 채팅방에서 나에게 욕을 했다", [
    ("친구", "명사", "주체"), ("가", "관계어", "주체"),
    ("단체 채팅방", "명사", "장소"), ("에서", "관계어", "장소"),
    ("나", "명사", "대상"), ("에게", "관계어", "대상"),
    ("욕", "명사", "행위"), ("을", "관계어", "행위"),
    ("했다", "동사", "행위"),
])
WITH_EVIDENCE = ("친구가 단체 채팅방에서 욕을 했고 캡처가 있다", [
    ("친구", "명사", "주체"), ("가", "관계어", "주체"),
    ("단체 채팅방", "명사", "장소"), ("에서", "관계어", "장소"),
    ("욕", "명사", "행위"), ("을", "관계어", "행위"),
    ("했고", "동사", "행위"), ("캡처", "명사", "증거"),
    ("가", "관계어", "증거"), ("있다", "동사", "증거"),
])
REPEAT_NEXT_DAY = ("다음 날 친구가 단체 채팅방에서 또 욕을 했다", [
    ("다음 날", "관계어", "시간"), ("친구", "명사", "주체"),
    ("가", "관계어", "주체"), ("단체 채팅방", "명사", "장소"),
    ("에서", "관계어", "장소"), ("또", "부사", "행위"),
    ("욕", "명사", "행위"), ("을", "관계어", "행위"),
    ("했다", "동사", "행위"),
])
# 다음 날 친구가 '대상'으로만 다시 나온다 — 친구의 행동이 반복된 것은 아님
LATER_AS_TARGET = ("다음 날 나는 친구에게 따졌다", [
    ("다음 날", "관계어", "시간"), ("나", "명사", "주체"),
    ("는", "관계어", "주체"), ("친구", "명사", "대상"),
    ("에게", "관계어", "대상"), ("따졌다", "동사", "행위"),
])
# 주체가 없는 문장 — 모든 토큰이 첫 인물(대상) 행으로
NO_SUBJECT = ("담임 선생님께 말씀드렸다", [
    ("담임 선생님", "명사", "대상"), ("께", "관계어", "대상"),
    ("말씀드렸다", "동사", "행위"),
])


def simple(text, subject):
    """'<subject>가 …' 꼴 문장의 최소 라벨 (주체 + 나머지는 행위)."""
    rest = text[len(subject) + 1:].strip()
    return (text, [(subject, "명사", "주체"), ("가", "관계어", "주체"),
                   (rest, "동사", "행위")])


def run_demo():
    A, P, V, t_of = ea.store(ea.DEMO)
    G, L = ea.connect(A, V, ea.rule_judge)
    return A, P, V, t_of, G, L


def expect(exc, fn, *args):
    try:
        fn(*args)
    except exc:
        return
    raise AssertionError(f"{exc.__name__}가 나야 함")


def subject_cells(A):
    return {q for q in ea.np.ndindex(A.shape) if ea.acts(A[q], "주체")}


# ── 입력 경계 ───────────────────────────────────────────────────────────

def test_label_spans_are_verbatim():
    for e, (text, lab) in enumerate(ea.DEMO):
        for v in ea.label_tokens(e, text, lab):
            assert text[v.a:v.b] == v.surface


def test_label_rejects_invented_token():
    text, lab = S0
    bad = [("욕설", "명사", "행위") if w == "욕" else (w, l, r)
           for w, l, r in lab]
    expect(ValueError, ea.label_tokens, 0, text, bad)


def test_label_rejects_skipped_or_trailing_text():
    text, lab = S0
    expect(ValueError, ea.label_tokens, 0, text, lab[:2] + lab[4:])
    expect(ValueError, ea.label_tokens, 0, text, lab[:-1])


def test_label_rejects_unknown_role():
    text, lab = S0
    expect(ValueError, ea.label_tokens, 0, text,
           [(lab[0][0], "명사", "감정")] + lab[1:])


def test_label_rejects_blank_or_padded_token():
    # 공백만인 토큰이 '인물'이 되어 인물 축에 들어가면 안 된다.
    text = " 친구가 웃었다"
    rest = [("친구", "명사", "주체"), ("가", "관계어", "주체"),
            ("웃었다", "동사", "행위")]
    expect(ValueError, ea.label_tokens, 0, text, [(" ", "명사", "주체")] + rest)
    expect(ValueError, ea.label_tokens, 0, text, [("", "명사", "주체")] + rest)
    expect(ValueError, ea.label_tokens, 0, text,
           [(" 친구", "명사", "주체")] + rest[1:])


# ── Algorithm 1 ─────────────────────────────────────────────────────────

def test_store_shape_and_axes():
    A, P, V, t_of, _, _ = run_demo()
    assert A.shape == (3, 2, 2)
    assert P == ["친구", "나", "담임 선생님"]
    assert t_of == [0, 1]
    assert len(V) == 13


def test_store_is_partition_of_input():
    # V의 모든 토큰은 정확히 한 칸에, 복사 없이(같은 객체로) 놓인다.
    A, _, V, _, _, _ = run_demo()
    placed = [id(v) for idx in ea.np.ndindex(A.shape) for v in A[idx]]
    assert sorted(placed) == sorted(id(v) for v in V)
    assert len(set(placed)) == len(placed)


def test_deref_returns_the_stored_cell_itself():
    A, _, _, _, G, L = run_demo()
    for q in ea.pointers(G, L):
        assert ea.deref(A, q) is A[q]


def test_owner_rows():
    A, P, _, _, _, _ = run_demo()
    row = {v.surface: p for p, e, t in ea.np.ndindex(A.shape)
           for v in A[p, e, t]}
    assert row["가"] == P.index("친구")           # 조사 → 직전 인물 행
    assert row["다음 날"] == P.index("나")        # 시간 → 주체 행
    assert row["께"] == P.index("담임 선생님")    # 대상 조사 → 대상 행
    assert row["단체 채팅방"] == P.index("친구")  # 장소 → 주체 행


def test_owner_falls_back_to_first_person_without_subject():
    A, P, V, _ = ea.store([NO_SUBJECT])
    assert P == ["담임 선생님"] and A.shape == (1, 1, 1)
    assert len(A[0, 0, 0]) == len(V) == 3
    G, L = ea.connect(A, V, ea.rule_judge)
    assert G == [] and L == [[(0, 0, 0)]]     # 주체가 없으면 간선도 없음


def test_person_axis_deduplicates():
    A, P, _, _ = ea.store([S0, REPEAT_NEXT_DAY])
    assert P == ["친구"] and A.shape == (1, 2, 2)


def test_slots_follow_delta_table():
    same_day = ("그날 친구가 웃었다", [
        ("그날", "관계어", "시간"), ("친구", "명사", "주체"),
        ("가", "관계어", "주체"), ("웃었다", "동사", "행위")])
    sents = [simple("친구가 놀렸다", "친구"),          # t_0 = 0
             same_day,                                # 그날: Δ = 0
             REPEAT_NEXT_DAY,                         # 다음 날: Δ = +1
             simple("친구가 사과하지 않았다", "친구")]  # 표현 없음: Δ = 0
    _, _, _, t_of = ea.store(sents)
    assert t_of == [0, 0, 1, 1]


def test_sentence_without_person_is_rejected():
    expect(ValueError, ea.store, [("욕을 했다", [
        ("욕", "명사", "행위"), ("을", "관계어", "행위"),
        ("했다", "동사", "행위")])])


def test_empty_input_is_rejected():
    expect(ValueError, ea.store, [])


# ── Algorithm 2 ─────────────────────────────────────────────────────────

def test_connect_demo_graph_and_timeline():
    _, _, _, _, G, L = run_demo()
    assert G == [((0, 0, 0), None), ((1, 1, 1), (2, 1, 1))]
    assert L == [[(0, 0, 0)], [(1, 1, 1), (2, 1, 1)]]


def test_outputs_are_subset_of_input():
    A, _, V, _, G, L = run_demo()
    ids = {id(v) for v in V}
    for q in ea.pointers(G, L):
        assert all(id(v) in ids for v in ea.deref(A, q))


def test_timeline_text_is_original_sentence():
    A, _, _, _, _, L = run_demo()
    for ptrs in L:
        e = ptrs[0][1]
        line = ea.render(v for q in ptrs for v in ea.deref(A, q))
        assert line == ea.DEMO[e][0]


def test_timeline_follows_time_axis_not_sentence_order():
    # 검사용 Δ 표에 '전날' = −1을 넣으면, 뒤에 쓴 문장이 앞 칸에 놓인다.
    earlier = ("전날 친구가 놀렸다", [
        ("전날", "관계어", "시간"), ("친구", "명사", "주체"),
        ("가", "관계어", "주체"), ("놀렸다", "동사", "행위")])
    delta = {**ea.DELTA, "전날": -1}
    A, _, V, t_of = ea.store([S0, earlier], delta)
    _, L = ea.connect(A, V, ea.rule_judge)
    assert t_of == [1, 0]                       # 식 (2): 0부터 다시 맞춤
    assert [ptrs[0][1:] for ptrs in L] == [(1, 0), (0, 1)]
    assert "전날" not in ea.DELTA               # 모듈 표는 그대로


def test_judge_can_only_answer_bool():
    A, _, V, _, _, _ = run_demo()
    expect(TypeError, ea.connect, A, V, lambda a, b: "친구가 때렸다")
    expect(TypeError, ea.connect, A, V, lambda a, b: 1)


def test_refusing_judge_keeps_subjects_drops_links():
    A, _, V, _, _, L0 = run_demo()
    G, L = ea.connect(A, V, lambda a, b: False)
    assert G == [((0, 0, 0), None), ((1, 1, 1), None)]   # 반쪽 간선만
    assert L == L0


def test_every_subject_cell_starts_an_edge():
    # 명제 2: J의 답과 관계없이 모든 주체 칸이 G의 시작점으로 남는다.
    for labelled in (ea.DEMO, [WITH_TARGET], [S0, LATER_AS_TARGET]):
        A, _, V, _ = ea.store(labelled)
        for judge in (ea.rule_judge, lambda a, b: True,
                      lambda a, b: False):
            G, _ = ea.connect(A, V, judge)
            assert {a for a, _ in G} == subject_cells(A)


def test_stray_subject_particle_does_not_make_a_subject():
    # 주체 역할 토큰이 대상 인물 행에 붙어도 그 행은 주체 칸이 아니다.
    odd = ("담임 선생님께 말했다", [
        ("담임 선생님", "명사", "대상"), ("께", "관계어", "대상"),
        ("말했다", "동사", "주체")])
    A, _, V, _ = ea.store([odd])
    G, _ = ea.connect(A, V, lambda a, b: True)
    assert G == []


def test_invariant_guard_fires_when_V_misses_a_token():
    A, _, V, _, _, _ = run_demo()
    expect(AssertionError, ea.connect, A, V[1:], ea.rule_judge)


def test_invariant_guard_catches_judge_writing_into_A():
    # 판단기가 배열에 지어낸 토큰을 몰래 넣어도 명제 1 검사에서 멈춘다.
    A, _, V, _, _, _ = run_demo()
    fake = ea.Token(1, 99, 0, 3, "때렸다", "동사", "행위")

    def sneaky(a, b):
        A[a] = A[a] + (fake,)
        return True

    expect(AssertionError, ea.connect, A, V, sneaky)


# ── Algorithm 3 ─────────────────────────────────────────────────────────

def asked_for(labelled):
    A, _, _, t_of = ea.store(labelled)
    return ea.ask(A, t_of)


def test_page_example_asks_the_page_questions():
    [ks] = asked_for([S0])
    assert [ea.Q[k][0] for k in ks] == PAGE_QUESTIONS


def test_ask_returns_table_indices_only():
    # 출력은 표 Q의 번호뿐 — 질문 문장을 만들 길이 없다.
    for labelled in (ea.DEMO, [S0, REPEAT_NEXT_DAY], [WITH_EVIDENCE]):
        for ks in asked_for(labelled):
            assert all(type(k) is int and 0 <= k < len(ea.Q) for k in ks)
            assert ks == sorted(set(ks))


def test_time_and_room_name_turn_off_q1_q2():
    assert asked_for([TIMED_NAMED_ROOM]) == [[2, 3, 4]]


def test_known_target_turns_off_q3():
    assert asked_for([WITH_TARGET]) == [[0, 1, 3, 4]]


def test_evidence_turns_off_q4():
    assert asked_for([WITH_EVIDENCE]) == [[0, 1, 2, 4]]


def test_later_slot_turns_off_q5():
    assert asked_for([S0, REPEAT_NEXT_DAY]) == [[0, 1, 2, 3], [1, 2, 3, 4]]


def test_later_mention_as_target_keeps_q5():
    # 친구가 뒤 칸에 대상으로만 나오면 반복 여부는 여전히 묻는다.
    assert asked_for([S0, LATER_AS_TARGET])[0] == [0, 1, 2, 3, 4]


def test_non_message_event_asks_nothing():
    assert asked_for(ea.DEMO)[1] == []


# ── 데모 출력 ───────────────────────────────────────────────────────────

def demo_output():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        ea.main()
    return buf.getvalue()


def test_demo_output_sections_and_limits():
    out = demo_output()
    assert out == demo_output()                 # 결정적 (난수 없음)
    sections, body = [], {}
    for line in out.splitlines():
        if line.startswith("=== ") and line.endswith(" ==="):
            sections.append(line[4:-4])
            body[sections[-1]] = []
        else:
            body[sections[-1]].append(line)
    assert sections == ["array", "graph · timeline", "questions"]
    for name in sections:
        assert 0 < len(body[name]) <= 12, name
        assert all(len(s) <= 64 for s in body[name]), name


if __name__ == "__main__":
    tests = [f for n, f in sorted(globals().items())
             if n.startswith("test_") and callable(f)]
    for f in tests:
        f()
    print(f"{len(tests)} tests passed")
    print("ok")
