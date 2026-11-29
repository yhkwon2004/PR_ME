"""FACTLINE 기록 · 증거 정리 웹앱(factline) — 시스템 구조도.

  factline-arch.svg / -arch-sm.svg  03 구조도: 평소(라이프 다이어리 · 기억 연동 · 증거 파일) → 사건 정리(자료 보드 · 셀프 기록 ⇄
                                    AI 질문 엔진) → 점검(타임라인 · 육하원칙 누락 · 위험 표현 · 모순 점검) → 출력(상담 준비 보고서 ·
                                    진술서 초안 · 참고 법령 · 판례 · '법률 자문이 아닙니다' 고지), 아래 띠는 앱 기반(Next.js · Prisma ·
                                    PostgreSQL · JWT 세션 · 민감 필드 암호화 · 감사 로그).

사실의 근거: github.com/yhkwon2004/FACTLINE의 2026-04-30 상태(커밋 b13602e) — README(다이어리 기록 · 외부 기록 연동 · AI 질문
엔진 · 분석과 보고서 · 보안과 개인정보 · 기술 스택), src/domain/services의 점검 규칙(육하원칙 누락 · 위험 표현 7개 · 같은 행위자가
1시간 안에 다른 장소 · 행위자 빈 칸), 그리고 화면 캡처(media/projects/factline/02 · 03 · 04 · 05.webp). 증거 원문은 AI로 보내지
않고 파일명 · 설명 · SHA-256 해시 · 연결 이벤트만 쓴다. Gmail · Outlook · SMS · 인스타그램은 동의 기반 커넥터 구조만 있으므로
점선 칸에 흐리게 둔다(실시간 연동처럼 그리지 않음). 순서 오류 점검은 정렬 뒤에 돌아 실제로는 걸리지 않으므로 그리지 않는다.
배포 · 사용자 수 · 모델 이름은 기록이 없어 그리지 않는다. 타임라인 그림은 모양을 나타내는 기호일 뿐 실제 값이 아니다.
글자: 넓은 그림 1100 px 폭에 보조 글 13.5 px 이상(916 px 화면에서 11.2 px), 휴대폰 그림 12.5 px 이상(338 px에서 11.7 px).
"""
import math
from matplotlib.patches import Circle, Polygon
from matplotlib.lines import Line2D
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
import kit
from kit import INK, INK2, MUTE, TINT

WHITE = '#FFFDF9'
SAGE, HONEY, BLUE, PLUM, STONE = (TINT[k] for k in ('sage', 'honey', 'blue', 'plum', 'stone'))
DASH = (0, (5, 3))
DIARY = ['일상 메모', '일정', '생활 사건', '불편/갈등']                     # NOTE · SCHEDULE · EVENT · ISSUE
CHANNELS = ['Gmail · Outlook', 'SMS · 인스타그램']                           # 동의 기반 커넥터(구조만)
CHECKS = [('육하원칙 누락', '여섯 칸 중 빈 칸'), ('위험 표현', '항상 · 고의로 등 7개'), ('모순 점검', '장소 충돌 · 관련자 누락')]
STACK = ['Next.js App Router · React · TypeScript · Zustand', 'Prisma · PostgreSQL', 'JWT HTTP-only 세션 · 민감 필드 암호화 · 감사 로그']


# ── 조각 ────────────────────────────────────────────────────────────────────────────────
def _ext(runs):
    asc = desc = 0
    for t, sz, wt, _ in runs:
        e = TextPath((0, 0), t, size=sz, prop=FontProperties(family='Pretendard', weight=kit.ic.WEIGHT[wt])).get_extents()
        asc, desc = max(asc, e.y1), max(desc, -e.y0)
    return asc, desc


def say_c(ax, x, cy, s, size=15, weight=600, color=INK, ha='center', z=6):
    """잉크 위아래 가운데가 cy인 한 줄"""
    a, d = _ext([(s, size, weight, None)])
    return kit.text(ax, x, cy + (a - d) / 2, s, size, weight, color, ha=ha, z=z)


