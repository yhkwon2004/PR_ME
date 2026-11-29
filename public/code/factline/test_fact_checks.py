"""fact_checks.py 검사 — 평범한 assert만 사용 (pytest 불필요).

실행: python3 -I test_fact_checks.py   → 마지막 줄에 ok
-I 모드에서는 스크립트 폴더가 sys.path에 없으므로 파일 경로로 모듈을 읽는다.
아래 사건 · 대화는 모두 검사용 합성 예시다 (실제 인물 · 장소 아님).
"""
import contextlib
import functools
import hashlib
import importlib.util
import io
import random
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.dont_write_bytecode = True      # 공개 폴더에 __pycache__를 남기지 않음
_path = Path(__file__).with_name("fact_checks.py")
_spec = importlib.util.spec_from_file_location("fact_checks", _path)
fc = importlib.util.module_from_spec(_spec)
sys.modules["fact_checks"] = fc
_spec.loader.exec_module(fc)

T0 = datetime(2026, 1, 1, 10, 0)
HEADER = "--------------- 2026년 4월 30일 목요일 ---------------"


def ev(id="e", **kw):
    """빈 칸이 하나도 없는 사건 블록을 기본으로, 필요한 필드만 바꾼다."""
    base = dict(raw="상대방이 연락했습니다.", summary="상대방이 연락함",
                when=T0, location="카카오톡", actor="상대방", action="연락",
                damage="확인 필요", evidence_ids=("ev-1",), created_at=T0)
    base.update(kw)
    return fc.Event(id, **base)


def at(minutes):
    return T0 + timedelta(minutes=minutes)


# ── Algorithm 1 · 육하원칙 빈 칸 ───────────────────────────────────────

def test_six_w_order_and_labels():
    empty = ev(when=None, location=None, actor=None, action=None,
               damage=None, evidence_ids=())
    gaps = fc.missing_info([empty])
    assert [g.field for g in gaps] == [
        "when", "where", "who", "action", "damage", "evidence"]
    assert [g.label for g in gaps] == [
        "언제", "어디서", "누가", "무엇을/어떻게", "피해 내용", "증거"]
    assert fc.missing_info([ev()]) == []


def test_when_counts_approximate_text():
    assert fc.missing_info([ev(when=None, approx_text="오후쯤")]) == []
    gaps = fc.missing_info([ev(when=None, approx_text="")])
    assert [g.field for g in gaps] == ["when"]


def test_empty_string_is_blank_and_event_order_kept():
    gaps = fc.missing_info([ev("b", location=""), ev("a", actor="",
                                                     evidence_ids=())])
    assert [(g.event_id, g.field) for g in gaps] == [
        ("b", "where"), ("a", "who"), ("a", "evidence")]


# ── Algorithm 1 · 위험 표현 ─────────────────────────────────────────────

def test_risk_phrases_sorted_by_first_position():
    risks = fc.detect_risks(
        "상대방은 항상 고의로 연락을 피했고 분명히 악의적으로 행동했습니다.")
    assert [r.phrase for r in risks] == ["항상", "고의로", "분명히", "악의적으로"]
    assert all(r.suggestion is fc.REWRITE[r.phrase] for r in risks)
    assert all(r.reason == fc.RISK_REASON for r in risks)


def test_each_phrase_once_substring_match_and_none():
    risks = fc.detect_risks("계속 전화했고 또 계속 모두에게 말했다")
    assert [(r.phrase, r.index) for r in risks] == [("계속", 0), ("모두", 13)]
    assert fc.detect_risks("오늘 오후 3시에 통화했습니다.") == []
    assert fc.detect_risks("") == []


def test_tables_fixed_and_no_prefix_ties():
    assert len(fc.RISK_PHRASES) == 7
    assert set(fc.REWRITE) == set(fc.RISK_PHRASES)
    # 어느 구절도 다른 구절의 접두어가 아니다 → 첫 위치 i_k가 겹칠 수 없다
    for p in fc.RISK_PHRASES:
        for q in fc.RISK_PHRASES:
            assert p == q or not q.startswith(p)


def test_risks_match_brute_force_reference():
    rng = random.Random(2026)
    pieces = list(fc.RISK_PHRASES) + ["항", "모", "고의", "분명", "다.", " "]
    for _ in range(500):
        x = "".join(rng.choice(pieces) for _ in range(rng.randint(0, 12)))
        risks = fc.detect_risks(x)
        ref = sorted((x.index(k), k) for k in fc.RISK_PHRASES if k in x)
        assert [(r.index, r.phrase) for r in risks] == ref
        assert len(risks) <= len(fc.RISK_PHRASES)
        for r in risks:                               # i_k는 첫 위치
            assert x[r.index:r.index + len(r.phrase)] == r.phrase
            assert r.phrase not in x[:r.index + len(r.phrase) - 1]


