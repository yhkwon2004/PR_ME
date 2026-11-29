"""FACTLINE 기록 · 증거 정리 — 규칙 기반 사실 점검과 카카오톡 내보내기 파싱.

포트폴리오 TECH NOTES에 적은 방식을 Python으로 새로 구현한 코드입니다.
원 웹앱(Next.js · TypeScript)의 코드가 아니며, 원 저장소(GitHub FACTLINE,
2026-04-30 커밋 b13602e)의 README와 domain services에 적힌 규칙 — 육하원칙
여섯 항목, 고정 위험 구절 7개와 구절별 고정 문안, 60분 창, 타임라인 정렬
순서, 카카오톡 줄 형식 — 을 옮기고 구조와 언어는 새로 썼습니다.
AI 질문 엔진 · 저장소 · 화면은 범위 밖입니다.

원칙 'AI does not judge. AI organizes facts.'에 맞게 이 코드도 판단하지
않고 빈 칸과 충돌만 드러냅니다. 사람에게 보이는 문장은 모두 아래 고정
표(SIX_W · REWRITE · CONFLICT_TEXT)에서 고르고, 새 문장을 만들지 않습니다.

  Algorithm 1  사건 블록 점검         육하원칙 빈 칸 G · 위험 표현 R
  Algorithm 2  타임라인 · 모순 점검    정렬 키 κ(e) · LOCATION / ACTOR
  Algorithm 3  카카오톡 내보내기 파싱  날짜 머리줄 · 12→24시간제 · SHA-256

원 구현의 순서 오류(SEQUENCE) 검사는 시각순 정렬을 마친 뒤에
'다음 시각 < 현재 시각'을 보므로 켜질 수 없습니다. 이 구현은 그 검사를
두지 않고, 대신 정렬 불변식 Δ ≥ 0을 check_consistency() 안에서 확인합니다.

주석의 '식 (n)'은 포트폴리오 페이지의 식 번호입니다.
실행: python3 -I fact_checks.py   (표준 라이브러리만 사용, 난수 없음)
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import NamedTuple

# 모든 출력에 붙이는 안내 (원 구현과 같은 문구)
LEGAL_NOTICE = ("본 자료는 법률 자문이 아닙니다.\n"
                "참고용으로 제공되며 최종 판단은 전문가 상담이 필요합니다.")


# ── 사건 블록 ───────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Event:
    """행위 단위 사건 블록 — 셀프 기록에서 나온 행위 하나.

    점검에 쓰는 필드만 둔다. 빈 칸은 None 또는 빈 문자열로 나타낸다.
    """

    id: str
    raw: str                            # 사용자가 쓴 원문
    summary: str                        # 행위 단위로 정리한 설명
    when: datetime | None = None        # t(e): 시각 (대략이면 대표 시각)
    approximate: bool = False           # α(e): 대략적인 시각인가
    approx_text: str | None = None      # a(e): '그 주 중' 같은 대략 시간 글
    location: str | None = None         # ℓ(e): 장소 또는 매체
    actor: str | None = None            # u(e): 행위자
    action: str | None = None           # 무엇을/어떻게
    damage: str | None = None           # 피해 내용 또는 영향
    evidence_ids: tuple[str, ...] = ()  # V(e): 연결된 증거 ID
    created_at: datetime = datetime.min  # c(e): 블록을 작성한 시각


# ── Algorithm 1 · 사건 블록 점검 ────────────────────────────────────────

# 육하원칙 항목 F — (키, 화면 이름). 이 순서가 곧 출력 순서다.
SIX_W = (
    ("when", "언제"),
    ("where", "어디서"),
    ("who", "누가"),
    ("action", "무엇을/어떻게"),
    ("damage", "피해 내용"),
    ("evidence", "증거"),
)

# 위험 구절 K와 구절별 고정 문안 s_k — 원 구현과 같은 목록 · 문장.
# 어느 구절도 다른 구절의 접두어가 아니라서 첫 위치 i_k가 겹치지 않는다.
# i_k는 code point 위치다. 원 구현(JS indexOf)은 UTF-16 위치라 이모지처럼
# BMP 밖 글자가 앞에 있으면 값이 달라지지만, R의 순서는 같다.
RISK_PHRASES = ("항상", "계속", "매번", "모두", "분명히", "고의로", "악의적으로")
REWRITE = {
    "항상": "확인 가능한 기간과 횟수를 특정해 표현하세요.",
    "계속": "반복된 사실이 있다면 날짜 또는 횟수 중심으로 적으세요.",
    "매번": "각 발생 시점이나 대표 사례를 나누어 적으세요.",
    "모두": "대상 범위를 확인 가능한 자료 기준으로 제한하세요.",
    "분명히": "판단 표현 대신 확인 가능한 발언, 문서, 행동을 적으세요.",
    "고의로": "의도 단정 대신 관찰된 행동과 근거 자료를 적으세요.",
    "악의적으로": "감정 평가 대신 구체적 행위와 그 결과를 적으세요.",
}
RISK_REASON = ("단정적이거나 의도 판단으로 읽힐 수 있어 "
               "사실관계 정리에서 다툼이 생길 수 있습니다.")


class Gap(NamedTuple):
    """육하원칙 빈 칸 (e, f)."""

    event_id: str
    field: str                  # SIX_W의 키
    label: str                  # 화면 이름


class Risk(NamedTuple):
    """위험 표현 (k, i_k, s_k)."""

    phrase: str                 # k ∈ K
    index: int                  # i_k: 점검할 글 x에서 처음 나온 위치
    suggestion: str             # s_k: 구절별 고정 문안
    reason: str = RISK_REASON


# [region:check]
def blank_fields(ev: Event) -> dict[str, bool]:
    """식 (2) φ_f(e) — 항목마다 빈 칸인가. 대략 시간 글도 시점으로 친다."""
    return {
        "when": ev.when is None and not ev.approx_text,
        "where": not ev.location,
        "who": not ev.actor,
        "action": not ev.action,
        "damage": not ev.damage,
        "evidence": not ev.evidence_ids,
    }


def missing_info(events: list[Event]) -> list[Gap]:
    """식 (1) 빈 칸 목록 G — 사건은 입력 순, 사건 안에서는 F 순."""
    gaps: list[Gap] = []
    for ev in events:
        blank = blank_fields(ev)
        gaps += [Gap(ev.id, f, label) for f, label in SIX_W if blank[f]]
    return gaps


def detect_risks(x: str) -> list[Risk]:
    """식 (4) 위험 목록 R — 구절마다 첫 위치 하나, 앞에 나온 것부터."""
    hits = [(x.find(k), k) for k in RISK_PHRASES]         # 없으면 -1
    hits = sorted((h for h in hits if h[0] >= 0), key=lambda h: h[0])
    return [Risk(k, i, REWRITE[k]) for i, k in hits]
# [end:check]


def case_text(events: list[Event]) -> str:
    """식 (3) 점검할 글 x — 사건마다 원문과 요약을 줄바꿈으로 잇는다."""
    return "\n".join(f"{ev.raw}\n{ev.summary}" for ev in events)


# ── Algorithm 2 · 타임라인 · 모순 점검 ──────────────────────────────────

# 같은 인물의 이웃한 두 기록을 장소 충돌로 볼 창 τ (원 구현과 같은 값)
OVERLAP_WINDOW = timedelta(minutes=60)

CONFLICT_TEXT = {
    "LOCATION": ("같은 인물이 가까운 시간대에 서로 다른 장소에 있는 것으로 "
                 "기록되어 있습니다."),
    "ACTOR": "행위자가 비어 있어 사건 주체를 확인하기 어렵습니다.",
}


class Conflict(NamedTuple):
    """모순 점검 결과 — 판단이 아니라 '확인이 필요한 기록' 표시."""

    kind: str                   # LOCATION · ACTOR
    event_ids: tuple[str, ...]
    gap: timedelta | None       # LOCATION이면 두 기록의 시각 차 Δ_k

    @property
    def text(self) -> str:
        return CONFLICT_TEXT[self.kind]


# [region:timeline]
def timeline_key(ev: Event) -> tuple:
    """식 (5) κ(e) — 시각 없음은 +∞(맨 뒤), 같은 시각이면 정확 → 대략."""
    untimed = ev.when is None       # True는 False보다 뒤 — T(e) = +∞ 역할
    return (untimed, ev.when or datetime.min, ev.approximate, ev.created_at)


def timeline(events: list[Event]) -> list[Event]:
    """타임라인 L — κ(e) 사전순 안정 정렬 (키가 같으면 입력 순)."""
    return sorted(events, key=timeline_key)


def check_consistency(events: list[Event]) -> list[Conflict]:
    """모순 목록 C — 시각순으로 이웃한 쌍의 장소 충돌, 행위자 빈 칸."""
    found: list[Conflict] = []
    timed = sorted((ev for ev in events if ev.when is not None),
                   key=lambda ev: ev.when)
    for a, b in zip(timed, timed[1:]):
        gap = b.when - a.when
        assert gap >= timedelta(0)      # 식 (7) 정렬 불변식: 역전 없음
        if (a.actor and a.actor == b.actor
                and a.location and b.location and a.location != b.location
                and gap <= OVERLAP_WINDOW):                  # 식 (6)
            found.append(Conflict("LOCATION", (a.id, b.id), gap))
    found += [Conflict("ACTOR", (ev.id,), None)
              for ev in events if not ev.actor]
    return found
# [end:timeline]


# ── Algorithm 3 · 카카오톡 내보내기 파싱 ────────────────────────────────

# 보낸 쪽 이름 N_out — 이 이름이면 OUTBOUND (대소문자 무시)
OUTBOUND_NAMES = frozenset({"나", "저", "본인", "me", "myself"})


class Message(NamedTuple):
    """가져온 메시지 한 건."""

    sender: str | None          # 참여자 이름 (형식 밖 줄은 None)
    direction: str              # OUTBOUND · INBOUND · UNKNOWN
    text: str                   # 원문 (여러 줄이면 줄바꿈으로 이은 그대로)
    at: datetime | None         # 날짜 머리줄 + 시각, 만들 수 없으면 None
    day_text: str | None        # 시각을 못 만들었을 때 남기는 날짜 글
    sha256: str                 # SHA-256(원문 UTF-8), 16진수 64자


# 줄 하나를 만드는 중인 메시지: (발신자, 본문 줄들, 시각, 날짜 글)
Draft = tuple[str | None, list[str], datetime | None, str | None]


def export_lines(raw: str) -> list[str]:
    """줄로 나누고 앞뒤 공백(BOM 포함)을 걷어 낸 뒤 빈 줄을 뺀다."""
    lines = (s.strip().strip("\ufeff").strip() for s in raw.split("\n"))
    return [s for s in lines if s]


def to_24h(period: str | None, hour: int) -> int:
    """식 (8) — 오후 1–11시는 +12, 오전 12시는 0시, 표시가 없으면 그대로."""
    p = (period or "").lower()
    if p in ("오후", "pm") and hour < 12:
        return hour + 12
    if p in ("오전", "am") and hour == 12:
        return 0
    return hour


def stamp(day: str | None, hour: int, minute: int) -> datetime | None:
    """날짜 글(YYYY-MM-DD)과 24시간제 시각 → datetime (시간대 없는 지역 시각).

    날짜 머리줄이 아직 없거나, 2월 30일 · 25시처럼 달력에 없는 값이면 None.
    """
    if day is None:
        return None
    try:
        return datetime(*map(int, day.split("-")), hour, minute)
    except ValueError:
        return None


def direction(sender: str | None) -> str:
    """식 (9) — 보낸 쪽 이름이면 OUTBOUND, 이름이 비었으면 UNKNOWN."""
    if not sender:
        return "UNKNOWN"
    name = sender.strip().lower()
    return "OUTBOUND" if name in OUTBOUND_NAMES else "INBOUND"


def sha256_hex(text: str) -> str:
    """식 (10) σ — 원문 UTF-8 바이트의 SHA-256."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def seal(name: str | None, parts: list[str], at: datetime | None,
         day: str | None) -> Message:
    """만들던 메시지를 닫는다 — 줄을 이은 뒤에 방향과 해시를 정한다."""
    text = "\n".join(parts)
    return Message(name, direction(name), text, at,
                   None if at else day, sha256_hex(text))