def seg(ax, pts, color=INK2, lw=1.6, ls='-', z=4):
    xs, ys = zip(*pts)
    ax.add_line(Line2D(xs, ys, color=color, lw=lw * kit.PT, ls=ls, zorder=z, solid_capstyle='butt', dash_capstyle='butt'))


def head(ax, p0, p1, color=INK2, size=9, z=4.1):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy) or 1
    ux, uy = dx / L, dy / L
    bx, by = p1[0] - ux * size, p1[1] - uy * size
    ax.add_patch(Polygon([p1, (bx - uy * size * .45, by + ux * size * .45), (bx + uy * size * .45, by - ux * size * .45)],
                         closed=True, fc=color, ec='none', zorder=z))


def chip(ax, x, y, w, h, s, tint, size=13.5, weight=600, solid=False, color=INK, r=7):
    edge, bg, fill = tint
    kit.rbox(ax, x, y, w, h, r=r, fc=fill if solid else WHITE, ec=edge, lw=1.0, z=5)
    say_c(ax, x + w / 2, y + h / 2, s, size, weight, color, z=6)


def chip_w(s, size=13.5, weight=600, pad=10):
    return kit.width(s, size, weight) + 2 * pad


def row_chips(ax, cx, y, items, tint, size=13.5, h=30, pad=10, gap=6, solid=False):
    ws = [chip_w(s, size, 600, pad) for s in items]
    x = cx - (sum(ws) + gap * (len(items) - 1)) / 2
    for s, w in zip(items, ws):
        chip(ax, x, y, w, h, s, tint, size, solid=solid)
        x += w + gap


def no_mark(ax, cx, cy, rr=6.5, color=INK2, lw=1.3):
    """금지 표시 — 동그라미 + 빗금"""
    ax.add_patch(Circle((cx, cy), rr, fc='none', ec=color, lw=lw * kit.PT, zorder=6))
    k = rr * .7
    seg(ax, [(cx - k, cy - k), (cx + k, cy + k)], color=color, lw=lw, z=6)


def box(ax, x, y, w, h, rows, tint, solid=True, dashed=False, gap=None):
    """둥근 상자 + 가운데 줄들(잉크 기준). rows: (글, 크기, 굵기, 색)"""
    edge, bg, fill = tint
    kit.rbox(ax, x, y, w, h, r=8, fc=fill if solid else WHITE, ec=edge, lw=1.3, ls=DASH if dashed else '-', z=3)
    exts = [_ext([r]) for r in rows]
    gap = gap if gap is not None else 7
    tot = sum(a + d for a, d in exts) + gap * (len(rows) - 1)
    yy = y + (h - tot) / 2
    for (s, sz, wt, col), (a, d) in zip(rows, exts):
        kit.text(ax, x + w / 2, yy + a, s, sz, wt, col, ha='center')
        yy += a + d + gap


def mod(ax, x, y, w, h, title, tint, sub=None, size=17, sub_size=13.5, inline=False):
    kit.module(ax, x, y, w, h, title, tint, size=size)
    if sub:
        if inline:
            kit.text(ax, x + 18 + kit.width(title, size, 700) + 10, y + 14 + size, sub, sub_size, 500, MUTE)
        else:
            kit.text(ax, x + 18, y + 14 + size + sub_size + 9, sub, sub_size, 500, MUTE)


def blocks_glyph(ax, x0, x1, ybase, color=BLUE[0]):
    """타임라인 기호 — 시간축 위에 시간순으로 놓인 행위 단위 블록. 값이 아닌 모양"""
    seg(ax, [(x0, ybase), (x1, ybase)], color=color, lw=1.4, z=5)
    head(ax, (x0, ybase), (x1 + 1, ybase), color=color, size=7, z=5.1)
    n, bw, bh = 4, 24, 11
    for i in range(n):
        bx = x0 + 6 + i * (x1 - x0 - 20 - bw) / (n - 1)
        by = ybase - 12 - (i % 2) * 15 - bh
        kit.rbox(ax, bx, by, bw, bh, r=3, fc=WHITE if i < n - 1 else HONEY[0], ec=color if i < n - 1 else HONEY[0], lw=1.0, z=5)
        seg(ax, [(bx + 4, by + bh), (bx + 4, ybase)], color=color, lw=.9, ls=(0, (2, 2)), z=5)


