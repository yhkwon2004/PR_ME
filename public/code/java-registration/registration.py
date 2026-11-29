#!/usr/bin/env python3
"""JAVA 수강신청 알고리즘 — 중복 신청 · 시간표 충돌 · 학점 상한 검증.

포트폴리오 TECH NOTES(java-registration)에 적은 수강신청 규칙을 Python 3으로
다시 구현한 코드입니다. 원래 프로젝트는 Java(Swing · SQLite · 소켓 서버)
프로그램이고, 이 파일은 포트폴리오를 위해 새로 쓴 구현이며 원본 코드가
아닙니다. 클래스 · 메서드 이름은 원본 클래스 다이어그램에 있는 이름
(ScheduleUtils.parseSchedule, TimeSlot.conflictsWith, StudentService.
getAverageGrade, EnrollmentService.enrollStudent …)과 주석으로 짝지어 두었고,
본문은 TECH NOTES의 규칙만 보고 새로 썼습니다. SQLite university DB 대신
메모리 안의 courses · enrollments 표를 씁니다.

    python3 -I registration.py          # 데모
    python3 -I test_registration.py     # 단위 테스트

처리 흐름 (식 번호는 포트폴리오 페이지의 번호)
    Algorithm 1  시간표 충돌   'Day HH:MM-HH:MM[, …]' → TimeSlot → 겹침   식 (1) ~ (3)
    Algorithm 2  학점 상한     completed 평균 ≥ 4.0 → 21학점, 미만 → 18   식 (4) ~ (6)
    Algorithm 3  수강신청 검증  중복 → 시간표 충돌 → 학점 상한 → in_progress  식 (7) · (8)

자료에 있는 것: 세 규칙과 기준값(4.0 · 21 · 18학점), schedule 문자열 형식,
과목 DB 8개 행(모두 3학점), 예시 학생의 이수 기록(평균 3.83 → 18학점).
예시 가정 — 원본 기록이 없어 이 구현이 정한 것:
    · 끝 시각 = 다음 시작 시각이면 충돌이 아니다 (반열린 구간 [a, b))
    · 시각은 자정부터 분(int)으로 바꿔 비교한다 (원본 TimeSlot은 Date형)
    · 현재 학점은 같은 학기의 in_progress 과목만 더한다
    · 검사 순서는 중복 → 충돌 → 상한이고, 첫 거절 이유 하나만 돌려준다
    · 중복 판정은 completed · in_progress 기록을 모두 본다
    · 이수 완료 과목이 없으면 평균 0.0 → 18학점
    · 검사와 기록을 lock 하나로 묶는다 (원본 EnrollmentRequest에 lock 필드가
      있다는 것만 다이어그램에 있고, 쓰임새는 기록이 없다)

불변식: 처음 표에서 성립하고 enrollments가 enroll_student로만 바뀌면, 한
학생 · 한 학기의 in_progress 과목끼리는 시간이 겹치지 않고 학점 합은 상한
L(u) 이하다 (test_registration.py가 무작위 신청 열로 검사).
표준 라이브러리만 쓰고 난수가 없으므로 출력은 항상 같습니다.
"""
from __future__ import annotations

import re
import threading
from collections.abc import Iterable
from enum import Enum
from itertools import combinations
from typing import NamedTuple

# ── 표 행 ────────────────────────────────────────────────────────────────
COMPLETED, IN_PROGRESS = "completed", "in_progress"   # enrollments.status


class Course(NamedTuple):
    """courses 표 한 행 (teacherId 열은 이 검증에 쓰지 않아 뺐다)."""
    course_id: str
    name: str
    credit: int
    schedule: str      # 예: 'Tue 13:00-14:30, Thu 13:00-14:30'


class Enrollment(NamedTuple):
    """enrollments 표 한 행. in_progress 과목의 grade는 None(NULL)."""
    student_id: str
    course_id: str
    grade: float | None
    semester: int
    status: str        # COMPLETED | IN_PROGRESS


# ── ScheduleUtils: 시간표 문자열 → TimeSlot ─────────────────────────────
DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_HM = r"([01][0-9]|2[0-3]):([0-5][0-9])"   # HH:MM 00:00–23:59, ASCII 숫자만
SLOT_RE = re.compile(rf"({'|'.join(DAYS)}) {_HM}-{_HM}")   # 한 조각


# [region:schedule]
class TimeSlot(NamedTuple):
    """수업 구간 [start, end) — 자정부터 분 (Java: TimeSlot)."""
    day: str
    start: int
    end: int

    def conflicts_with(self, other: TimeSlot) -> bool:
        """식 (2). 끝 = 다음 시작이면 겹침이 아니다 (예시 가정)."""
        return (self.day == other.day
                and self.start < other.end and other.start < self.end)