def test_case_text_joins_raw_and_summary():
    x = fc.case_text([ev("a", raw="r1", summary="s1"),
                      ev("b", raw="r2", summary="s2")])
    assert x == "r1\ns1\nr2\ns2"


# ── Algorithm 2 · 타임라인 ─────────────────────────────────────────────

def test_exact_before_approximate_at_same_time():
    order = fc.timeline([ev("late", when=T0 + timedelta(days=1)),
                         ev("approx", approximate=True),
                         ev("precise")])
    assert [e.id for e in order] == ["precise", "approx", "late"]


def test_untimed_last_then_alpha_then_created():
    c = [datetime(2026, 1, 2, 9, k) for k in range(5)]
    events = [ev("u-approx", when=None, approximate=True, created_at=c[0]),
              ev("u-late", when=None, created_at=c[2]),
              ev("u-early", when=None, created_at=c[1]),
              ev("t-late", when=at(30), created_at=c[0]),
              ev("t-b", when=at(0), created_at=c[4]),
              ev("t-a", when=at(0), created_at=c[3])]
    assert [e.id for e in fc.timeline(events)] == [
        "t-a", "t-b", "t-late", "u-early", "u-late", "u-approx"]


def test_timeline_is_sorted_permutation():
    rng = random.Random(7)
    for _ in range(200):
        events = [ev(f"e{k}", when=rng.choice([None, at(0), at(30), at(90)]),
                     approximate=rng.random() < 0.5,
                     created_at=at(rng.randint(0, 3)))
                  for k in range(rng.randint(0, 8))]
        order = fc.timeline(events)
        assert sorted(e.id for e in order) == sorted(e.id for e in events)
        keys = [fc.timeline_key(e) for e in order]
        assert keys == sorted(keys)


def _reference_compare(left, right):
    """원 TimelineService의 비교 함수를 그대로 옮긴 독립 기준."""
    big = float("inf")                          # 시각 없음 = 맨 뒤
    lt = left.when.timestamp() if left.when else big
    rt = right.when.timestamp() if right.when else big
    if lt != rt:
        return -1 if lt < rt else 1
    if left.approximate != right.approximate:
        return 1 if left.approximate else -1
    return (left.created_at > right.created_at) - (
        left.created_at < right.created_at)


def test_timeline_matches_reference_comparator():
    rng = random.Random(5)
    for _ in range(300):
        events = [ev(f"e{k}", when=rng.choice([None, at(0), at(30)]),
                     approximate=rng.random() < 0.5,
                     created_at=at(rng.randint(0, 2)))
                  for k in range(rng.randint(0, 9))]
        want = sorted(events, key=functools.cmp_to_key(_reference_compare))
        assert [e.id for e in fc.timeline(events)] == [e.id for e in want]


# ── Algorithm 2 · 모순 점검 ─────────────────────────────────────────────

def test_location_conflict_same_actor():
    found = fc.check_consistency([
        ev("a", actor="동료 A", location="회의실", when=at(0)),
        ev("b", actor="동료 A", location="주차장", when=at(20))])
    assert found[0].kind == "LOCATION" and found[0].event_ids == ("a", "b")
    assert found[0].gap == timedelta(minutes=20)
    assert found[0].text == fc.CONFLICT_TEXT["LOCATION"]


def test_window_boundary_is_inclusive():
    def kinds(minutes):
        return [c.kind for c in fc.check_consistency([
            ev("a", location="회의실", when=at(0)),
            ev("b", location="주차장", when=at(minutes))])]
    assert fc.OVERLAP_WINDOW == timedelta(minutes=60)
    assert kinds(60) == ["LOCATION"]
    assert kinds(61) == []


def test_location_needs_actor_and_both_places():
    def kinds(**b):
        return [c.kind for c in fc.check_consistency([
            ev("a", location="회의실", when=at(0)),
            ev("b", **{"location": "주차장", "when": at(10), **b})])]
    assert kinds(actor="동료 B") == []
    assert kinds(location="회의실") == []
    assert kinds(location="") == []
    assert kinds(location=None) == []


