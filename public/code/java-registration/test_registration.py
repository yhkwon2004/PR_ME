"""registration.py 검사 — 평범한 assert만 사용 (pytest 불필요).

실행: python3 -I test_registration.py   → 마지막 줄에 ok
-I 모드에서는 스크립트 폴더가 sys.path에 없으므로 파일 경로로 모듈을 읽는다.
과목 DB 8개 · 예시 학생 A의 기록은 스크린샷을 옮겨 적은 값이고, X · P · T
과목과 학생 B · C · D · Q · Z · u · v는 모두 검사용 합성 데이터다.
"""
import contextlib
import importlib.util
import io
import random
import re
import sys
import threading
import time
from itertools import combinations
from pathlib import Path

sys.dont_write_bytecode = True      # 공개 폴더에 __pycache__를 남기지 않음
_path = Path(__file__).with_name("registration.py")
_spec = importlib.util.spec_from_file_location("registration", _path)
rg = importlib.util.module_from_spec(_spec)
sys.modules["registration"] = rg
_spec.loader.exec_module(rg)

SCHED = {c.course_id: c.schedule for c in rg.COURSES}
TS = rg.TimeSlot


def example_service():
    return rg.make_service(rg.Database(rg.COURSES, rg.EXAMPLE_ROWS))


def expect_error(exc, fn, *args):
    try:
        fn(*args)
    except exc:
        return
    raise AssertionError(f"{exc.__name__} 없음: {fn.__name__}{args!r}")


# ── Algorithm 1: parse_schedule · conflicts_with · is_time_conflict ─────
def test_parse_schedule():
    assert rg.parse_schedule("Tue 13:00-14:30, Thu 13:00-14:30") == [
        TS("Tue", 780, 870), TS("Thu", 780, 870)]
    assert rg.parse_schedule("Mon 00:00-23:59") == [TS("Mon", 0, 1439)]
    # 쉼표 뒤 공백 유무와 앞뒤 공백은 상관없다
    assert rg.parse_schedule(" Wed 09:00-10:30 ,Fri 11:00-12:00") == [
        TS("Wed", 540, 630), TS("Fri", 660, 720)]


def test_parse_rejects_bad_format():
    for bad in ("", "Tue", "Tue 13:00", "tue 13:00-14:30",
                "Xyz 13:00-14:30", "Tue 13:00-14:30,", "Tue 1:00-2:00",
                "Tue 24:00-24:30", "Tue 13:60-14:00", "Tue 13:00~14:30",
                "Tue 14:30-13:00", "Tue 13:00-13:00",
                "Tue 1\u0663:00-14:30"):      # 아랍-인도 숫자 3 (ASCII만 허용)
        expect_error(ValueError, rg.parse_schedule, bad)


def test_conflicts_with_interval_rules():
    a = TS("Mon", 540, 630)                         # 09:00-10:30
    assert a.conflicts_with(TS("Mon", 600, 700))    # 부분 겹침
    assert a.conflicts_with(TS("Mon", 560, 600))    # 포함
    assert a.conflicts_with(a)                      # 같은 구간
    assert not a.conflicts_with(TS("Tue", 540, 630))   # 다른 요일
    # 경계: 끝 = 다음 시작은 겹침 아님, 1분이라도 겹치면 충돌 (예시 가정)
    assert not a.conflicts_with(TS("Mon", 630, 720))
    assert not TS("Mon", 630, 720).conflicts_with(a)
    assert a.conflicts_with(TS("Mon", 629, 720))
    assert not rg.is_time_conflict(*rg.BOUNDARY)


def test_documented_pairs():
    # 과목 DB 화면으로 확인한 검증 사례
    for x, y, want in rg.DOCUMENTED_PAIRS:
        assert rg.is_time_conflict(SCHED[x], SCHED[y]) is want, (x, y)
    assert rg.overlaps(SCHED["1002"], SCHED["1007"]) == [
        TS("Tue", 780, 870), TS("Thu", 780, 870)]
    assert rg.overlaps(SCHED["1002"], SCHED["1008"]) == [
        TS("Tue", 840, 870), TS("Thu", 840, 870)]     # 14:00-14:30
    assert rg.overlaps(SCHED["1003"], SCHED["1005"]) == []


def test_all_pairs_symmetric_and_three_conflicts():
    hits = set()
    for x, y in combinations(sorted(SCHED), 2):
        c = rg.is_time_conflict(SCHED[x], SCHED[y])
        assert c == rg.is_time_conflict(SCHED[y], SCHED[x])   # 대칭
        assert c == bool(rg.overlaps(SCHED[x], SCHED[y]))
        if c:
            hits.add((x, y))
    assert hits == {("1002", "1007"), ("1002", "1008"), ("1007", "1008")}