# [region:kakao]
# ρ_D 날짜 머리줄: '--------------- 2026년 3월 2일 월요일 ---------------'
DATE_HEADER = re.compile(r"^-+\s*(20[0-9]{2})\s*년\s*([0-9]{1,2})\s*월"
                         r"\s*([0-9]{1,2})\s*일[^-]*-+$")
# ρ_M 메시지 줄: '[참여자] [오전/오후 h:mm] 메시지'
KAKAO_LINE = re.compile(r"^\[([^\]]+)\]\s*\[(오전|오후|AM|PM)?\s*"
                        r"([0-9]{1,2}):([0-9]{2})\]\s*(.+)$", re.IGNORECASE)


def parse_kakao(raw: str) -> list[Message]:
    """내보내기 텍스트 → 메시지 열 M (입력 줄 순서 그대로)."""
    drafts: list[Draft] = []
    day: str | None = None              # d: 마지막 날짜 머리줄
    for line in export_lines(raw):
        if m := DATE_HEADER.match(line):
            day = "{}-{:0>2}-{:0>2}".format(*m.groups())   # 요일은 무시
        elif m := KAKAO_LINE.match(line):
            name, period, hh, mm, text = m.groups()
            at = stamp(day, to_24h(period, int(hh)), int(mm))
            drafts.append((name.strip(), [text.strip()], at, day))
        elif drafts and day:
            drafts[-1][1].append(line)          # 여러 줄 메시지의 다음 줄
        else:
            drafts.append((None, [line], None, None))      # 형식 밖 줄
    return [seal(*draft) for draft in drafts]