def test_empty_actor_gives_actor_not_location():
    found = fc.check_consistency([
        ev("a", actor="", location="회의실", when=at(0)),
        ev("b", actor="", location="주차장", when=at(10)),
        ev("u", actor=None, when=None)])           # 시각 없는 블록도 포함
    assert [(c.kind, c.event_ids) for c in found] == [
        ("ACTOR", ("a",)), ("ACTOR", ("b",)), ("ACTOR", ("u",))]
    assert found[0].gap is None


def test_only_adjacent_pairs_are_compared():
    # 원 구현과 같은 동작: 같은 인물의 두 기록 사이에 다른 기록이 끼면 놓친다
    found = fc.check_consistency([
        ev("a", actor="동료 A", location="회의실", when=at(0)),
        ev("m", actor="동료 B", location="복도", when=at(10)),
        ev("b", actor="동료 A", location="주차장", when=at(20))])
    assert found == []


def test_untimed_block_does_not_break_adjacency():
    # 시각 없는 블록은 쌍 비교 전에 빠지므로 사이에 있어도 이웃이 유지된다
    found = fc.check_consistency([
        ev("a", actor="동료 A", location="회의실", when=at(0)),
        ev("u", actor="동료 B", location="복도", when=None),
        ev("b", actor="동료 A", location="주차장", when=at(30))])
    assert [(c.kind, c.event_ids) for c in found] == [
        ("LOCATION", ("a", "b"))]


def test_equal_times_keep_input_order_in_pairs():
    # 같은 시각이면 안정 정렬 — 입력 순서대로 (앞, 뒤) 쌍이 된다 (Δ = 0)
    a = ev("a", actor="동료 A", location="회의실", when=at(0))
    b = ev("b", actor="동료 A", location="주차장", when=at(0))
    assert fc.check_consistency([a, b])[0].event_ids == ("a", "b")
    assert fc.check_consistency([b, a])[0].event_ids == ("b", "a")
    assert fc.check_consistency([a, b])[0].gap == timedelta(0)


def test_demo_owner_maps_index_to_event_text():
    events = fc.DEMO_EVENTS
    x = fc.case_text(events)
    for r in fc.detect_risks(x):
        owner = next(e for e in events if e.id == fc._owner(events, r.index))
        assert r.phrase in owner.raw + "\n" + owner.summary
        assert x[r.index:r.index + len(r.phrase)] == r.phrase


def test_no_sequence_kind_and_pairs_invariant_to_input_order():
    rng = random.Random(11)
    actors = ["동료 A", "동료 B", "", None]
    places = ["회의실", "주차장", "", None]
    for _ in range(300):
        minutes = rng.sample(range(0, 300, 7), rng.randint(0, 8))
        events = [ev(f"e{k}", when=at(m) if rng.random() < 0.8 else None,
                     actor=rng.choice(actors), location=rng.choice(places))
                  for k, m in enumerate(minutes)]
        found = fc.check_consistency(events)        # 불변식 assert 포함
        assert {c.kind for c in found} <= {"LOCATION", "ACTOR"}
        for c in found:
            if c.kind == "LOCATION":
                assert timedelta(0) <= c.gap <= fc.OVERLAP_WINDOW
        # 시각이 모두 다르면 LOCATION 쌍은 입력 순서와 무관하다
        shuffled = events[:]
        rng.shuffle(shuffled)
        pairs = {c.event_ids for c in found if c.kind == "LOCATION"}
        again = {c.event_ids for c in fc.check_consistency(shuffled)
                 if c.kind == "LOCATION"}
        assert pairs == again


# ── Algorithm 3 · 카카오톡 파싱 ────────────────────────────────────────

def test_bracket_lines_with_date_header():
    msgs = fc.parse_kakao(f"{HEADER}\n[나] [오후 2:05] 보낸 메시지\n"
                          "[상대방] [오후 2:07] 받은 메시지")
    assert [(m.sender, m.direction, m.text) for m in msgs] == [
        ("나", "OUTBOUND", "보낸 메시지"), ("상대방", "INBOUND", "받은 메시지")]
    assert msgs[0].at == datetime(2026, 4, 30, 14, 5)
    assert msgs[1].at == datetime(2026, 4, 30, 14, 7)
    assert msgs[0].day_text is None


def test_to_24h_table():
    cases = {("오전", 12): 0, ("오후", 12): 12, ("오후", 1): 13,
             ("PM", 11): 23, ("am", 12): 0, ("pm", 3): 15,
             ("오전", 9): 9, (None, 13): 13, (None, 0): 0}
    for (period, hour), want in cases.items():
        assert fc.to_24h(period, hour) == want, (period, hour)