# ── Algorithm 2: 평균 성적 · 학점 상한 ──────────────────────────────────
def test_example_average_is_3_83_and_cap_18():
    avg = rg.average_grade(rg.EXAMPLE_ROWS)
    assert abs(avg - 11.5 / 3) < 1e-12           # in_progress 1008 제외
    assert f"{avg:.2f}" == "3.83"
    assert rg.credit_limit(avg) == 18
    assert example_service().students.get_average_grade("A") == avg


def test_credit_limit_threshold():
    assert rg.credit_limit(4.0) == 21               # 경계 4.0은 21학점
    assert rg.credit_limit(4.5) == 21
    assert rg.credit_limit(3.99) == 18
    assert rg.credit_limit(0.0) == 18
    assert rg.average_grade([]) == 0.0              # 이수 0과목 (예시 가정)
    only_now = [rg.Enrollment("Z", "1001", None, 1, rg.IN_PROGRESS)]
    assert rg.average_grade(only_now) == 0.0


def test_current_credits_scope():
    svc = example_service()
    assert svc.get_current_credits("A", 1) == 3     # 1학기 in_progress 1008
    assert svc.get_current_credits("A", 2) == 0     # 2학기는 아직 비어 있음
    assert svc.get_enrolled_courses("A", 1) == ["1008"]
    assert svc.get_current_credits("없는 학생", 2) == 0
    # P_{u,k}는 in_progress만 — 같은 학기 번호의 completed 행은 세지 않는다
    done = rg.Enrollment("D", "1008", 4.0, 2, rg.COMPLETED)
    svc = rg.make_service(rg.Database(rg.COURSES, [done]))
    assert svc.get_enrolled_courses("D", 2) == []
    assert svc.get_current_credits("D", 2) == 0
    assert svc.enroll_student("D", "1002", 2).ok      # 1008과 겹쳐도 승인


def test_synthetic_cap_18_vs_21():
    for sid, n_ok in (("B", 6), ("C", 7)):
        svc = rg.make_service(rg.Database(rg.synthetic_catalog(),
                                          rg.synthetic_rows(sid)))
        ds = [svc.enroll_student(sid, f"X{i + 1}", 2) for i in range(8)]
        assert [d.ok for d in ds] == [True] * n_ok + [False] * (8 - n_ok)
        assert all(d.reason is rg.Reason.CREDIT_LIMIT for d in ds[n_ok:])
        assert svc.get_current_credits(sid, 2) == 3 * n_ok
        assert svc.get_current_credits(sid, 2) <= ds[0].limit


# ── Algorithm 3: enroll_student ─────────────────────────────────────────
def test_available_courses_hide_completed():
    # 스크린샷의 신청 화면 목록과 같다: 1002 1003 1006 1007 1008
    assert example_service().get_available_courses("A") == [
        "1002", "1003", "1006", "1007", "1008"]


def test_example_enrollment_sequence():
    svc = example_service()
    R = rg.Reason
    got = [svc.enroll_student("A", c, 1) for c in rg.DEMO_REQUESTS]
    assert [d.reason for d in got] == [
        R.DUPLICATE, R.CONFLICT, R.CONFLICT, R.OK, R.OK]
    assert got[1].conflict_with == "1008" and got[2].conflict_with == "1008"
    assert (got[3].current, got[3].limit) == (3, 18)
    assert (got[4].current, got[4].limit) == (6, 18)
    assert svc.get_enrolled_courses("A", 1) == ["1008", "1003", "1006"]
    assert svc.get_current_credits("A", 1) == 9
    # 이수 완료 과목 재신청도 중복으로 거절 (예시 가정)
    assert svc.enroll_student("A", "1005", 1).reason is R.DUPLICATE


def test_gate_order_duplicate_before_conflict():
    # 1008은 자기 자신과도 시간이 겹치지만, 중복 관문이 먼저다 (예시 가정)
    svc = example_service()
    assert svc.enroll_student("A", "1008", 1).reason is rg.Reason.DUPLICATE


def test_rejection_leaves_table_unchanged():
    svc = example_service()
    before = list(svc.db.enrollments)
    for c in ("1008", "1002", "1007", "1005"):
        assert not svc.enroll_student("A", c, 1).ok
    assert svc.db.enrollments == before
    svc.enroll_student("A", "1003", 1)
    assert svc.db.enrollments == before + [
        rg.Enrollment("A", "1003", None, 1, rg.IN_PROGRESS)]


def test_other_semester_is_independent():
    # 다른 학기의 in_progress와는 충돌 · 학점을 따지지 않는다 (예시 가정)
    svc = example_service()
    assert svc.enroll_student("A", "1002", 3).ok