def parse_schedule(schedule: str) -> list[TimeSlot]:
    """'Day HH:MM-HH:MM[, …]' → TimeSlot 목록 (Java: parseSchedule)."""
    slots = []
    for part in schedule.split(","):
        match = SLOT_RE.fullmatch(part.strip())
        if match is None:
            raise ValueError(f"시간표 형식 오류: {part!r}")
        day, h1, m1, h2, m2 = match.groups()
        a, b = int(h1) * 60 + int(m1), int(h2) * 60 + int(m2)
        if a >= b:
            raise ValueError(f"시작이 끝보다 늦거나 같음: {part!r}")
        slots.append(TimeSlot(day, a, b))
    return slots
# [end:schedule]


def is_time_conflict(x: str, y: str) -> bool:
    """식 (3) — 두 시간표에 겹치는 TimeSlot 쌍이 하나라도 있으면 참.

    Java: ScheduleUtils.isTimeConflict(String, String). 끝 = 다음 시작
    (예: 10:30 종료와 10:30 시작)은 겹침이 아니다 (예시 가정).
    시간 O(|S(x)| · |S(y)|), 과목 DB 8개는 모두 구간 2개.
    """
    ys = parse_schedule(y)
    return any(s.conflicts_with(t) for s in parse_schedule(x) for t in ys)


def overlaps(x: str, y: str) -> list[TimeSlot]:
    """두 시간표가 실제로 겹치는 구간들 — 데모 출력에서 근거로 보여 준다."""
    ys = parse_schedule(y)
    return [TimeSlot(s.day, max(s.start, t.start), min(s.end, t.end))
            for s in parse_schedule(x) for t in ys if s.conflicts_with(t)]


# ── 학점 상한: 평균 성적 → L(u) ──────────────────────────────────────────
# [region:credit]
GPA_THRESHOLD = 4.0          # 평균 성적 기준 (TECH NOTES)
CAP_HIGH, CAP_LOW = 21, 18   # 기준 이상 · 미만일 때 신청 학점 상한


def average_grade(rows: Iterable[Enrollment]) -> float:
    """식 (4) — completed 과목 성적의 산술 평균 ḡ.

    in_progress 과목은 성적이 NULL이라 빠진다. 이수 완료 과목이
    없으면 0.0을 돌려 18학점 쪽이 된다 (예시 가정).
    """
    grades = [r.grade for r in rows if r.status == COMPLETED]
    return sum(grades) / len(grades) if grades else 0.0


def credit_limit(average: float) -> int:
    """식 (5) — 평균 ≥ 4.0이면 21학점, 미만이면 18학점 (4.0은 21)."""
    return CAP_HIGH if average >= GPA_THRESHOLD else CAP_LOW


def current_credits(rows: Iterable[Enrollment],
                    courses: dict[str, Course], semester: int) -> int:
    """식 (6) — 학기 k의 in_progress 학점 합 (합산 범위는 예시 가정)."""
    return sum(courses[r.course_id].credit for r in rows
               if r.status == IN_PROGRESS and r.semester == semester)
# [end:credit]


# ── 저장소와 서비스 ──────────────────────────────────────────────────────
class Database:
    """SQLite university DB의 courses · enrollments 표를 대신하는 메모리 표."""

    def __init__(self, courses: Iterable[Course],
                 enrollments: Iterable[Enrollment] = ()) -> None:
        self.courses = {c.course_id: c for c in courses}
        for c in self.courses.values():
            parse_schedule(c.schedule)     # 형식이 틀린 과목은 여기서 거부
        self.enrollments: list[Enrollment] = []
        for row in enrollments:
            self.insert(row)

    def insert(self, row: Enrollment) -> None:
        """행 하나를 추가한다. 없는 과목이나 상태 · 성적이 어긋난 행은 거부.

        completed 행은 성적이 있어야 평균(식 (4))에 들어갈 수 있고,
        in_progress 행은 성적이 NULL이다 (스크린샷 enrollments 표와 같음).
        """
        if row.course_id not in self.courses:
            raise KeyError(f"없는 과목: {row.course_id}")
        if row.status not in (COMPLETED, IN_PROGRESS):
            raise ValueError(f"알 수 없는 상태: {row.status!r}")
        if (row.grade is None) != (row.status == IN_PROGRESS):
            raise ValueError(f"상태와 성적이 어긋남: {row}")
        self.enrollments.append(row)

    def rows(self, student_id: str) -> list[Enrollment]:
        """한 학생의 수강 기록 (추가된 순서)."""
        return [r for r in self.enrollments if r.student_id == student_id]