# [end:kakao]


# ── 데모 (예시 · 합성 데이터) ───────────────────────────────────────────

def _t(day: int, hour: int, minute: int) -> datetime:
    return datetime(2026, 3, day, hour, minute)


def _c(k: int) -> datetime:
    """작성 시각 c(e) — 사건 다음 날 저녁에 k번째로 적었다고 둔다."""
    return datetime(2026, 3, 3, 21, k)


# 예시 사건 E1–E6: 이 데모를 위해 지어낸 글 — 실제 인물 · 장소 · 사건이 아니다.
DEMO_EVENTS = [
    Event("E1", "동료 A가 회의실에서 제 노트북을 가져갔습니다.",
          "동료 A가 회의실에서 노트북을 가져감",
          when=_t(2, 9, 10), location="회의실", actor="동료 A",
          action="노트북을 가져감", damage="보고서 작성 중단",
          evidence_ids=("ev-1",), created_at=_c(1)),
    Event("E2", "동료 A는 계속 연락을 피하다가 주차장에서 통화했습니다.",
          "동료 A가 주차장에서 통화함",
          when=_t(2, 9, 40), location="주차장", actor="동료 A",
          action="통화", created_at=_c(2)),
    Event("E3", "누군가 분명히 고의로 제 서랍을 열었습니다.",
          "서랍이 열려 있었고 서류 한 장이 보이지 않음",
          approximate=True, approx_text="그 주 중", location="사무실",
          action="서랍을 엶", damage="서류 1장 분실",
          evidence_ids=("ev-2",), created_at=_c(3)),
    Event("E4", "11시 반쯤 동료 B가 노트북을 돌려주었습니다.",
          "동료 B가 노트북을 돌려줌",
          when=_t(2, 11, 30), approximate=True, approx_text="11시 반쯤",
          location="사무실", actor="동료 B", action="노트북을 돌려줌",
          created_at=_c(4)),
    Event("E5", "제가 동료 A에게 카카오톡으로 확인 메시지를 보냈습니다.",
          "내가 동료 A에게 확인 메시지를 보냄",
          when=_t(2, 11, 30), location="카카오톡", actor="나",
          action="메시지를 보냄", evidence_ids=("ev-3",), created_at=_c(5)),
    Event("E6", "동료 A는 매번 모두에게 제 이야기를 했습니다.",
          "동료 A가 다른 사람들에게 내 이야기를 함",
          actor="동료 A", created_at=_c(6)),
]

