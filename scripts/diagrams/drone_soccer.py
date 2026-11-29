"""드론축구(drone-soccer) — 경기 운용 흐름도.

  drone-soccer-arch.svg / -arch-sm.svg  장비(드론볼: 구형 보호 프레임 기체 · 조종기 · 그물 경기장 · 링 골대) —점검→
                                        경기 운용 1 사전 점검(기체 상태 · 주변 환경) → 2 조종 연습(조종 입력에 따른 기체 반응
                                        확인 · 비행 제어 연습) → 3 경기(팀원과 역할 · 움직임 조율 · 기체 조종으로 경기 목표 수행),
                                        3 → 2 되돌림 '동아리 연습 경기', 역할 꼬리표 '기체 조종'.
                                        아래 띠: 안전 운용(제한된 공간에서 안전을 고려한 장비 운용 · 안전 수칙 준수),
                                        활동(2023 인천 드론축구 대회 출전 · 동아리 연습 경기).

근거: 조사 결과(alldiag/mobility) drone-soccer의 사실 목록 — Notion 336faf73… · 275faf73…(활동 개요 · 주요 경험),
projects.json role, briefs.json results, 사진 01(야간 운동장 · 구형 보호 프레임 기체) · 02(그물 경기장 · 링 골대 · 조종기).
'모름' 항목 — 대회 정식 명칭 · 날짜, 동아리 이름, 팀 인원 · 포지션, 성적, 기체 사양 — 은 그리지 않는다.
Notion의 PID · 믹서 설명은 학술 배경이라 그리지 않는다. 드론볼 그림은 구형 보호 프레임을 나타내는 기호일 뿐이다.
"""
import math
from matplotlib.patches import Circle, Ellipse
from matplotlib.lines import Line2D
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
import kit
from kit import INK, INK2, MUTE, TINT

WHITE = '#FFFDF9'
DASH = (0, (5, 3))
B, Hn, N, P = 'blue', 'honey', 'stone', 'plum'    # 경기 운용 · 안전 · 장비 · 활동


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

def badge(ax, cx, cy, n, size=14, fc=INK, color=WHITE, r=None):
    r = r or size * .85
    ax.add_patch(Circle((cx, cy), r, fc=fc, ec='none', zorder=7))
    a, d = ext(R(str(n), size, 700))
    kit.text(ax, cx, cy + (a - d) / 2, str(n), size, 700, color, ha='center', z=8)


def stage(ax, x, y, w, h, n, title, subs, tint, ts=16, ss=13.5, gap=7):
    """단계 상자 — 첫 줄은 번호 동그라미 + 이름, 아래는 보조 줄"""
    edge, bg, fill = TINT[tint]
    kit.rbox(ax, x, y, w, h, r=8, fc=fill, ec=edge, lw=1.3, z=3)
    rows = [R(title, ts, 700)] + [R(s, ss, 500, INK2) for s in subs]
    ex = [ext(r) for r in rows]
    tot = sum(a + d for a, d in ex) + gap * (len(rows) - 1)
    yy = y + h / 2 - tot / 2
    bd = ts * 1.3
    tw = kit.width(title, ts, 700)
    gx = x + w / 2 - (bd + 8 + tw) / 2
    for i, (r, (a, d)) in enumerate(zip(rows, ex)):
        if i == 0:
            kit.say(ax, gx + bd + 8, yy + a, r, z=6)
            badge(ax, gx + bd / 2, yy + (a + d) / 2, n, size=14, fc=edge, r=bd / 2)
        else:
            kit.say(ax, x + w / 2, yy + a, r, ha='center', z=6)
        yy += a + d + gap


def droneball(ax, cx, cy, r):
    """구형 보호 프레임 기체 기호 — 바깥 구 · 경선 · 위선 + 가운데 기체"""
    edge, bg, fill = TINT[B]
    ax.add_patch(Circle((cx, cy), r, fc=bg, ec=edge, lw=1.6 * kit.PT, zorder=3.2))
    for k in (.42, .78):
        ax.add_patch(Ellipse((cx, cy), 2 * r * k, 2 * r, fc='none', ec=edge, lw=1.1 * kit.PT, zorder=3.3))
    for k, dy in ((.32, 0), (.24, -.5), (.24, .5)):
        w = 2 * r * math.sqrt(max(0, 1 - dy * dy))
        ax.add_patch(Ellipse((cx, cy + dy * r), w, 2 * r * k * (1 - abs(dy) * .6), fc='none', ec=edge, lw=1.1 * kit.PT, zorder=3.3))
    # 가운데 기체 — 몸체 + 프로펠러 원판 넷(기호)
    for ang in (45, 135, 225, 315):
        a = math.radians(ang)
        px, py = cx + r * .36 * math.cos(a), cy + r * .2 * math.sin(a)
        ax.add_line(Line2D([cx, px], [cy, py], color=INK2, lw=2.4 * kit.PT, zorder=3.5))
        ax.add_patch(Ellipse((px, py), r * .34, r * .12, fc=fill, ec=INK2, lw=1.0 * kit.PT, zorder=3.6))
    kit.rbox(ax, cx - r * .12, cy - r * .09, r * .24, r * .18, r=2, fc=INK2, ec='none', lw=0, z=3.7)


