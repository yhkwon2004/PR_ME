"""에듀카트 1인 탑승 전기차량(manual-ev) — 제어 구조도.

  manual-ev-arch.svg / -arch-sm.svg  탑승 · 조작(1인 탑승 크기: 유압 브레이크 · 기어 조작형 인터페이스 · 핸들 · 조향장치 · 페달 ·
                                     알루미늄 프레임 · 시트) —아날로그 센싱→ 제어부(Arduino Mega) ←아날로그 센싱— 전원(배터리),
                                     Arduino Mega —차단기 제어→ 파워서플라이 차단기, —전원 관리→ 시스템 전원 관리,
                                     —실시간 기록→ 실시간 데이터 기록(유압 브레이크 · 배터리 잔량), 꼬리표 '안전장치를 포함한 주행 시스템'.
                                     결과(1인 탑승 전기차량 완성 · 캠프 우수상 2024.05.25), 아래 띠: 에듀카트 기반 비즈니스모델 개발 캠프
                                     (2024.05 · 2박 3일 · 경주 · 원광대 · 경남대 · 계명대 · 한서대 공동 주최 · 23명, 원광대 5인 팀의 학과 구성).

근거: 조사 결과(alldiag/mobility) manual-ev의 사실 목록 — Notion 2024 수상 정리(아두이노 메가 · 차단기 제어 · 전원 관리 ·
유압 브레이크 · 배터리 잔량 아날로그 센싱 · 실시간 기록 · 기어 조작형 인터페이스 · 안전장치), Notion Skills(파워서플라이 · 페달 ·
조향장치), 사진 02(알루미늄 프레임 · 핸들 · 시트), 상장(award-2024-05-25), 원광대 보도(2박 3일 · 경주 · 23명), briefs.json team.
'모름' 항목 — 본인 담당 범위, 모터 · 배터리 · 속도 · 무게, 차단 조건 · 임계값 · 기록 매체 · 주기, 기어 인터페이스와 아두이노의
연결 방식, 레이싱 결과, 비즈니스모델 내용 — 은 그리지 않는다. 그래서 기어 조작형 인터페이스 · 핸들 · 페달에는 화살표를 긋지 않는다.
팀원 이름은 쓰지 않는다(학과 구성만).
"""
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
import kit
from kit import INK, INK2, MUTE, TINT

WHITE = '#FFFDF9'
DASH = (0, (5, 3))
S, P, Hn, N, B = 'sage', 'plum', 'honey', 'stone', 'blue'   # 탑승 · 조작 / 제어부 / 전원 / 결과 / 캠프 · 센싱
SENSE, CTRL = TINT[B][0], TINT[P][0]                      # 센싱 화살표 · 제어 화살표 색


# ── 공용 조각 ────────────────────────────────────────────────────────────────────────────
def ext(runs):
    """한 줄 글(runs)의 잉크 위(asc) · 아래(desc) 높이"""
    asc = desc = 0
    for t, sz, wt, _ in runs:
        e = TextPath((0, 0), t, size=sz, prop=FontProperties(family='Pretendard', weight=kit.ic.WEIGHT[wt])).get_extents()
        asc, desc = max(asc, e.y1), max(desc, -e.y0)
    return asc, desc


def stack(ax, x, cy, rows, gap=7, ha='center'):
    """여러 줄(각 줄은 runs)을 잉크 기준으로 cy 가운데에 — 줄 사이 잉크 간격 gap"""
    ex = [ext(r) for r in rows]
    tot = sum(a + d for a, d in ex) + gap * (len(rows) - 1)
    y = cy - tot / 2
    for r, (a, d) in zip(rows, ex):
        kit.say(ax, x, y + a, r, ha=ha, z=6)
        y += a + d + gap
    return tot


def R(s, size=15, weight=600, color=INK):
    return [(s, size, weight, color)]


def box(ax, x, y, w, h, rows, tint, solid=True, gap=7, r=8):
    edge, bg, fill = TINT[tint]
    kit.rbox(ax, x, y, w, h, r=r, fc=fill if solid else WHITE, ec=edge, lw=1.3, z=3)
    stack(ax, x + w / 2, y + h / 2, rows, gap)


