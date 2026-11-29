"""비전문가용 증거정리 리걸 AI 플랫폼(legal-ai-platform) — 시스템 구조도.

  legal-ai-platform-arch.svg / -arch-sm.svg  03 구조도: 입력(사건 정보 · 흩어진 디지털 증거) → AI 구조화 엔진(육하원칙 구조화 ·
                                             누락 확인) → 사실 파일(사건 개요 · 관련 인물 · 증거 목록 · 시간 순서 · 관련 법령)
                                             + 법령 데이터베이스 → 정리 결과(증거 타임라인 · 사실 연결 네트워크 · 핵심 쟁점),
                                             아래 띠에 '하지 않는 일'(법률 자문 · 사건 결과 예측 · 자동화된 법적 판단).

사실의 근거: 출품 포스터(media/projects/legal-ai-platform/02.webp — 사실 파일 다섯 칸, AI 구조화 엔진 · 증거 타임라인 ·
사실 연결 네트워크 · 법령 데이터베이스, 'AI 기반 자동 분류 및 구조화'), 발표 슬라이드(03.webp — 스토킹 · 명예훼손 · 사기,
카카오톡 · SNS DM · 이메일), Notion 기획 페이지(육하원칙 구조화, 빠진 개요 · 연결 정보 확인, 입력된 데이터만으로 정리 ·
AI 환각 개입 최소화, 법률 자문 · 사건 결과 예측 · 자동화된 법적 판단은 하지 않음), 원광대 보도(핵심 쟁점 · 법률 상담 준비).
기획 기록이므로 화면 · 모델 · DB 엔진 · API 이름은 그리지 않는다. 육하원칙 여섯 칸(누가 · 언제 · 어디서 · 무엇을 · 어떻게 · 왜)은
낱말 뜻 그대로다. 타임라인 · 네트워크 그림은 모양을 나타내는 기호일 뿐 실제 사건 값이 아니다(포스터의 날짜도 쓰지 않음).
글자: 넓은 그림 1100 px 폭에 보조 글 13.5 px 이상(916 px 화면에서 11.2 px), 휴대폰 그림 12.5 px 이상(338 px에서 11.7 px).
"""
import math
from matplotlib.patches import Circle, Ellipse, Rectangle
from matplotlib.lines import Line2D
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
import kit
from kit import INK, INK2, MUTE, TINT

WHITE = '#FFFDF9'
SAGE, HONEY, BLUE, PLUM, STONE = (TINT[k] for k in ('sage', 'honey', 'blue', 'plum', 'stone'))
DASH = (0, (5, 3))
WH = ['누가', '언제', '어디서', '무엇을', '어떻게', '왜']           # 육하원칙 — 낱말 뜻
FILE = ['사건 개요', '관련 인물', '증거 목록', '시간 순서', '관련 법령']  # 포스터의 사실 파일 다섯 칸
NOT = ['법률 자문', '사건 결과 예측', '자동화된 법적 판단']          # Notion '의의와 유의점'


# ── 조각 ────────────────────────────────────────────────────────────────────────────────
def _ext(runs):
    asc = desc = 0
    for t, sz, wt, _ in runs:
        e = TextPath((0, 0), t, size=sz, prop=FontProperties(family='Pretendard', weight=kit.ic.WEIGHT[wt])).get_extents()
        asc, desc = max(asc, e.y1), max(desc, -e.y0)
    return asc, desc


def base(runs, cy):
    """한 줄 글(runs)의 잉크 위아래 가운데가 cy에 오는 글 아랫줄(baseline) y"""
    a, d = _ext(runs)
    return cy + (a - d) / 2


def say_c(ax, x, cy, s, size=15, weight=600, color=INK, ha='center', z=6):
    """잉크 가운데가 cy인 한 줄"""
    return kit.text(ax, x, base([(s, size, weight, None)], cy), s, size, weight, color, ha=ha, z=z)


def seg(ax, pts, color=INK2, lw=1.6, ls='-', z=4):
    xs, ys = zip(*pts)
    ax.add_line(Line2D(xs, ys, color=color, lw=lw * kit.PT, ls=ls, zorder=z, solid_capstyle='butt', dash_capstyle='butt'))