# 예시 카카오톡 내보내기 — 지어낸 대화 (실제 대화 · 인물 아님)
DEMO_EXPORT = """\
--------------- 2026년 3월 2일 월요일 ---------------
[나] [오전 11:30] 노트북은 동료 B에게 돌려받았습니다.
[동료 A] [오전 11:58] 회의 때문에 잠깐 빌렸어요.
[동료 A] [오후 12:03] 말없이 가져가서 미안해요.
[me] [오후 12:10] 확인했습니다.
사진은 따로 보관해 둘게요.
--------------- 2026년 3월 3일 화요일 ---------------
[저] [오전 12:30] 자료는 내일 정리해서 보낼게요.
[동료 B] [PM 1:07] 정리되면 저에게도 보내 주세요.
"""


def _hm(t: datetime) -> str:
    return t.strftime("%m-%d %H:%M")


def _minutes(d: timedelta) -> int:
    return int(d.total_seconds() // 60)


def _owner(events: list[Event], i: int) -> str:
    """x의 위치 i가 어느 사건의 글인지 — case_text()와 같은 배치로 센다."""
    start = 0
    for ev in events:
        end = start + len(ev.raw) + 1 + len(ev.summary)
        if i < end:
            return ev.id
        start = end + 1                       # 사건 사이 줄바꿈 한 글자
    raise IndexError(i)


def show_checks(events: list[Event]) -> None:
    gaps = missing_info(events)
    x = case_text(events)
    risks = detect_risks(x)
    labels = {ev.id: [g.label for g in gaps if g.event_id == ev.id]
              for ev in events}
    clean = [i for i, ls in labels.items() if not ls]
    print("=== checks ===")
    print(f"빈 칸 G {len(gaps)}개 · 예시 사건 {len(events)}건(합성 데이터)"
          f" · 빈 칸 없음 {', '.join(clean) or '-'}")
    for i, ls in labels.items():
        if ls:
            print(f"  {i}  {' · '.join(ls)}")
    print(f"위험 표현 R {len(risks)}개 / K {len(RISK_PHRASES)}구절"
          f" · 첫 위치 i_k 순 · |x| = {len(x)}")
    for r in risks:
        print(f"  i={r.index:<3} {_owner(events, r.index)} {r.phrase}"
              f" → {r.suggestion}")


def show_timeline(events: list[Event]) -> None:
    order = timeline(events)
    found = check_consistency(events)
    timed = sorted((ev for ev in events if ev.when is not None),
                   key=lambda ev: ev.when)
    pairs = list(zip(timed, timed[1:]))
    print("=== timeline · conflicts ===")
    print(f"타임라인 L · 식 (5) κ = (t, α, c)"
          f" · 예시 사건 {len(events)}건(합성 데이터)")
    for ev in order:
        when = _hm(ev.when) if ev.when else "+∞ 시각없음"
        who = ev.actor or "(행위자 빈 칸)"
        where = ev.location or "(장소 빈 칸)"
        note = f" · ‘{ev.approx_text}’" if ev.approx_text else ""
        print(f"  {ev.id}  {when} α={ev.approximate:d}  {who} · {where}{note}")
    for a, b in zip(order, order[1:]):
        if a.when and a.when == b.when and a.created_at > b.created_at:
            print(f"  같은 시각: 정확(α=0) {a.id}가 먼저 쓴 대략 {b.id}보다 앞")
    print(f"모순 점검 C · 인접 쌍 {len(pairs)}개"
          f" · τ = {_minutes(OVERLAP_WINDOW)}분")
    by_id = {ev.id: ev for ev in events}
    for c in found:
        if c.kind == "LOCATION":
            a, b = (by_id[i] for i in c.event_ids)
            print(f"  LOCATION {a.id}–{b.id}  {a.actor}: {a.location} →"
                  f" {b.location}, {_minutes(c.gap)}분 ≤ τ")
        else:
            print(f"  ACTOR    {c.event_ids[0]}  {c.text}")
    ok = sum(b.when - a.when >= timedelta(0) for a, b in pairs)
    print(f"정렬 불변식 Δ_k ≥ 0: {ok}/{len(pairs)}쌍"
          " → ‘다음 < 현재’(SEQUENCE)는 켜질 수 없음")


def show_kakao(raw: str) -> None:
    msgs = parse_kakao(raw)
    lines = export_lines(raw)
    heads = sum(bool(DATE_HEADER.match(s)) for s in lines)
    clocks = [m.group(2, 3, 4) for s in lines if (m := KAKAO_LINE.match(s))]
    assert len(clocks) == len(msgs)       # 데모 입력은 모두 메시지 줄
    joined = [msg for msg in msgs if "\n" in msg.text]
    count = {d: sum(msg.direction == d for msg in msgs)
             for d in ("OUTBOUND", "INBOUND")}
    print("=== kakao ===")
    print(f"입력: 예시 내보내기 {len(lines)}줄 (합성 데이터 · 실제 대화 아님)")
    print(f"날짜 머리줄 {heads} · 메시지 {len(msgs)}건"
          f" · 여러 줄 메시지 {len(joined)}"
          f" · OUT {count['OUTBOUND']} / IN {count['INBOUND']}")
    for msg, (period, hh, mm) in zip(msgs, clocks):
        when = _hm(msg.at) if msg.at else f"{msg.day_text or '날짜 없음'}"
        clock = f"{period} {hh}:{mm}" if period else f"{hh}:{mm}"
        print(f"  {when} {msg.direction:<8} {msg.sha256[:8]}…"
              f" ← [{clock}] {msg.sender}")
    for msg in joined:
        print(f"여러 줄 원문 ({msg.sender}): "
              + msg.text.replace("\n", " ⏎ "))
    # 손실 없음 검사: 머리줄이 아닌 줄은 모두 정확히 한 메시지에 들어간다
    body = len(lines) - heads
    kept = sum(len(msg.text.split("\n")) for msg in msgs)
    lost = "빠진 줄 없음" if kept == body else f"차이 {body - kept}줄"
    untimed = sum(msg.at is None for msg in msgs)
    print(f"검사: 머리줄 밖 {body}줄 = 메시지 줄 합 {kept} ({lost})"
          f" · 시각 없음 {untimed}")


def main() -> None:
    print(LEGAL_NOTICE)
    show_checks(DEMO_EVENTS)
    show_timeline(DEMO_EVENTS)
    show_kakao(DEMO_EXPORT)


if __name__ == "__main__":
    main()