class StudentService:
    """Java: StudentService — 이 구현에는 평균 성적 조회만 둔다."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def get_average_grade(self, student_id: str) -> float:
        """Java: getAverageGrade(String) — 식 (4)."""
        return average_grade(self.db.rows(student_id))


class Reason(Enum):
    """enroll_student의 판정 — 승인 또는 첫 거절 이유 하나."""
    OK = "승인"
    DUPLICATE = "중복 신청"
    CONFLICT = "시간표 충돌"
    CREDIT_LIMIT = "학점 상한"


class Decision(NamedTuple):
    """신청 하나의 판정. Java enrollStudent는 boolean을 돌려주지만(클래스
    다이어그램), 여기서는 거절 이유와 계산 값을 함께 담는다."""
    reason: Reason
    conflict_with: str | None = None   # CONFLICT일 때 겹친 기존 과목
    current: int | None = None         # 신청 전 학기 학점 합 cur
    limit: int | None = None           # 학점 상한 L(u)

    @property
    def ok(self) -> bool:
        return self.reason is Reason.OK


class EnrollmentService:
    """Java: EnrollmentService — 수강신청 규칙 검사와 기록."""

    def __init__(self, db: Database, students: StudentService) -> None:
        self.db = db
        self.students = students
        self._lock = threading.Lock()

    def get_course_schedule(self, course_id: str) -> str:
        """Java: getCourseSchedule(String)."""
        return self.db.courses[course_id].schedule

    def get_course_credits(self, course_id: str) -> int:
        """Java: getCourseCredits(String)."""
        return self.db.courses[course_id].credit

    def is_course_enrolled(self, student_id: str, course_id: str) -> bool:
        """Java: isCourseEnrolled(String, String) — 식 (7), completed 포함."""
        return any(r.course_id == course_id
                   for r in self.db.rows(student_id))

    def get_enrolled_courses(self, student_id: str,
                             semester: int) -> list[str]:
        """Java: getEnrolledCourses(String, int) — P_{u,k}, 신청 순서."""
        return [r.course_id for r in self.db.rows(student_id)
                if r.status == IN_PROGRESS and r.semester == semester]

    def get_current_credits(self, student_id: str, semester: int) -> int:
        """Java: getCurrentCredits(String, int) — 식 (6)."""
        return current_credits(self.db.rows(student_id), self.db.courses,
                               semester)

    def is_schedule_conflict(self, student_id: str, course_id: str,
                             semester: int) -> str | None:
        """Java: isScheduleConflict(String, String, int).

        Java는 boolean이지만, 여기서는 겹친 기존 과목 번호(없으면 None).
        """
        new = self.get_course_schedule(course_id)
        for other in self.get_enrolled_courses(student_id, semester):
            if is_time_conflict(new, self.get_course_schedule(other)):
                return other
        return None

    def add_enrollment(self, student_id: str, course_id: str,
                       semester: int) -> None:
        """Java: addEnrollment(String, String, int) — grade NULL 행 추가."""
        self.db.insert(Enrollment(student_id, course_id, None, semester,
                                  IN_PROGRESS))

    def get_available_courses(self, student_id: str) -> list[str]:
        """신청 화면 목록 — 이수 완료 과목은 뺀다 (스크린샷에서 본 동작)."""
        done = {r.course_id for r in self.db.rows(student_id)
                if r.status == COMPLETED}
        return [c for c in self.db.courses if c not in done]

    # [region:enroll]
    def enroll_student(self, student_id: str, course_id: str,
                       semester: int) -> Decision:
        """Java: enrollStudent(String, String, int) — 세 관문 뒤 기록.

        검사와 기록을 한 lock 안에서 해, 동시에 들어온 신청이 같은
        남은 학점을 두 번 쓰지 못하게 한다 (예시 설계).
        """
        with self._lock:
            if self.is_course_enrolled(student_id, course_id):
                return Decision(Reason.DUPLICATE)
            other = self.is_schedule_conflict(student_id, course_id,
                                              semester)
            if other is not None:
                return Decision(Reason.CONFLICT, conflict_with=other)
            limit = credit_limit(self.students.get_average_grade(student_id))
            cur = self.get_current_credits(student_id, semester)
            if cur + self.get_course_credits(course_id) > limit:
                return Decision(Reason.CREDIT_LIMIT, current=cur,
                                limit=limit)
            self.add_enrollment(student_id, course_id, semester)
            return Decision(Reason.OK, current=cur, limit=limit)
    # [end:enroll]


def make_service(db: Database) -> EnrollmentService:
    """DB 하나에 StudentService · EnrollmentService를 묶는다."""
    return EnrollmentService(db, StudentService(db))


# ── 데이터 ───────────────────────────────────────────────────────────────
# 과목 DB 8행 — 포트폴리오 스크린샷의 courses 표를 옮겨 적은 값 (모두 3학점)
COURSES = (
    Course("1001", "Introduction to Korean Literature", 3,
           "Mon 09:00-10:30, Wed 09:00-10:30"),
    Course("1002", "Intelligent Robotics", 3,
           "Tue 13:00-14:30, Thu 13:00-14:30"),
    Course("1003", "Robot Control", 3, "Mon 14:00-15:30, Wed 14:00-15:30"),
    Course("1004", "Modern Korean Grammar", 3,
           "Tue 09:00-10:30, Thu 09:00-10:30"),
    Course("1005", "Digital Signal Processing", 3,
           "Mon 11:00-12:30, Wed 11:00-12:30"),
    Course("1006", "Calculus", 3, "Tue 11:00-12:30, Thu 11:00-12:30"),
    Course("1007", "Probability and Statistics", 3,
           "Tue 13:00-14:30, Thu 13:00-14:30"),
    Course("1008", "Differential Equations", 3,
           "Tue 14:00-15:30, Thu 14:00-15:30"),
)

# 예시 학생 — 스크린샷 enrollments 표에 있는 한 학생의 기록 (학번은 'A'로 바꿈)
EXAMPLE_STUDENT = "A"
EXAMPLE_ROWS = (
    Enrollment("A", "1005", 4.0, 1, COMPLETED),
    Enrollment("A", "1004", 4.5, 1, COMPLETED),
    Enrollment("A", "1001", 3.0, 1, COMPLETED),
    Enrollment("A", "1008", None, 1, IN_PROGRESS),
)

# 과목 DB 화면으로 확인한 검증 사례 (x, y, 충돌 여부)
DOCUMENTED_PAIRS = (("1002", "1007", True), ("1002", "1008", True),
                    ("1003", "1005", False))
# 경계 처리 시연 — 끝 시각 = 다음 시작 시각 (예시 가정, 합성 시간표)
BOUNDARY = ("Mon 09:00-10:30", "Mon 10:30-12:00")
# 데모의 신청 순서 (예시)
DEMO_REQUESTS = ("1008", "1002", "1007", "1003", "1006")

# 학점 상한 시연용 합성 학생 — 이수 완료 성적만 다르다 (평균 3.9 · 4.0)
SYNTHETIC_GRADES = {"B": (4.0, 3.8), "C": (4.5, 3.5)}


def synthetic_catalog() -> list[Course]:
    """합성 데이터: 시간이 겹치지 않는 3학점 과목 X1–X8 + 이수 기록용 P1–P2."""
    days, times = ("Mon", "Tue", "Wed", "Thu"), ("09:00-10:30", "13:00-14:30")
    xs = [Course(f"X{i + 1}", f"합성 과목 {i + 1}", 3,
                 f"{days[i // 2]} {times[i % 2]}") for i in range(8)]
    ps = [Course(f"P{i + 1}", f"합성 이수 과목 {i + 1}", 3, "Fri 09:00-10:30")
          for i in range(2)]
    return xs + ps


def synthetic_rows(student_id: str) -> list[Enrollment]:
    """합성 학생의 이수 완료 기록 (1학기, P1 · P2)."""
    return [Enrollment(student_id, f"P{j + 1}", g, 1, COMPLETED)
            for j, g in enumerate(SYNTHETIC_GRADES[student_id])]


# ── 데모 ─────────────────────────────────────────────────────────────────
def _hm(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _fmt_slots(slots: list[TimeSlot]) -> str:
    """같은 시각대는 요일을 묶어 'Tue·Thu 14:00-14:30'처럼 쓴다."""
    groups: dict[tuple[int, int], list[str]] = {}
    for s in slots:
        groups.setdefault((s.start, s.end), []).append(s.day)
    return ", ".join(f"{'·'.join(d)} {_hm(a)}-{_hm(b)}"
                     for (a, b), d in groups.items())


def show_conflict() -> None:
    sched = {c.course_id: c.schedule for c in COURSES}
    print("=== conflict ===")
    print(f"과목 DB {len(sched)}개(스크린샷 재입력) · 구간 [a, b) 분 단위")
    print(f"1002 '{sched['1002']}'")
    print("  → " + ", ".join(f"({s.day}, {s.start}, {s.end})"
                             for s in parse_schedule(sched["1002"])))
    for x, y, _ in DOCUMENTED_PAIRS:
        ov = overlaps(sched[x], sched[y])
        verdict = f"충돌  겹침 {_fmt_slots(ov)}" if ov else "충돌 없음"
        print(f"{x} × {y}  {verdict}")
    pairs = list(combinations(sorted(sched), 2))
    hits = [f"{x}×{y}" for x, y in pairs
            if is_time_conflict(sched[x], sched[y])]
    print(f"전체 {len(pairs)}쌍 중 충돌 {len(hits)}쌍: {' '.join(hits)}")
    a, b = BOUNDARY
    verdict = "충돌" if is_time_conflict(a, b) else "충돌 없음"
    print(f"경계(예시 가정) {a} × {b} → {verdict}")


def _cmp(x: float, y: float) -> str:
    return "≥" if x >= y else "<"


def show_credit_cap() -> None:
    print("=== credit cap ===")
    grades = [r.grade for r in EXAMPLE_ROWS if r.status == COMPLETED]
    avg = average_grade(EXAMPLE_ROWS)
    print("예시 학생 completed " + " · ".join(f"{g:.1f}" for g in grades)
          + " (in_progress 제외)")
    print(f"  ḡ = {sum(grades):.1f} / {len(grades)} = {avg:.2f}"
          f" {_cmp(avg, GPA_THRESHOLD)} {GPA_THRESHOLD}"
          f" → L = {credit_limit(avg)}")
    print("합성 데이터 · 겹치지 않는 3학점 과목 X1–X8을 차례로 신청")
    for sid in SYNTHETIC_GRADES:
        svc = make_service(Database(synthetic_catalog(), synthetic_rows(sid)))
        avg = svc.students.get_average_grade(sid)
        print(f"학생 {sid}  ḡ = {avg:.2f} {_cmp(avg, GPA_THRESHOLD)}"
              f" {GPA_THRESHOLD} → L = {credit_limit(avg)}")
        ok, total, no = [], [], []
        for cid in (f"X{i + 1}" for i in range(8)):
            d = svc.enroll_student(sid, cid, 2)
            if d.ok:
                ok.append(cid)
                total.append(str(d.current + svc.get_course_credits(cid)))
            else:
                no.append((cid, d))
        print(f"  승인 {' '.join(ok)} · 누적 {' '.join(total)}")
        if no:
            cid, d = no[0]
            why = " · ".join(sorted({n.reason.value for _, n in no}))
            cr = svc.get_course_credits(cid)
            print(f"  거절 {' '.join(c for c, _ in no)} · {d.current} + {cr}"
                  f" = {d.current + cr} > {d.limit} ({why})")


def _explain(svc: EnrollmentService, u: str, cid: str, d: Decision) -> str:
    if d.reason is Reason.DUPLICATE:
        old = next(r for r in svc.db.rows(u) if r.course_id == cid)
        return f"거절  중복 신청 (기존 {old.status})"
    if d.reason is Reason.CONFLICT:
        ov = overlaps(svc.get_course_schedule(cid),
                      svc.get_course_schedule(d.conflict_with))
        return f"거절  시간표 충돌 ← {d.conflict_with} {_fmt_slots(ov)}"
    cr = svc.get_course_credits(cid)
    if d.reason is Reason.CREDIT_LIMIT:
        return f"거절  학점 상한 {d.current} + {cr} > {d.limit}"
    return f"승인  {d.current} + {cr} = {d.current + cr} ≤ {d.limit}"


def show_enroll() -> None:
    db = Database(COURSES, EXAMPLE_ROWS)
    svc = make_service(db)
    u, k = EXAMPLE_STUDENT, 1
    print("=== enroll ===")
    print(f"예시 학생 · {k}학기 신청 (기록: 스크린샷 DB 재입력, 순서: 예시)")
    done = [r.course_id for r in db.rows(u) if r.status == COMPLETED]
    limit = credit_limit(svc.students.get_average_grade(u))
    print(f"completed {' '.join(done)} · in_progress "
          f"{' '.join(svc.get_enrolled_courses(u, k))} · L = {limit}")
    print(f"신청 목록(이수 완료 제외): {' '.join(svc.get_available_courses(u))}")
    for cid in DEMO_REQUESTS:
        print(f"{cid}  {_explain(svc, u, cid, svc.enroll_student(u, cid, k))}")
    print(f"{k}학기 in_progress {' '.join(svc.get_enrolled_courses(u, k))}"
          f" · {svc.get_current_credits(u, k)}학점 ≤ {limit}")


def main() -> None:
    show_conflict()
    print()
    show_credit_cap()
    print()
    show_enroll()


if __name__ == "__main__":
    main()