def test_direction_names():
    for name in ("나", "저", "본인", "me", "ME", " Myself ", "나 "):
        assert fc.direction(name) == "OUTBOUND", name
    assert fc.direction("동료 A") == "INBOUND"
    assert fc.direction("나나") == "INBOUND"
    assert fc.direction(None) == fc.direction("") == "UNKNOWN"


def test_missing_or_invalid_dates_give_no_timestamp():
    msgs = fc.parse_kakao("[동료 A] [오후 1:00] 머리줄 전")
    assert (msgs[0].at, msgs[0].day_text) == (None, None)
    msgs = fc.parse_kakao(f"{HEADER}\n[동료 A] [오후 25:00] 없는 시각")
    assert (msgs[0].at, msgs[0].day_text) == (None, "2026-04-30")
    msgs = fc.parse_kakao("----- 2026년 2월 30일 -----\n[나] [오전 9:00] x")
    assert (msgs[0].at, msgs[0].day_text) == (None, "2026-02-30")


def test_multiline_message_and_hash_after_join():
    msgs = fc.parse_kakao(f"{HEADER}\n[나] [오후 2:05] 첫 줄\n둘째 줄\n"
                          "[동료 B] [PM 1:07] 다음")
    assert [m.text for m in msgs] == ["첫 줄\n둘째 줄", "다음"]
    want = hashlib.sha256("첫 줄\n둘째 줄".encode("utf-8")).hexdigest()
    assert msgs[0].sha256 == want and len(want) == 64


def test_unmatched_line_before_header_is_unknown():
    msgs = fc.parse_kakao("메모 한 줄\n[나] [오전 9:00] x")
    assert [(m.sender, m.direction, m.text) for m in msgs] == [
        (None, "UNKNOWN", "메모 한 줄"), ("나", "OUTBOUND", "x")]


def test_crlf_bom_spacing_and_case():
    raw = ("\ufeff----- 2026년 1월 5일 월요일 -----\r\n"
           "[저] [오후 11:59] 끝\r\n\r\n"
           "[본인][오전 1:02]붙음\r\n"
           "[ 동료 B ] [am 12:05]   앞뒤 공백  \r\n")
    msgs = fc.parse_kakao(raw)
    assert [(m.sender, m.at, m.text) for m in msgs] == [
        ("저", datetime(2026, 1, 5, 23, 59), "끝"),
        ("본인", datetime(2026, 1, 5, 1, 2), "붙음"),
        ("동료 B", datetime(2026, 1, 5, 0, 5), "앞뒤 공백")]
    assert [m.direction for m in msgs] == ["OUTBOUND", "OUTBOUND", "INBOUND"]


def test_sha256_known_vector():
    assert fc.sha256_hex("abc") == (
        "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")


# ── 데모 출력 ───────────────────────────────────────────────────────────

def _demo_output():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fc.main()
    return buf.getvalue()


def test_demo_deterministic_and_sections_fit_page():
    out = _demo_output()
    assert out == _demo_output()
    assert out.startswith(fc.LEGAL_NOTICE)
    sections, cur = {}, None
    for line in out.splitlines():
        m = re.fullmatch(r"=== (.+) ===", line)
        if m:
            cur = sections.setdefault(m.group(1), [])
        elif cur is not None:
            cur.append(line)
    assert list(sections) == ["checks", "timeline · conflicts", "kakao"]
    for name, lines in sections.items():
        assert 0 < len(lines) <= 12, name
        assert all(len(s) <= 64 for s in lines), name
        assert "합성 데이터" in lines[0], name       # 예시 표시


def test_demo_values_follow_from_demo_data():
    events = fc.DEMO_EVENTS
    assert len(fc.missing_info(events)) == 11
    assert [r.phrase for r in fc.detect_risks(fc.case_text(events))] == [
        "계속", "분명히", "고의로", "매번", "모두"]
    assert [e.id for e in fc.timeline(events)] == [
        "E1", "E2", "E5", "E4", "E6", "E3"]
    assert [(c.kind, c.event_ids) for c in fc.check_consistency(events)] == [
        ("LOCATION", ("E1", "E2")), ("ACTOR", ("E3",))]
    msgs = fc.parse_kakao(fc.DEMO_EXPORT)
    assert [m.at.strftime("%d %H:%M") for m in msgs] == [
        "02 11:30", "02 11:58", "02 12:03", "02 12:10", "03 00:30",
        "03 13:07"]


if __name__ == "__main__":
    tests = [f for name, f in sorted(globals().items())
             if name.startswith("test_") and callable(f)]
    for t in tests:
        t()
    print(f"{len(tests)} tests")
    print("ok")