def frame(ax, x, y, w, h, title, tint, size=17, sub=None, sub_size=13.5):
    """kit.module + 이름 옆 작은 글(sub)"""
    kit.module(ax, x, y, w, h, title, tint, size=size)
    if sub:
        kit.text(ax, x + 18 + kit.width(title, size, 700) + 10, y + 14 + size, sub, sub_size, 500, MUTE)


def head_cy(y, size=17):
    """모듈 이름 줄의 잉크 가운데 높이"""
    a, d = ext(R('대회', size, 700))
    return y + 14 + size - (a - d) / 2


def pill(ax, x, cy, runs, fc=INK, ha='left', pad=11):
    """어두운 알약 — 글 위아래 8.5 px"""
    w = sum(kit.width(t, sz, wt) for t, sz, wt, _ in runs) + 2 * pad
    a, d = ext(runs)
    h = a + d + 17
    x0 = x - w if ha == 'right' else x - w / 2 if ha == 'center' else x
    kit.rbox(ax, x0, cy - h / 2, w, h, r=h / 2, fc=fc, ec='none', lw=0, z=7)
    kit.say(ax, x0 + pad, cy + (a - d) / 2, runs, z=8)
    return x0, w, h


def label(ax, x, cy, s, size=13.5, weight=600, color=INK2, ha='center'):
    a, d = ext(R(s, size, weight))
    kit.text(ax, x, cy + (a - d) / 2, s, size, weight, color, ha=ha)


def arw(ax, pts, **kw):
    kit.arrow(ax, pts, **kw)
    if not hasattr(ax, '_arrows'):
        ax._arrows = []
    ax._arrows.append(pts)


def lead(ax, pts):
    """그림 풀이 지시선 — 가는 선 + 시작점(그림 쪽) 점"""
    xs, ys = zip(*pts)
    ax.add_line(Line2D(xs, ys, color=INK2, lw=1.0 * kit.PT, zorder=9))
    ax.add_patch(Circle(pts[0], 2.6, fc=INK2, ec='none', zorder=9.1))


# ── 그림 기호 ──────────────────────────────────────────────────────────────────────────

def pins(ax, x0, x1, y, n, h=5, w=6, color=None):
    """보드 가장자리의 핀 줄(기호)"""
    color = color or TINT[P][0]
    step = (x1 - x0 - w) / (n - 1)
    for k in range(n):
        ax.add_patch(Rectangle((x0 + k * step, y), w, h, fc=color, ec='none', alpha=.55, zorder=3.4))


CONTROLS = ['기어 조작형 인터페이스', '핸들 · 조향장치', '페달', '알루미늄 프레임 · 시트']