STAGES = [('사전 점검', ['기체 상태', '주변 환경']),
          ('조종 연습', ['조종 입력에 따른', '기체 반응 확인', '비행 제어 연습']),
          ('경기', ['팀원과 역할 · 움직임 조율', '기체 조종으로 경기 목표 수행'])]


# ── 1. 경기 운용 흐름(넓은 그림) ─────────────────────────────────────────────────────────
def arch_wide():
    W, H = 1100, 540
    fig, ax = kit.canvas(W, H)
    ms, ss, ts = 15, 13.5, 17
    top, bot = 16, 524
    e0, e1 = 16, 292                          # 장비 모듈 가로
    g0 = 340                                  # 오른쪽 모듈 왼쪽 끝
    g1 = 316                                  # 경기 운용 아래 끝
    s0, s1 = 336, 392                         # 안전 운용 띠
    a0 = 412                                  # 활동

    # ── 장비 — 세로 한 칸
    frame(ax, e0, top, e1 - e0, bot - top, '장비', N, size=ts)
    mc = (e0 + e1) / 2
    droneball(ax, mc, 142, 64)
    stack(ax, mc, 246, [R('드론볼', 16, 700), R('구형 보호 프레임 기체', ss, 500, INK2)], gap=7)
    ix, iw = e0 + 18, e1 - e0 - 36
    box(ax, ix, 292, iw, 54, [R('조종기', ms, 600)], N, solid=False)
    box(ax, ix, 358, iw, 54, [R('그물 경기장 · 링 골대', ms, 600)], N, solid=False)
    stack(ax, mc, 462, [R('야간 운동장에서 기체 점검', ss, 500, MUTE), R('그물로 둘러싼 실내 경기장', ss, 500, MUTE)], gap=8)

    # ── 경기 운용
    frame(ax, g0, top, W - 16 - g0, g1 - top, '경기 운용', B, size=ts)
    pill(ax, W - 16 - 18, head_cy(top, ts), [('역할', ss, 500, '#DCE6EE'), ('  기체 조종', ss, 700, WHITE)], fc=TINT[B][0], ha='right')
    sw, sg = 196, 60
    sy, sh = 68, 132
    xs = [g0 + 18 + i * (sw + sg) for i in range(3)]
    cy = sy + sh / 2
    for i, (x, (t, subs)) in enumerate(zip(xs, STAGES)):
        stage(ax, x, sy, sw, sh, i + 1, t, subs, B)
        if i:
            arw(ax, [(xs[i - 1] + sw, cy), (x, cy)])
    # 장비 → 사전 점검
    arw(ax, [(e1, cy), (xs[0], cy)])
    label(ax, (e1 + g0) / 2, cy - 15, '점검')
    # 3 → 2 되돌림(점선) — 이름 자리에서 선을 끊는다
    edge = TINT[B][0]
    ry = sy + sh + 46
    a3 = xs[2] + sw / 2
    a2 = xs[1] + sw / 2
    lab = '동아리 연습 경기'
    lw_ = kit.width(lab, ss, 600)
    lcx = (a2 + a3) / 2
    ax.add_line(Line2D([a3, a3, lcx + lw_ / 2 + 10], [sy + sh, ry, ry], color=edge, lw=1.6 * kit.PT, ls=(0, (4, 3)), zorder=4))
    kit.arrow(ax, [(lcx - lw_ / 2 - 10, ry), (a2, ry), (a2, sy + sh)], color=edge, ls=(0, (4, 3)))
    ax._arrows = getattr(ax, '_arrows', []) + [[(a3, sy + sh), (a2, sy + sh)]]
    label(ax, lcx, ry, lab, ss, 600, edge)

    # ── 안전 운용 띠 — 세 단계 모두에 걸친다
    frame(ax, g0, s0, W - 16 - g0, s1 - s0, '안전 운용', Hn, size=ts)
    tw = kit.width('안전 운용', ts, 700)
    tcy = head_cy(s0, ts)
    label(ax, g0 + 18 + tw + 24, tcy, '제한된 공간에서 안전을 고려한 장비 운용 · 안전 수칙 준수', ms, 600, INK, ha='left')

    # ── 활동
    frame(ax, g0, a0, W - 16 - g0, bot - a0, '활동', P, size=ts)
    items = [('2023', '인천 드론축구 대회 출전'), ('동아리', '연습 경기')]
    bw = (W - 16 - g0 - 36 - 16) / 2
    for i, (k, v) in enumerate(items):
        x = g0 + 18 + i * (bw + 16)
        kit.rbox(ax, x, a0 + 48, bw, 48, r=8, fc=TINT[P][2], ec=TINT[P][0], lw=1.3, z=3)
        runs = [(k, ms, 700, TINT[P][0]), ('   ' + v, ms, 600, INK)]
        a, d = ext(runs)
        kit.say(ax, x + bw / 2, a0 + 72 + (a - d) / 2, runs, ha='center', z=6)
    return fig