# ── 1. 시스템 구조(넓은 그림) ─────────────────────────────────────────────────────────────
def arch():
    W, H = 1100, 546
    fig, ax = kit.canvas(W, H)
    ms, ss = 15, 13.5
    top, bot = 16, 454
    L1, L2, L3, L4 = (16, 214), (342, 232), (624, 190), (890, 194)
    mod(ax, *L1[:1], top, L1[1], bot - top, '평소', 'sage', sub='다이어리처럼 기록')
    mod(ax, L2[0], top, L2[1], bot - top, '사건 정리', 'honey', sub='문제가 생기면')
    mod(ax, L3[0], top, L3[1], bot - top, '점검', 'blue', sub='규칙 기반')
    mod(ax, L4[0], top, L4[1], bot - top, '출력', 'plum', sub='상담 준비용')

    def inner(L, pad=14):
        return L[0] + pad, L[1] - 2 * pad

    # ① 평소
    x1, w1 = inner(L1)
    kit.rbox(ax, x1, 88, w1, 110, r=8, fc=WHITE, ec=SAGE[0], lw=1.3, z=3)
    say_c(ax, x1 + w1 / 2, 110, '라이프 다이어리', ms, 700)
    row_chips(ax, x1 + w1 / 2, 124, DIARY[:2], SAGE, size=ss, h=30, pad=11, solid=True)
    row_chips(ax, x1 + w1 / 2, 160, DIARY[2:], SAGE, size=ss, h=30, pad=11, solid=True)
    kit.rbox(ax, x1, 208, w1, 170, r=8, fc=WHITE, ec=SAGE[0], lw=1.3, z=3)
    say_c(ax, x1 + w1 / 2, 230, '기억 연동', ms, 700)
    kw = chip_w('카카오톡 내보내기', ms, 600, 12)
    chip(ax, x1 + (w1 - kw) / 2, 246, kw, 32, '카카오톡 내보내기', SAGE, size=ms, solid=True)
    kit.rbox(ax, x1 + 12, 290, w1 - 24, 76, r=6, fc='none', ec=SAGE[0], lw=1.0, ls=(0, (3, 3)), z=4)
    say_c(ax, x1 + w1 / 2, 308, '동의 기반 커넥터', ss, 600, INK2)
    for i, s in enumerate(CHANNELS):
        say_c(ax, x1 + w1 / 2, 330 + i * 19, s, ss, 500, MUTE)
    ev = (x1, 388, w1, 54)
    kit.rbox(ax, *ev, r=8, fc=WHITE, ec=SAGE[0], lw=1.3, z=3)
    say_c(ax, x1 + w1 / 2, 405, '증거 파일', ms, 700)
    tw = kit.width('원문은 AI로 보내지 않음', ss, 500)
    gx = x1 + (w1 - (16 + 6 + tw)) / 2
    no_mark(ax, gx + 8, 427, rr=6.5, color=INK2)
    say_c(ax, gx + 22, 427, '원문은 AI로 보내지 않음', ss, 500, INK2, ha='left')

    # ② 사건 정리
    x2, w2 = inner(L2)
    box(ax, x2, 88, w2, 62, [('자료 보드', ms, 700, INK), ('AI 연관성순 · 날짜순', ss, 500, INK2)], HONEY, solid=False)
    kit.arrow(ax, [(x2 + w2 / 2, 150), (x2 + w2 / 2, 176)])
    box(ax, x2, 176, w2, 62, [('셀프 기록', ms, 700, INK), ('원문 보존 · 행위 단위 분리', ss, 500, INK2)], HONEY)
    ai = (x2, 306, w2, 134)
    kit.rbox(ax, *ai, r=8, fc=HONEY[2], ec=HONEY[0], lw=1.3, z=3)
    say_c(ax, x2 + w2 / 2, 327, 'AI 질문 엔진', ms, 700)
    say_c(ax, x2 + w2 / 2, 349, '판단 없이 사실만 정리', ss, 500, INK2)
    seg(ax, [(x2 + 14, 364), (x2 + w2 - 14, 364)], color=HONEY[0], lw=.9, z=4)
    say_c(ax, x2 + w2 / 2, 381, 'IAIService', ss, 600, MUTE)
    say_c(ax, x2 + w2 / 2, 401, 'Mock AI · Vercel AI SDK', ss, 500, INK)
    say_c(ax, x2 + w2 / 2, 420, '로컬 OpenAI 호환 LLM', ss, 500, INK)
    # 셀프 기록 ⇄ AI 질문 엔진
    dx_, ux_ = x2 + w2 / 2 - 14, x2 + w2 / 2 + 14
    kit.arrow(ax, [(dx_, 238), (dx_, 306)], color=HONEY[0])
    kit.arrow(ax, [(ux_, 306), (ux_, 238)], color=HONEY[0])
    for i, s in enumerate(('사용자가 준', '사실만')):
        say_c(ax, dx_ - 10, 262 + i * 20, s, ss, 600, INK2, ha='right')
    for i, s in enumerate(('부족한 정보', '질문')):
        say_c(ax, ux_ + 10, 262 + i * 20, s, ss, 600, INK2, ha='left')

    # ③ 점검
    x3, w3 = inner(L3)
    kit.rbox(ax, x3, 88, w3, 150, r=8, fc=BLUE[2], ec=BLUE[0], lw=1.3, z=3)
    say_c(ax, x3 + w3 / 2, 110, '타임라인', ms, 700)
    say_c(ax, x3 + w3 / 2, 132, '행위 단위 블록 · 시간순', ss, 500, INK2)
    blocks_glyph(ax, x3 + 16, x3 + w3 - 16, 214)
    kit.arrow(ax, [(x3 + w3 / 2, 238), (x3 + w3 / 2, 262)])
    for i, (a, b) in enumerate(CHECKS):
        box(ax, x3, 262 + i * 60, w3, 52, [(a, ms, 700, INK), (b, ss, 500, INK2)], BLUE, solid=False)

    # ④ 출력
    x4, w4 = inner(L4)
    box(ax, x4, 88, w4, 64, [('참고 법령 · 판례', ms, 700, INK), ('국가법령정보 Open API', ss, 500, INK2)], PLUM, solid=False, dashed=True)
    rx = x4 + 26
    kit.arrow(ax, [(rx, 152), (rx, 262)], color=PLUM[0], ls=(0, (4, 3)))
    say_c(ax, rx + 12, 207, '참고자료로만', ss, 600, PLUM[0], ha='left')
    box(ax, x4, 262, w4, 48, [('상담 준비 보고서', ms, 700, INK)], PLUM)
    box(ax, x4, 320, w4, 48, [('진술서 초안', ms, 700, INK)], PLUM)
    kit.rbox(ax, x4, 384, w4, 56, r=8, fc=INK, ec='none', lw=0, z=3)
    say_c(ax, x4 + w4 / 2, 402, '‘본 자료는', ss, 600, WHITE)
    say_c(ax, x4 + w4 / 2, 422, '법률 자문이 아닙니다’', ss, 600, WHITE)

    # 모듈 사이 흐름
    def mid(a, b):
        return (a[0] + a[1] + b[0]) / 2
    kit.arrow(ax, [(L1[0] + L1[1], 119), (x2, 119)])
    say_c(ax, mid(L1, L2), 104, '검색 · 선택', ss, 600, INK2)
    kit.arrow(ax, [(ev[0] + ev[2], 415), (x2, 415)])
    say_c(ax, mid(L1, L2), 358, '증거 메타데이터만', ss, 700, INK)
    say_c(ax, mid(L1, L2), 379, '파일명 · 설명 ·', ss, 500, MUTE)
    say_c(ax, mid(L1, L2), 397, 'SHA-256 해시', ss, 500, MUTE)
    kit.arrow(ax, [(x2 + w2, 207), (x3, 207)])
    kit.arrow(ax, [(L3[0] + L3[1], 315), (L4[0], 315)])
    say_c(ax, mid(L3, L4), 280, '실제 기록과', ss, 600, INK2)
    say_c(ax, mid(L3, L4), 299, '증거만', ss, 600, INK2)

    # 아래 띠 — 앱 기반
    by0, by1 = bot + 14, H - 16
    kit.rbox(ax, 16, by0, W - 32, by1 - by0, r=14, fc=STONE[1], ec=STONE[0], lw=1.4, ls=DASH, z=1)
    cy = (by0 + by1) / 2
    x = 36 + say_c(ax, 36, cy, '앱 기반', 16, 700, INK, ha='left') + 18
    ws = [kit.width(s, 14, 600) + 24 for s in STACK]
    gap = (W - 36 - x - sum(ws)) / (len(STACK) - 1)
    for s, w in zip(STACK, ws):
        chip(ax, x, cy - 17, w, 34, s, STONE, size=14, solid=True)
        x += w + gap
    return fig