# ── 1. 제어 구조(넓은 그림) ──────────────────────────────────────────────────────────────
def arch_wide():
    W, H = 1100, 560
    fig, ax = kit.canvas(W, H)
    ms, ss, ts = 15, 13.5, 17
    top, bot = 16, 424
    Lm = (16, 284)
    Cm = (396, 308)
    Rm = (800, 284)
    y_s, y_b, y_p = 110, 176, 238              # 센싱 줄 · 차단기 제어 · 전원 관리

    # ── 탑승 · 조작
    frame(ax, Lm[0], top, Lm[1], bot - top, '탑승 · 조작', S, size=ts, sub='1인 탑승 크기')
    lx, lw_ = Lm[0] + 18, Lm[1] - 36
    box(ax, lx, y_s - 24, lw_, 48, [R('유압 브레이크', 16, 700)], S)
    label(ax, lx, 162, '운전자 조작 · 차체', ss, 600, MUTE, ha='left')
    for i, c in enumerate(CONTROLS):
        box(ax, lx, 180 + i * 56, lw_, 44, [R(c, ms, 600)], S, solid=False)

    # ── 제어부
    frame(ax, Cm[0], top, Cm[1], bot - top, '제어부', P, size=ts)
    mx, mw = Cm[0] + 18, Cm[1] - 36
    m0, m1 = 74, 268
    edge, bg, fill = TINT[P]
    kit.rbox(ax, mx, m0, mw, m1 - m0, r=10, fc=fill, ec=edge, lw=1.5, z=3)
    pins(ax, mx + 30, mx + mw - 30, m0 + 9, 14)
    pins(ax, mx + 30, mx + mw - 30, m1 - 14, 14)
    stack(ax, mx + mw / 2, (m0 + m1) / 2, [R('Arduino Mega', 24, 700), R('제어 보드', ss, 500, INK2)], gap=10)
    r0, r1 = 306, 362
    box(ax, mx, r0, mw, r1 - r0, [R('실시간 데이터 기록', ms, 700), R('유압 브레이크 · 배터리 잔량', ss, 500, INK2)], P, solid=False, gap=6)
    ax_ = mx + mw / 2
    arw(ax, [(ax_, m1), (ax_, r0)])
    label(ax, ax_ + 10, (m1 + r0) / 2, '실시간 기록', ha='left')
    pill(ax, mx + mw / 2, 393, R('안전장치를 포함한 주행 시스템', ss, 600, WHITE), fc=INK, ha='center')

    # ── 전원
    p1 = 282
    frame(ax, Rm[0], top, Rm[1], p1 - top, '전원', Hn, size=ts)
    rx, rw = Rm[0] + 18, Rm[1] - 36
    box(ax, rx, y_s - 23, rw, 46, [R('배터리 잔량', 16, 700)], Hn)
    box(ax, rx, y_b - 23, rw, 46, [R('파워서플라이 차단기', ms, 600)], Hn, solid=False)
    box(ax, rx, y_p - 23, rw, 46, [R('시스템 전원 관리', ms, 600)], Hn, solid=False)

    # ── 결과
    q0 = 306
    frame(ax, Rm[0], q0, Rm[1], bot - q0, '결과', N, size=ts)
    pill(ax, Rm[0] + Rm[1] - 18, head_cy(q0, ts), R('우수상', ss, 700, WHITE), fc=TINT[N][0], ha='right')
    stack(ax, rx, q0 + 80, [R('1인 탑승 전기차량 완성', ms, 700), R('캠프 우수상 · 2024.05.25', ss, 500, INK2)], gap=8, ha='left')

    # ── 화살표 — 센싱(파랑) · 제어(보라)
    g1 = (Lm[0] + Lm[1] + Cm[0]) / 2
    g2 = (Cm[0] + Cm[1] + Rm[0]) / 2
    arw(ax, [(lx + lw_, y_s), (mx, y_s)], color=SENSE)
    label(ax, g1, y_s - 15, '아날로그 센싱', color=SENSE)
    arw(ax, [(rx, y_s), (mx + mw, y_s)], color=SENSE)
    label(ax, g2, y_s - 15, '아날로그 센싱', color=SENSE)
    arw(ax, [(mx + mw, y_b), (rx, y_b)], color=CTRL)
    label(ax, g2, y_b - 15, '차단기 제어', color=CTRL)
    arw(ax, [(mx + mw, y_p), (rx, y_p)], color=CTRL)
    label(ax, g2, y_p - 15, '전원 관리', color=CTRL)

    # ── 캠프
    c0, c1 = 448, 544
    frame(ax, 16, c0, W - 32, c1 - c0, '에듀카트 기반 비즈니스모델 개발 캠프', B, size=ts, sub='2024.05 · 2박 3일 · 경주')
    items = ['원광대 · 경남대 · 계명대 · 한서대 공동 주최 · 23명 참여',
             '원광대 5인 팀 · 컴퓨터소프트웨어공학 1 · 전기공학 2 · 전자융합공학 1 · 경영학 1']
    w = (W - 32 - 36 - 16) / 2
    for i, t in enumerate(items):
        box(ax, 34 + i * (w + 16), c0 + 46, w, 36, [R(t, 14, 600)], B, solid=False, r=7)
    return fig