# ── 1-sm. 경기 운용 흐름(휴대폰 세로) ────────────────────────────────────────────────────
def arch_phone():
    W = 360
    ms, ss, ts = 14, 12.5, 16
    L, Rr = 22, 338
    ix, iw = L + 16, Rr - L - 32
    band = 28
    e0 = 6
    e1 = e0 + 142
    g0 = e1 + band
    rh, rg = 50, 28
    g1 = g0 + 44 + 3 * rh + 2 * rg + 12
    s0 = g1 + 12
    s1 = s0 + 44 + 30 + 12
    a0 = s1 + 12
    a1 = a0 + 44 + 2 * 30 + 6 + 12
    H = a1 + 6
    assert 520 <= H <= 680, H
    fig, ax = kit.canvas(W, H)

    # 장비 — 드론볼 그림 왼쪽, 장비 칩 오른쪽
    frame(ax, L, e0, Rr - L, e1 - e0, '장비', N, size=ts)
    bcx, bcy, br = ix + 40, e0 + 90, 38
    droneball(ax, bcx, bcy, br)
    cx0 = ix + 96
    cw = ix + iw - cx0
    box(ax, cx0, e0 + 14, cw, 48, [R('드론볼', ms, 700), R('구형 보호 프레임 기체', ss, 500, INK2)], N, solid=False, gap=5)
    box(ax, cx0, e0 + 70, cw, 29, [R('조종기', ms, 600)], N, solid=False, r=6)
    box(ax, cx0, e0 + 105, cw, 29, [R('그물 경기장 · 링 골대', ms, 600)], N, solid=False, r=6)

    # 경기 운용
    frame(ax, L, g0, Rr - L, g1 - g0, '경기 운용', B, size=ts)
    pill(ax, Rr - 16, head_cy(g0, ts), [('역할', ss, 500, '#DCE6EE'), ('  기체 조종', ss, 700, WHITE)], fc=TINT[B][0], ha='right')
    edge, bg, fill = TINT[B]
    subs = ['기체 상태 · 주변 환경', '조종 입력별 기체 반응 확인', '팀원과 역할 · 움직임 조율']
    ys = []
    for i, ((t, _), sb) in enumerate(zip(STAGES, subs)):
        y = g0 + 44 + i * (rh + rg)
        ys.append(y)
        kit.rbox(ax, ix, y, iw, rh, r=7, fc=fill, ec=edge, lw=1.2, z=3)
        badge(ax, ix + 21, y + rh / 2, i + 1, size=12.5, fc=edge, r=10.5)
        stack(ax, ix + 42, y + rh / 2, [R(t, ms, 700), R(sb, ss, 500, INK2)], gap=6, ha='left')
        if i:
            arw(ax, [(ix + 21, ys[i - 1] + rh), (ix + 21, y)], head=7)
    # 장비 → 사전 점검(이름과 역할 꼬리표 사이)
    ax0 = 172
    arw(ax, [(ax0, e1), (ax0, ys[0])], head=7)
    label(ax, ax0 + 9, (e1 + g0) / 2, '점검', ss, ha='left')
    # 3 → 2 되돌림(점선)
    rx = ix + iw - 40
    arw(ax, [(rx, ys[2]), (rx, ys[1] + rh)], head=7, ls=(0, (4, 3)), color=edge)
    label(ax, rx - 9, ys[1] + rh + rg / 2, '동아리 연습 경기', ss, 600, edge, ha='right')

    # 안전 운용
    frame(ax, L, s0, Rr - L, s1 - s0, '안전 운용', Hn, size=ts, sub='안전 수칙 준수', sub_size=ss)
    he, hb, hf = TINT[Hn]
    kit.rbox(ax, ix, s0 + 44, iw, 30, r=6, fc=WHITE, ec=he, lw=1.2, z=3)
    label(ax, ix + iw / 2, s0 + 59, '제한된 공간에서 안전을 고려한 장비 운용', 13, 600, INK)

    # 활동
    frame(ax, L, a0, Rr - L, a1 - a0, '활동', P, size=ts)
    for i, (k, v) in enumerate((('2023', '인천 드론축구 대회 출전'), ('동아리', '연습 경기'))):
        y = a0 + 44 + i * 36
        kit.rbox(ax, ix, y, iw, 30, r=7, fc=TINT[P][2], ec=TINT[P][0], lw=1.2, z=3)
        runs = [(k, ms, 700, TINT[P][0]), ('  ' + v, ms, 600, INK)]
        a, d = ext(runs)
        kit.say(ax, ix + 12, y + 15 + (a - d) / 2, runs, z=6)
    return fig


def build():
    kit.save(arch_wide(), 'drone-soccer-arch.svg')
    kit.save(arch_phone(), 'drone-soccer-arch-sm.svg')