def test_database_validation():
    expect_error(KeyError, rg.Database, rg.COURSES,
                 [rg.Enrollment("A", "9999", None, 1, rg.IN_PROGRESS)])
    bad = rg.Course("9", "형식 오류", 3, "Tue 13:00")
    expect_error(ValueError, rg.Database, [bad])
    # 상태 · 성적 짝: completed는 성적 필수, in_progress는 NULL
    for row in (rg.Enrollment("A", "1001", None, 1, rg.COMPLETED),
                rg.Enrollment("A", "1001", 3.0, 1, rg.IN_PROGRESS),
                rg.Enrollment("A", "1001", 3.0, 1, "dropped")):
        expect_error(ValueError, rg.Database, rg.COURSES, [row])


def _hhmm(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def test_invariant_random_requests():
    """불변식: 승인 직후 P_{u,k}는 서로 겹치지 않고 cur_{u,k} ≤ L(u)."""
    rnd = random.Random(20230601)
    days = ("Mon", "Tue", "Wed", "Thu", "Fri")
    seen = set()
    for _ in range(30):
        n = 24
        courses = []
        for i in range(n):
            a = rnd.randrange(8 * 60, 18 * 60, 30)
            b = a + rnd.choice((50, 60, 75, 90))
            slots = [f"{d} {_hhmm(a)}-{_hhmm(b)}"
                     for d in rnd.sample(days, rnd.choice((1, 1, 2)))]
            courses.append(rg.Course(f"T{i}", "합성", rnd.choice((2, 3)),
                                     ", ".join(slots)))
        rows = [rg.Enrollment(u, f"T{j}", rnd.choice((3.0, 3.5, 4.0, 4.5)),
                              1, rg.COMPLETED)
                for u in "uv" for j in rnd.sample(range(n), 2)]
        svc = rg.make_service(rg.Database(courses, rows))
        for _ in range(80):
            u, c = rnd.choice("uv"), f"T{rnd.randrange(n)}"
            k = rnd.choice((2, 3))
            before = len(svc.db.enrollments)
            d = svc.enroll_student(u, c, k)
            seen.add(d.reason)
            assert len(svc.db.enrollments) == before + (1 if d.ok else 0)
            P = svc.get_enrolled_courses(u, k)
            assert len(P) == len(set(P))
            for x, y in combinations(P, 2):
                assert not rg.is_time_conflict(svc.get_course_schedule(x),
                                               svc.get_course_schedule(y))
            L = rg.credit_limit(svc.students.get_average_grade(u))
            assert svc.get_current_credits(u, k) <= L
    assert seen == set(rg.Reason)       # 네 판정이 모두 실제로 나왔다


def _slow(svc):
    """검사와 기록 사이를 일부러 넓혀, lock이 없으면 경쟁이 드러나게 한다."""
    real = svc.get_current_credits

    def slow(*args):
        time.sleep(0.002)
        return real(*args)
    svc.get_current_credits = slow
    return svc


def _run_threads(fns):
    gate = threading.Barrier(len(fns))
    out = []

    def run(fn):
        gate.wait()
        out.append(fn())
    ts = [threading.Thread(target=run, args=(fn,)) for fn in fns]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return out


def test_concurrent_requests_respect_cap():
    # 스레드 여러 개가 동시에 신청해도 lock 덕분에 상한을 넘지 않는다
    for _ in range(5):
        svc = _slow(rg.make_service(rg.Database(rg.synthetic_catalog(),
                                                rg.synthetic_rows("B"))))
        got = _run_threads([lambda c=f"X{i + 1}": svc.enroll_student("B", c, 2)
                            for i in range(8)])
        assert sum(d.ok for d in got) == 6                  # 18학점 / 3
        assert svc.get_current_credits("B", 2) == 18
        # 같은 과목을 동시에 여러 번 신청하면 한 번만 승인
        svc = _slow(rg.make_service(rg.Database(rg.synthetic_catalog())))
        got = _run_threads([lambda: svc.enroll_student("Q", "X1", 2)] * 6)
        assert sum(d.ok for d in got) == 1
        assert svc.get_enrolled_courses("Q", 2) == ["X1"]


# ── 데모 출력 형식 ──────────────────────────────────────────────────────
def test_demo_sections_fit_page_limits():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rg.main()
    secs, cur = {}, None
    for line in buf.getvalue().split("\n"):
        m = re.fullmatch(r"=== (.+) ===", line)
        if m:
            cur = secs.setdefault(m.group(1), [])
        elif cur is not None:
            cur.append(line.rstrip())
    assert list(secs) == ["conflict", "credit cap", "enroll"]
    for name, lines in secs.items():
        while lines and not lines[-1]:
            lines.pop()
        assert len(lines) <= 12, (name, len(lines))
        assert all(len(l) <= 64 for l in lines), name
    assert "  ḡ = 11.5 / 3 = 3.83 < 4.0 → L = 18" in secs["credit cap"]
    assert "합성 데이터" in "\n".join(secs["credit cap"])


if __name__ == "__main__":
    tests = [f for name, f in sorted(globals().items())
             if name.startswith("test_") and callable(f)]
    for t in tests:
        t()
    print(f"{len(tests)} tests")
    print("ok")