# ── 1-sm. 제어 구조(휴대폰 세로) ─────────────────────────────────────────────────────────
def arch_phone():
    W = 360
    ms, ss, ts = 14, 12.5, 16
    L, Rr = 22, 338
    ix, iw = L + 16, Rr - L - 32
    band = 30
    top = 42
    a0 = 6
    a1 = a0 + top + 2 * 30 + 6 + 8 + 32 + 12
    c0 = a1 + band
    c1 = c0 + top + 8 + 52 + 12
    p0 = c1 + band
    p1 = p0 + top + 52 + 12
    k0 = p1 + 12
    k1 = k0 + top + 60 + 12
    H = k1 + 6
    assert 520 <= H <= 680, H
    fig, ax = kit.canvas(W, H)

    # 탑승 · 조작
    frame(ax, L, a0, Rr - L, a1 - a0, '탑승 · 조작', S, size=ts, sub='1인 탑승 크기', sub_size=ss)
    for rr, row_ in enumerate((['기어 조작형 인터페이스', '페달'], ['핸들 · 조향장치', '알루미늄 프레임 · 시트'])):
        ws = [kit.width(c, ms, 600) + 20 for c in row_]
        extra = (iw - 8 - sum(ws)) / 2
        x = ix
        for c, w in zip(row_, ws):
            box(ax, x, a0 + top + rr * 36, w + extra, 30, [R(c, ms, 600)], S, solid=False, r=6)
            x += w + extra + 8
    by = a0 + top + 2 * 36 + 8
    box(ax, ix, by, iw, 32, [R('유압 브레이크', ms, 700)], S, r=7)

    # 제어부 — Arduino Mega → 실시간 데이터 기록
    frame(ax, L, c0, Rr - L, c1 - c0, '제어부', P, size=ts)
    pill(ax, Rr - 16, head_cy(c0, ts), R('안전장치를 포함한 주행 시스템', ss, 600, WHITE), fc=INK, ha='right')
    mw = 168
    edge, bg, fill = TINT[P]
    my = c0 + top + 8
    kit.rbox(ax, ix, my, mw, 52, r=8, fc=fill, ec=edge, lw=1.4, z=3)
    stack(ax, ix + mw / 2, my + 26, [R('Arduino Mega', 18, 700)])
    rx = ix + mw + 26
    box(ax, rx, my, ix + iw - rx, 52, [R('실시간', ms, 700), R('데이터 기록', ms, 700)], P, solid=False, gap=5)
    arw(ax, [(ix + mw, my + 26), (rx, my + 26)], head=7)

    # 유압 브레이크 → Mega
    x1 = ix + 64
    arw(ax, [(x1, by + 32), (x1, my)], head=7, color=SENSE)
    label(ax, x1 + 9, (a1 + c0) / 2, '아날로그 센싱', ss, color=SENSE, ha='left')

    # 전원
    frame(ax, L, p0, Rr - L, p1 - p0, '전원', Hn, size=ts)
    py = p0 + top
    bw = 96
    box(ax, ix, py, bw, 52, [R('배터리', ms, 700)], Hn)
    box(ax, ix + bw + 12, py, iw - bw - 12, 52, [R('파워서플라이 차단기', ms, 600), R('시스템 전원 관리', ms, 600)], Hn, solid=False, gap=6)
    # Mega ⇄ 전원
    arw(ax, [(x1, py), (x1, my + 52)], head=7, color=SENSE)
    label(ax, x1 + 9, (c1 + p0) / 2, '잔량 센싱', ss, color=SENSE, ha='left')
    x2 = ix + 140
    arw(ax, [(x2, my + 52), (x2, py)], head=7, color=CTRL)
    label(ax, x2 + 9, (c1 + p0) / 2, '차단기 제어 · 전원 관리', ss, color=CTRL, ha='left')

    # 캠프
    frame(ax, L, k0, Rr - L, k1 - k0, '에듀카트 캠프', B, size=ts)
    pill(ax, Rr - 16, head_cy(k0, ts), [('우수상', ss, 700, WHITE), ('  2024.05.25', ss, 500, '#DCE6EE')], fc=TINT[B][0], ha='right')
    stack(ax, ix, k0 + top + 33, [R('에듀카트 기반 비즈니스모델 개발 캠프', 13.5, 600, INK),
                                  R('2024.05 · 2박 3일 · 경주 · 4개 대학 23명', ss, 500, INK2),
                                  R('1인 탑승 전기차량 완성 · 원광대 5인 팀', ss, 500, INK2)], gap=7, ha='left')
    return fig


def build():
    kit.save(arch_wide(), 'manual-ev-arch.svg')
    kit.save(arch_phone(), 'manual-ev-arch-sm.svg')