# ── 1-sm. 시스템 구조(휴대폰 세로) ────────────────────────────────────────────────────────
def arch_sm():
    W, H = 360, 668
    fig, ax = kit.canvas(W, H)
    ms, ss, ts = 14, 12.5, 16
    MX, MW = 12, 336
    IX, IW = MX + 12, MW - 24
    G = 22
    ax_x = IX + 12

    def m(x, y, w, h, title, tint, sub=None):
        kit.module(ax, x, y, w, h, title, tint, size=ts)
        if sub:
            kit.text(ax, x + 18 + kit.width(title, ts, 700) + 10, y + 14 + ts, sub, ss, 500, MUTE)
        return y + h

    def link(y0, y1, label, x=ax_x):
        kit.arrow(ax, [(x, y0), (x, y1)], head=8)
        say_c(ax, x + 12, (y0 + y1) / 2, label, 13, 600, INK2, ha='left')

    # 평소
    y1 = 8
    b1 = m(MX, y1, MW, 158, '평소', 'sage', sub='다이어리처럼 기록')
    dw = 160
    box(ax, IX, y1 + 40, dw, 68, [('라이프 다이어리', ms, 700, INK), ('일상 메모 · 일정', ss, 500, INK2), ('생활 사건 · 불편/갈등', ss, 500, INK2)],
        SAGE, solid=False, gap=6)
    box(ax, IX + dw + 8, y1 + 40, IW - dw - 8, 68, [('기억 연동', ms, 700, INK), ('카카오톡 내보내기', ss, 600, INK),
                                                   ('+ 동의 기반 커넥터', ss, 500, MUTE)], SAGE, solid=False, gap=6)
    ev = (IX, y1 + 114, IW, 34)
    kit.rbox(ax, *ev, r=8, fc=WHITE, ec=SAGE[0], lw=1.2, z=3)
    tw1 = kit.width('증거 파일', ms, 700)
    tw2 = kit.width('원문은 AI로 보내지 않음', ss, 500)
    gx = IX + (IW - (tw1 + 14 + 15 + 5 + tw2)) / 2
    say_c(ax, gx, ev[1] + 17, '증거 파일', ms, 700, INK, ha='left')
    no_mark(ax, gx + tw1 + 14 + 7, ev[1] + 17, rr=6, color=INK2, lw=1.2)
    say_c(ax, gx + tw1 + 14 + 15 + 5, ev[1] + 17, '원문은 AI로 보내지 않음', ss, 500, INK2, ha='left')

    # 사건 정리
    y2 = b1 + G
    kit.arrow(ax, [(ax_x, b1), (ax_x, y2)], head=8)
    say_c(ax, ax_x + 12, (b1 + y2) / 2, '검색 · 선택', 13, 600, INK2, ha='left')
    hx = IX + IW - 60
    kit.arrow(ax, [(hx, b1), (hx, y2)], head=8)
    say_c(ax, hx - 12, (b1 + y2) / 2, '증거 메타데이터만', 13, 600, INK2, ha='right')
    b2 = m(MX, y2, MW, 176, '사건 정리', 'honey', sub='문제가 생기면')
    bw = kit.width('AI 연관성순 · 날짜순', ss, 500) + 18
    box(ax, IX, y2 + 40, bw, 50, [('자료 보드', ms, 700, INK), ('AI 연관성순 · 날짜순', ss, 500, INK2)], HONEY, solid=False)
    kit.arrow(ax, [(IX + bw, y2 + 65), (IX + bw + 18, y2 + 65)], head=7)
    sb = (IX + bw + 18, y2 + 40, IW - bw - 18, 50)
    box(ax, *sb, [('셀프 기록', ms, 700, INK), ('원문 보존 · 행위 단위 분리', ss, 500, INK2)], HONEY)
    ai = (IX, y2 + 118, IW, 48)
    box(ax, *ai, [('AI 질문 엔진 · 판단 없이 사실만', ms, 700, INK), ('Mock AI · Vercel AI SDK · 로컬 LLM', ss, 500, INK2)], HONEY)
    cx_ = sb[0] + sb[2] / 2
    kit.arrow(ax, [(cx_ - 12, y2 + 90), (cx_ - 12, y2 + 118)], color=HONEY[0], head=7)
    kit.arrow(ax, [(cx_ + 12, y2 + 118), (cx_ + 12, y2 + 90)], color=HONEY[0], head=7)
    say_c(ax, cx_ - 22, y2 + 104, '사용자가 준 사실만', ss, 600, INK2, ha='right')
    say_c(ax, cx_ + 22, y2 + 104, '질문', ss, 600, INK2, ha='left')

    # 점검 | 출력 — 나란히
    y3 = b2 + G
    cw = (MW - 14) / 2
    C1, C2 = MX, MX + cw + 14
    kit.arrow(ax, [(ax_x, b2), (ax_x, y3)], head=8)
    b3 = m(C1, y3, cw, 188, '점검', 'blue', sub='규칙 기반')
    m(C2, y3, cw, 188, '출력', 'plum', sub='실제 기록 · 증거만')
    ix3, iw3 = C1 + 12, cw - 24
    items3 = ['타임라인'] + [a for a, _ in CHECKS]
    for i, s in enumerate(items3):
        tint = (BLUE[0], BLUE[2], BLUE[2]) if i == 0 else (BLUE[0], WHITE, WHITE)
        chip(ax, ix3, y3 + 40 + i * 36, iw3, 30, s, tint, size=ms, solid=True, r=6)
    ix4, iw4 = C2 + 12, cw - 24
    chip(ax, ix4, y3 + 40, iw4, 30, '상담 준비 보고서', (PLUM[0], PLUM[2], PLUM[2]), size=ms, solid=True, r=6)
    chip(ax, ix4, y3 + 76, iw4, 30, '진술서 초안', (PLUM[0], PLUM[2], PLUM[2]), size=ms, solid=True, r=6)
    kit.rbox(ax, ix4, y3 + 112, iw4, 30, r=6, fc=WHITE, ec=PLUM[0], lw=1.0, ls=(0, (3, 3)), z=5)
    say_c(ax, ix4 + iw4 / 2, y3 + 127, '참고 법령 · 판례', ms, 600, INK)
    kit.rbox(ax, ix4, y3 + 148, iw4, 30, r=6, fc=INK, ec='none', lw=0, z=5)
    say_c(ax, ix4 + iw4 / 2, y3 + 163, '법률 자문 아님 고지', ss, 600, WHITE)
    kit.arrow(ax, [(C1 + cw, y3 + 109), (C2, y3 + 109)], head=7)

    # 앱 기반
    y5 = b3 + 10
    kit.rbox(ax, MX, y5, MW, H - 8 - y5, r=14, fc=STONE[1], ec=STONE[0], lw=1.3, ls=DASH, z=1)
    say_c(ax, IX + 2, y5 + 20, '앱 기반', 15, 700, INK, ha='left')
    say_c(ax, IX + 2, y5 + 40, 'Next.js App Router · React · TypeScript · Zustand', ss, 500, INK2, ha='left')
    say_c(ax, IX + 2, y5 + 58, 'Prisma · PostgreSQL · JWT 세션 · 민감 필드 암호화', ss, 500, INK2, ha='left')
    return fig


def build():
    kit.save(arch(), 'factline-arch.svg')
    kit.save(arch_sm(), 'factline-arch-sm.svg')


if __name__ == '__main__':
    kit.start()
    build()