def head(ax, p0, p1, color=INK2, size=9, z=4.1):
    from matplotlib.patches import Polygon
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


def no_mark(ax, cx, cy, rr=6.5, color=STONE[0], lw=1.3):
    """금지 표시 — 동그라미 + 빗금"""
    ax.add_patch(Circle((cx, cy), rr, fc='none', ec=color, lw=lw * kit.PT, zorder=6))
    k = rr * .7
    seg(ax, [(cx - k, cy - k), (cx + k, cy + k)], color=color, lw=lw, z=6)


def no_chip(ax, x, y, s, size=14, h=32, pad=10, mark=True):
    """'하지 않는 일' 칩 — 가는 테두리(+ 앞에 금지 표시)"""
    tw = kit.width(s, size, 600)
    icon = 21 if mark else 0
    w = pad + icon + tw + pad
    kit.rbox(ax, x, y, w, h, r=h / 2, fc=WHITE, ec=STONE[0], lw=1.0, z=5)
    if mark:
        no_mark(ax, x + pad + 7, y + h / 2)
    say_c(ax, x + pad + icon, y + h / 2, s, size, 600, INK, ha='left')
    return w


def cylinder(ax, cx, cy, w=16, h=20, color=PLUM[0], fill=PLUM[1]):
    """데이터베이스 기호"""
    e = h * .26
    ax.add_patch(Rectangle((cx - w / 2, cy - h / 2 + e / 2), w, h - e, fc=fill, ec='none', zorder=6))
    seg(ax, [(cx - w / 2, cy - h / 2 + e / 2), (cx - w / 2, cy + h / 2 - e / 2)], color=color, lw=1.2, z=6.2)
    seg(ax, [(cx + w / 2, cy - h / 2 + e / 2), (cx + w / 2, cy + h / 2 - e / 2)], color=color, lw=1.2, z=6.2)
    ax.add_patch(Ellipse((cx, cy + h / 2 - e / 2), w, e, fc=fill, ec=color, lw=1.2 * kit.PT, zorder=6.1))
    ax.add_patch(Ellipse((cx, cy - h / 2 + e / 2), w, e, fc=fill, ec=color, lw=1.2 * kit.PT, zorder=6.3))
    ax.add_patch(Ellipse((cx, cy), w, e, fc='none', ec=color, lw=1.0 * kit.PT, zorder=6.2, alpha=.7))


def timeline_glyph(ax, x0, x1, y, n=4, r=5, color=SAGE[0]):
    """증거 타임라인 기호 — 가로선 위 점(마지막 점 강조). 값이 아닌 모양"""
    seg(ax, [(x0, y), (x1, y)], color=color, lw=1.4, z=5)
    for i in range(n):
        x = x0 + 10 + i * (x1 - x0 - 20) / (n - 1)
        last = i == n - 1
        ax.add_patch(Circle((x, y), r + (1 if last else 0), fc=HONEY[0] if last else WHITE, ec=HONEY[0] if last else color,
                            lw=1.4 * kit.PT, zorder=5.5))
        seg(ax, [(x, y + r + 4), (x, y + r + 9)], color=color, lw=1.0, z=5)


def network_glyph(ax, cx, cy, sx=1.0, sy=1.0, color=SAGE[0]):
    """사실 연결 네트워크 기호 — 점과 선. 값이 아닌 모양"""
    P = [(-52, -10), (-22, -26), (8, -6), (40, -24), (52, 12), (16, 24), (-30, 20)]
    P = [(cx + px * sx, cy + py * sy) for px, py in P]
    E = [(0, 1), (1, 2), (2, 3), (3, 4), (2, 5), (4, 5), (5, 6), (6, 0), (6, 2), (1, 3)]
    for a, b in E:
        seg(ax, [P[a], P[b]], color=color, lw=1.0, z=5)
    for i, (px, py) in enumerate(P):
        hi = i == 4
        ax.add_patch(Circle((px, py), 5.2 if hi else 4.4, fc=HONEY[0] if hi else color, ec=WHITE, lw=1.0 * kit.PT, zorder=5.5))


def mod(ax, x, y, w, h, title, tint, sub=None, size=17, sub_size=13.5, inline=False):
    """kit.module + 이름 아래(또는 옆) 작은 글"""
    kit.module(ax, x, y, w, h, title, tint, size=size)
    if sub:
        if inline:
            kit.text(ax, x + 18 + kit.width(title, size, 700) + 10, y + 14 + size, sub, sub_size, 500, MUTE)
        else:
            kit.text(ax, x + 18, y + 14 + size + sub_size + 9, sub, sub_size, 500, MUTE)


# ── 1. 시스템 구조(넓은 그림) ─────────────────────────────────────────────────────────────
def arch():
    W, H = 1100, 528
    fig, ax = kit.canvas(W, H)
    ms, ss = 15, 13.5
    top, bot = 16, 432
    M1, M2, M3, M4 = (16, 186), (330, 212), (602, 218), (894, 190)   # (x, w)
    flow = 178                         # 모듈 사이 앞으로 가는 화살표 높이
    back = 372                         # 누락 확인 → 사건 정보 입력 되돌림 높이
    row2 = (332, 412)                  # 아래 줄 상자 위 · 아래

    mod(ax, M1[0], top, M1[1], bot - top, '입력', 'stone', sub='스토킹 · 명예훼손 · 사기')
    mod(ax, M2[0], top, M2[1], bot - top, 'AI 구조화 엔진', 'honey', sub='AI 기반 자동 분류 · 구조화')
    mod(ax, M3[0], top, M3[1], bot - top, '사실 파일', 'blue', sub='사건 하나를 다섯 칸으로')
    mod(ax, M4[0], top, M4[1], bot - top, '정리 결과', 'sage', sub='법률 상담 준비')

    # ① 입력
    x1, w1 = M1[0] + 14, M1[1] - 28
    kit.rbox(ax, x1, 88, w1, 214, r=8, fc=WHITE, ec=STONE[0], lw=1.3, z=3)
    say_c(ax, x1 + w1 / 2, 112, '흩어진 디지털 증거', ms, 700)
    # 흩어져 있다는 느낌 — 칩을 엇갈리게
    for s, cx, y in (('카카오톡', x1 + 58, 136), ('SNS DM', x1 + w1 - 58, 186), ('이메일', x1 + 66, 236)):
        w = chip_w(s, ms)
        chip(ax, cx - w / 2, y, w, 32, s, STONE, size=ms)
    kit.block(ax, x1, row2[0], w1, row2[1] - row2[0], ['사건 정보 입력', ('사용자가 기억하는 사건', ss, 500, INK2)], 'stone')

    # ② AI 구조화 엔진
    x2, w2 = M2[0] + 14, M2[1] - 28
    kit.rbox(ax, x2, 88, w2, 214, r=8, fc=HONEY[2], ec=HONEY[0], lw=1.3, z=3)
    say_c(ax, x2 + w2 / 2, 112, '육하원칙 구조화', ms, 700)
    say_c(ax, x2 + w2 / 2, 136, '사건의 핵심 내용을 항목으로', ss, 500, INK2)
    for i in range(3):
        row_chips(ax, x2 + w2 / 2, 158 + i * 44, WH[2 * i:2 * i + 2], HONEY, size=ms, h=32, pad=13, gap=8)
    kit.arrow(ax, [(x2 + w2 / 2, 302), (x2 + w2 / 2, row2[0])])
    kit.block(ax, x2, row2[0], w2, row2[1] - row2[0], ['누락 확인', ('빠진 개요 · 연결 정보', ss, 500, INK2)], 'honey', solid=False)

    # ③ 사실 파일 — 폴더 카드 + 다섯 칸, 아래 법령 데이터베이스
    x3, w3 = M3[0] + 14, M3[1] - 28
    kit.rbox(ax, x3, 86, 78, 24, r=6, fc=BLUE[2], ec=BLUE[0], lw=1.3, z=2.9)          # 폴더 탭
    card_top, rh, rg = 100, 30, 6
    card_bot = card_top + 14 + 5 * rh + 4 * rg + 14
    kit.rbox(ax, x3, card_top, w3, card_bot - card_top, r=10, fc=BLUE[2], ec=BLUE[0], lw=1.3, z=3)
    rows = []
    for i, s in enumerate(FILE):
        ry = card_top + 14 + i * (rh + rg)
        law = s == '관련 법령'
        edge, fill = (PLUM[0], PLUM[1]) if law else (BLUE[0], WHITE)
        kit.rbox(ax, x3 + 12, ry, w3 - 24, rh, r=6, fc=fill, ec=edge, lw=1.0, z=4)
        ax.add_patch(Circle((x3 + 28, ry + rh / 2), 4, fc=edge, ec='none', zorder=5))
        say_c(ax, x3 + 42, ry + rh / 2, s, ms, 600, INK, ha='left')
        rows.append((x3 + 12, ry, w3 - 24, rh))
    lx, ly, lw_, lh = rows[-1]
    dby = row2[0] + 22
    seg(ax, [(lx + lw_ / 2, ly + lh), (lx + lw_ / 2, dby)], color=PLUM[0], lw=1.4, z=3.5)
    dbh = row2[1] - dby
    kit.rbox(ax, x3, dby, w3, dbh, r=8, fc=PLUM[2], ec=PLUM[0], lw=1.3, z=3)
    tw = kit.width('법령 데이터베이스', ms, 600)
    gx = x3 + (w3 - (16 + 10 + tw)) / 2
    cylinder(ax, gx + 8, dby + dbh / 2)
    say_c(ax, gx + 26, dby + dbh / 2, '법령 데이터베이스', ms, 600, INK, ha='left')

    # ④ 정리 결과
    x4, w4 = M4[0] + 14, M4[1] - 28
    kit.rbox(ax, x4, 88, w4, 96, r=8, fc=WHITE, ec=SAGE[0], lw=1.3, z=3)
    say_c(ax, x4 + w4 / 2, 112, '증거 타임라인', ms, 700)
    timeline_glyph(ax, x4 + 16, x4 + w4 - 16, 148)
    kit.rbox(ax, x4, 194, w4, 108, r=8, fc=WHITE, ec=SAGE[0], lw=1.3, z=3)
    say_c(ax, x4 + w4 / 2, 218, '사실 연결 네트워크', ms, 700)
    network_glyph(ax, x4 + w4 / 2, 264, sx=.95, sy=.95)
    kit.block(ax, x4, row2[0], w4, row2[1] - row2[0], [('핵심 쟁점', ms, 700, INK), ('상담 준비 자료', ss, 500, INK2)], 'sage')

    # 모듈 사이 흐름
    def gap_label(a, b, rows_, y_top):
        cx = (a[0] + a[1] + b[0]) / 2
        for i, (s, sz, wt, col) in enumerate(rows_):
            kit.text(ax, cx, y_top + i * (sz + 5), s, sz, wt, col, ha='center')
    kit.arrow(ax, [(M1[0] + M1[1], flow), (M2[0], flow)])
    gap_label(M1, M2, [('입력된 데이터만', ms, 700, INK)], flow - 13)
    gap_label(M1, M2, [('환각 개입 최소화', ss, 500, MUTE)], flow + 26)
    kit.arrow(ax, [(M2[0] + M2[1], flow), (M3[0], flow)])
    gap_label(M2, M3, [('항목화', ss, 600, INK2)], flow - 13)
    kit.arrow(ax, [(M3[0] + M3[1], flow), (M4[0], flow)])
    gap_label(M3, M4, [('시간순 ·', ss, 600, INK2), ('사실 연결', ss, 600, INK2)], flow - 32)
    # 누락 확인 → 사건 정보 입력(점선)
    seg(ax, [(x2, back), (x1 + w1 + 9, back)], color=HONEY[0], lw=1.5, ls=DASH)
    head(ax, (x2, back), (x1 + w1, back), color=HONEY[0])
    gap_label(M1, M2, [('다시 확인', ss, 600, HONEY[0])], back + 24)

    # 아래 띠 — 하지 않는 일
    by0, by1 = bot + 16, H - 16
    kit.rbox(ax, 16, by0, W - 32, by1 - by0, r=14, fc=STONE[1], ec=STONE[0], lw=1.4, ls=DASH, z=1)
    cy = (by0 + by1) / 2
    x = 36 + say_c(ax, 36, cy, '하지 않는 일', 16, 700, INK, ha='left') + 18
    for s in NOT:
        x += no_chip(ax, x, cy - 17, s, size=ms, h=34) + 10
    tw = say_c(ax, W - 36, cy, '법률 판단이 아닌 정보 정리 지원', ms, 700, INK, ha='right')
    say_c(ax, W - 36 - tw - 12, cy, '목표', ss, 600, MUTE, ha='right')
    return fig


# ── 1-sm. 시스템 구조(휴대폰 세로) ────────────────────────────────────────────────────────
def arch_sm():
    W, H = 360, 672
    fig, ax = kit.canvas(W, H)
    ms, ss, ts = 14, 12.5, 16
    MX, MW = 12, 322                       # 모듈 왼쪽 · 폭(오른쪽 334 ~ 348은 되돌림 선 자리)
    IX, IW = MX + 12, MW - 24
    lane = 347
    G = 24                                 # 모듈 사이(화살표 자리)
    ax_x = IX + 12                         # 모듈 사이 화살표 x

    def m(y, h, title, tint, sub=None):
        kit.module(ax, MX, y, MW, h, title, tint, size=ts)
        if sub:
            kit.text(ax, MX + 18 + kit.width(title, ts, 700) + 10, y + 14 + ts, sub, ss, 500, MUTE)
        return y + h

    def link(y0, y1, label, sub=None):
        kit.arrow(ax, [(ax_x, y0), (ax_x, y1)], head=8)
        w = say_c(ax, ax_x + 12, (y0 + y1) / 2, label, 13, 700 if sub else 600, INK if sub else INK2, ha='left')
        if sub:
            say_c(ax, ax_x + 12 + w + 7, (y0 + y1) / 2, sub, ss, 500, MUTE, ha='left')

    # 입력
    y = 8
    b1 = m(y, 100, '입력', 'stone', sub='스토킹 · 명예훼손 · 사기')
    ew = 196
    kit.block(ax, IX, y + 40, ew, 50, [('흩어진 디지털 증거', ms, 700, INK), ('카카오톡 · SNS DM · 이메일', ss, 500, INK2)], 'stone', solid=False)
    ib = (IX + ew + 8, y + 40, IW - ew - 8, 50)
    kit.block(ax, *ib, [('사건 정보', ms, 600, INK), ('입력', ms, 600, INK)], 'stone')

    # AI 구조화 엔진
    y2 = b1 + G
    link(b1, y2, '입력된 데이터만', '· 환각 개입 최소화')
    b2 = m(y2, 156, 'AI 구조화 엔진', 'honey', sub='자동 분류 · 구조화')
    pw = 192
    kit.rbox(ax, IX, y2 + 40, pw, 106, r=8, fc=HONEY[2], ec=HONEY[0], lw=1.2, z=3)
    say_c(ax, IX + pw / 2, y2 + 58, '육하원칙 구조화', ms, 700)
    for i in range(2):
        row_chips(ax, IX + pw / 2, y2 + 73 + i * 34, WH[3 * i:3 * i + 3], HONEY, size=ms, h=29, pad=9, gap=6)
    nb = (IX + pw + 20, y2 + 40, IW - pw - 20, 106)
    kit.arrow(ax, [(IX + pw, y2 + 93), (nb[0], y2 + 93)], head=7)
    kit.block(ax, *nb, [('누락 확인', ms, 700, INK), ('빠진 개요', ss, 500, INK2), ('연결 정보', ss, 500, INK2)], 'honey', solid=False)
    # 누락 확인 → 사건 정보 입력(오른쪽 길, 점선)
    ry = nb[1] + nb[3] - 20
    iy = ib[1] + ib[3] / 2
    seg(ax, [(nb[0] + nb[2], ry), (lane, ry), (lane, iy), (ib[0] + ib[2] + 9, iy)], color=HONEY[0], lw=1.4, ls=DASH)
    head(ax, (lane, iy), (ib[0] + ib[2], iy), color=HONEY[0], size=8)
    say_c(ax, lane - 9, (b1 + y2) / 2, '다시 확인', ss, 600, HONEY[0], ha='right')

    # 사실 파일 — 다섯 칸 + 법령 데이터베이스
    y3 = b2 + G
    link(b2, y3, '항목화')
    b3 = m(y3, 138, '사실 파일', 'blue', sub='사건 하나를 다섯 칸으로')
    cw = (IW - 12) / 3
    for i, s in enumerate(FILE[:3]):
        chip(ax, IX + i * (cw + 6), y3 + 40, cw, 32, s, (BLUE[0], WHITE, WHITE), size=ms, solid=True, r=6)
    r2 = y3 + 40 + 32 + 6
    x = IX
    for s in FILE[3:]:
        w = chip_w(s, ms, 600, 9)
        law = s == '관련 법령'
        chip(ax, x, r2 + 9, w, 32, s, (PLUM[0], PLUM[1], PLUM[1]) if law else (BLUE[0], WHITE, WHITE), size=ms, solid=True, r=6)
        x += w + 6
    lx = x - 6
    dbx = lx + 14
    dbw = IX + IW - dbx
    dbh = 50
    seg(ax, [(lx, r2 + 25), (dbx, r2 + 25)], color=PLUM[0], lw=1.3, z=3.5)
    kit.rbox(ax, dbx, r2, dbw, dbh, r=8, fc=PLUM[2], ec=PLUM[0], lw=1.2, z=3)
    tw = kit.width('데이터베이스', ms, 600)
    gx = dbx + (dbw - (14 + 9 + tw)) / 2
    cylinder(ax, gx + 7, r2 + dbh / 2, w=14, h=18)
    kit.lines(ax, gx + 23 + tw / 2, r2 + dbh / 2, ['법령', '데이터베이스'], size=ms, weight=600, lh=1.3)

    # 정리 결과
    y4 = b3 + G
    link(b3, y4, '시간순 · 사실 연결')
    b4 = m(y4, 100, '정리 결과', 'sage', sub='법률 상담 준비')
    bw = (IW - 12) / 3
    items = [[('증거', ms, 600, INK), ('타임라인', ms, 600, INK)], [('사실 연결', ms, 600, INK), ('네트워크', ms, 600, INK)],
             [('핵심 쟁점', ms, 700, INK), ('상담 준비', ss, 500, INK2)]]
    for i, rows_ in enumerate(items):
        kit.block(ax, IX + i * (bw + 6), y4 + 40, bw, 50, rows_, 'sage', solid=i == 2)

    # 하지 않는 일
    y5 = b4 + 10
    kit.rbox(ax, MX, y5, MW, H - 8 - y5, r=14, fc=STONE[1], ec=STONE[0], lw=1.3, ls=DASH, z=1)
    no_mark(ax, IX + 8, y5 + 22, rr=7.5, color=INK2, lw=1.5)
    say_c(ax, IX + 24, y5 + 22, '하지 않는 일', 15, 700, INK, ha='left')
    say_c(ax, IX + IW, y5 + 22, '목표: 정보 정리 지원', ss, 600, MUTE, ha='right')
    ws = [kit.width(t, 13, 600) + 20 for t in NOT]
    x, gap = IX, (IW - sum(ws)) / 2
    for t, w in zip(NOT, ws):
        no_chip(ax, x, y5 + 38, t, size=13, h=30, pad=10, mark=False)
        x += w + gap
    return fig


def build():
    kit.save(arch(), 'legal-ai-platform-arch.svg')
    kit.save(arch_sm(), 'legal-ai-platform-arch-sm.svg')


if __name__ == '__main__':
    kit.start()
    build()
