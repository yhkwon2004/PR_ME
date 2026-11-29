"""펠티어 소자 노트북 쿨러(peltier-cooler) — 폐열 리사이클 구조도.

  peltier-cooler-arch.svg / -arch-sm.svg
      노트북(CPU · GPU 발열 → 하판 방출열) → 온도차 → 펠티어 소자(열전 발전) → 회수 전력 → 12V 냉각 팬 ×2 · 충전 · 서드파티,
      내장 배터리 → 팬(전원), 팬 → 통풍 그릴 → 노트북 냉각(폐열 리사이클 고리). 회로 기판 · 스위치 · 숫자 표시창 · 소형 디스플레이.

사실의 근거: Notion 프로젝트 페이지(설계 개념 · 프로젝트 의의), 대학 프로젝트 목록(에너지리사이클 노트북 거치대 · 내장 배터리),
성과공유회 포스터(public/media/projects/peltier-cooler/02.webp: CPU · GPU 열 · 하판 방출열 · 팬 작동 · 충전 · 서드파티),
시제품 사진(01 · 03 · 04 · 05 · 06: DC 12V 팬 2개 · 통풍 그릴 · 표시창 · 스위치 · 회로 기판).
발전량 · 냉각 성능 · 온도차 · 효율 수치, 펠티어 소자 모델 · 개수 · 위치, 펠티어 → 배터리 충전 경로는 기록이 없어 그리지 않는다
(숫자는 12V와 ×2뿐). 아이콘(칩 · 펠티어 판 · 팬 · 그릴 · 배터리)은 기호일 뿐 실제 부품 모양 · 배치가 아니다.
"""
import math
from matplotlib.patches import Circle, Polygon, PathPatch, Ellipse
from matplotlib.path import Path
from matplotlib.lines import Line2D
import kit
from kit import INK, INK2, MUTE, LINE, TINT

WHITE = '#FFFDF9'
S, Hn, B, P, N = 'sage', 'honey', 'blue', 'plum', 'stone'


# ── 조각 ────────────────────────────────────────────────────────────────────────────────
def frame(ax, x, y, w, h, title, tint, size=17, inline=None, inline_size=13.5):
    kit.module(ax, x, y, w, h, title, tint, size=size)
    if inline:
        kit.text(ax, x + 18 + kit.width(title, size, 700) + 10, y + 14 + size, inline, inline_size, 500, MUTE)


def seg(ax, pts, color=INK2, lw=1.4, ls='-', z=4):
    xs, ys = zip(*pts)
    ax.add_line(Line2D(xs, ys, color=color, lw=lw * kit.PT, ls=ls, zorder=z, solid_capstyle='round', dash_capstyle='butt'))


def battery(ax, cx, cy, w, h, color, fill, bars=3, z=5):
    x, y = cx - w / 2, cy - h / 2
    kit.rbox(ax, x, y, w - 4, h, r=3, fc=WHITE, ec=color, lw=1.4, z=z)
    kit.rbox(ax, x + w - 4, cy - h * .2, 4, h * .4, r=1, fc=color, ec='none', lw=0, z=z)
    pad, gap = 3, 2
    bw = (w - 4 - 2 * pad - (bars - 1) * gap) / bars
    for i in range(bars):
        kit.rbox(ax, x + pad + i * (bw + gap), y + pad, bw, h - 2 * pad, r=1, fc=fill, ec='none', lw=0, z=z + .1)


def chip(ax, cx, cy, s, color, fill, z=5):
    """반도체 칩 기호(CPU · GPU)"""
    kit.rbox(ax, cx - s / 2, cy - s / 2, s, s, r=3, fc=fill, ec=color, lw=1.3, z=z)
    kit.rbox(ax, cx - s * .24, cy - s * .24, s * .48, s * .48, r=2, fc=WHITE, ec=color, lw=1.0, z=z + .1)
    for k in range(3):
        o = -s * .25 + k * s * .25
        for a, b in (((cx + o, cy - s / 2), (cx + o, cy - s / 2 - 5)), ((cx + o, cy + s / 2), (cx + o, cy + s / 2 + 5)),
                     ((cx - s / 2, cy + o), (cx - s / 2 - 5, cy + o)), ((cx + s / 2, cy + o), (cx + s / 2 + 5, cy + o))):
            seg(ax, [a, b], color, 1.2, z=z)


def peltier(ax, cx, cy, s, color, z=5):
    """펠티어 판 기호 — 위(뜨거운 면) · 아래(찬 면) 두 판 사이 소자 줄 + 두 가닥 선"""
    w, h = s, s * .46
    x, y = cx - w / 2, cy - h / 2
    kit.rbox(ax, x, y, w, h * .22, r=1.5, fc='#EED0AE', ec=color, lw=1.1, z=z)
    kit.rbox(ax, x, y + h * .78, w, h * .22, r=1.5, fc=TINT['blue'][2], ec=color, lw=1.1, z=z)
    n = 6
    for k in range(n):
        xx = x + w * (k + .5) / n - w * .035
        kit.rbox(ax, xx, y + h * .26, w * .07, h * .48, r=0, fc='#AD6229' if k % 2 else TINT['blue'][0], ec='none', lw=0, z=z)
    seg(ax, [(cx - w * .12, y + h), (cx - w * .12, y + h + 7)], '#AD6229', 1.4, z=z)
    seg(ax, [(cx + w * .12, y + h), (cx + w * .12, y + h + 7)], INK2, 1.4, z=z)


def fan(ax, cx, cy, r, color, fill, z=5):
    """팬 기호 — 틀 + 날개 넷"""
    kit.rbox(ax, cx - r - 3, cy - r - 3, 2 * r + 6, 2 * r + 6, r=4, fc=WHITE, ec=color, lw=1.2, z=z)
    ax.add_patch(Circle((cx, cy), r, fc='none', ec=color, lw=1.0 * kit.PT, zorder=z + .1))
    for k in range(4):
        a = k * math.pi / 2 + .5
        ax.add_patch(Ellipse((cx + math.cos(a) * r * .5, cy + math.sin(a) * r * .5), r * .9, r * .42, angle=math.degrees(a) + 25,
                             fc=fill, ec=color, lw=.9 * kit.PT, zorder=z + .2))
    ax.add_patch(Circle((cx, cy), r * .2, fc=color, ec='none', zorder=z + .3))


def grille(ax, cx, cy, w, h, color, z=5):
    """통풍 그릴 기호 — 판 위 가로 틈"""
    kit.rbox(ax, cx - w / 2, cy - h / 2, w, h, r=3, fc=WHITE, ec=color, lw=1.2, z=z)
    for k in range(4):
        yy = cy - h / 2 + h * (k + 1) / 5
        kit.rbox(ax, cx - w * .36, yy - 1.4, w * .72, 2.8, r=1.4, fc=color, ec='none', lw=0, z=z + .1)


def icon_block(ax, x, y, w, h, tint, draw, rows, solid=True, iw=56):
    """왼쪽 아이콘 + 오른쪽 글(1 ~ 2줄) 상자"""
    edge, bg, fill = TINT[tint]
    kit.rbox(ax, x, y, w, h, r=8, fc=fill if solid else WHITE, ec=edge, lw=1.3, z=3)
    draw(x + 12 + iw / 2, y + h / 2)
    kit.lines(ax, x + 12 + iw + 8, y + h / 2, rows, ha='left')


# ── 넓은 그림 ───────────────────────────────────────────────────────────────────────────
def arch_wide():
    W, H = 1100, 524
    fig, ax = kit.canvas(W, H)
    ms, ss = 15, 13.5
    BE, HE, NE, SE, PE = (TINT[t][0] for t in (B, Hn, N, S, P))
    t0, t1 = 16, 210                 # 위 줄
    b0, b1 = 292, 508                # 아래 줄
    yt, yb = 132, 416                # 줄 흐름 높이
    bh = 76

    # 노트북
    frame(ax, 16, t0, 404, t1 - t0, '노트북', N)
    n1 = (36, yt - bh / 2, 164, bh)
    icon_block(ax, *n1, N, lambda cx, cy: chip(ax, cx - 4, cy, 30, NE, TINT[N][2]),
               [('CPU · GPU', ms, 700, INK), ('발열', ms, 700, INK)], solid=False, iw=40)
    n2 = (256, yt - bh / 2, 144, bh)
    kit.block(ax, *n2, [('하판', ms, 700, INK), ('방출열', ms, 700, INK)], N)
    kit.arrow(ax, [(n1[0] + n1[2], yt), (n2[0], yt)])
    kit.text(ax, (n1[0] + n1[2] + n2[0]) / 2, yt - 10, '폐열', ss, 600, INK2, ha='center')

    # 변환
    vx = 500
    frame(ax, vx, t0, 260, t1 - t0, '변환', Hn)
    v1 = (vx + 20, yt - bh / 2, 220, bh)
    icon_block(ax, *v1, Hn, lambda cx, cy: peltier(ax, cx - 6, cy - 4, 46, INK2),
               [('펠티어 소자', ms, 700, INK), ('열전 발전', ss, 500, INK2)], iw=60)
    kit.arrow(ax, [(n2[0] + n2[2], yt), (v1[0], yt)])
    kit.text(ax, (n2[0] + n2[2] + v1[0]) / 2, yt - 10, '온도차', ss, 700, HE, ha='center')

    # 외부
    ox = 840
    frame(ax, ox, t0, 1084 - ox, t1 - t0, '외부', P)
    o1 = (ox + 20, yt - bh / 2, 1084 - ox - 40, bh)
    kit.block(ax, *o1, [('충전 · 서드파티', ms, 700, INK), ('전자기기 추가 에너지', ss, 500, INK2)], P, solid=False)
    kit.arrow(ax, [(v1[0] + v1[2], yt), (o1[0], yt)], color=SE, lw=2)
    kit.text(ax, (v1[0] + v1[2] + o1[0]) / 2, yt - 10, '회수 전력', ss, 700, SE, ha='center')

    # 냉각
    frame(ax, 16, b0, 404, b1 - b0, '냉각', B)
    c1 = (36, yb - bh / 2, 164, bh)
    icon_block(ax, *c1, B, lambda cx, cy: grille(ax, cx, cy, 40, 30, BE), [('통풍 그릴', ms, 700, INK), ('상판', ss, 500, INK2)],
               solid=False, iw=40)
    c2 = (238, yb - bh / 2, 162, bh)
    icon_block(ax, *c2, B, lambda cx, cy: fan(ax, cx, cy, 16, BE, WHITE), [('12V 냉각 팬', ms, 700, INK), ('×2 · 뒷면', ss, 500, INK2)],
               iw=38)
    kit.arrow(ax, [(c2[0], yb), (c1[0] + c1[2], yb)])

    # 전원 · 표시
    frame(ax, vx, b0, 1084 - vx, b1 - b0, '전원 · 표시', S)
    p1 = (vx + 20, yb - bh / 2, 196, bh)
    icon_block(ax, *p1, S, lambda cx, cy: battery(ax, cx, cy, 36, 20, SE, SE),
               [('내장 배터리', ms, 700, INK), ('케이블 없이 휴대', ss, 500, INK2)], iw=40)
    p2 = (p1[0] + p1[2] + 16, yb - bh / 2, 150, bh)
    kit.block(ax, *p2, [('회로 기판', ms, 700, INK), ('스위치', ms, 700, INK)], S, solid=False)
    p3 = (p2[0] + p2[2] + 16, yb - bh / 2, 1084 - 20 - (p2[0] + p2[2] + 16), bh)
    kit.block(ax, *p3, [('숫자 표시창', ms, 700, INK), ('소형 디스플레이', ms, 700, INK)], S, solid=False)
    kit.text(ax, p3[0] + p3[2] / 2, p3[1] + bh + 22, '받침대 정면', ss, 500, MUTE, ha='center')
    kit.arrow(ax, [(p1[0], yb), (c2[0] + c2[2], yb)], color=SE)
    kit.text(ax, (c2[0] + c2[2] + p1[0]) / 2, yb - 10, '전원', ss, 700, SE, ha='center')

    # 펠티어 → 팬(회수 전력), 그릴 → 노트북(냉각)
    ym = (t1 + b0) / 2
    xv = v1[0] + 60
    xf = c2[0] + c2[2] / 2 + 20
    kit.arrow(ax, [(xv, v1[1] + bh), (xv, ym), (xf, ym), (xf, c2[1])], color=SE, lw=2)
    kit.text(ax, (xv + xf) / 2, ym - 9, '회수 전력으로 팬 구동', ss, 700, SE, ha='center')
    xc = c1[0] + c1[2] / 2
    kit.arrow(ax, [(xc, c1[1]), (xc, n1[1] + bh)], color=BE, lw=2)
    kit.text(ax, xc + 12, ym + 5, '냉각 · 폐열 리사이클', ss, 700, BE)
    return fig


# ── 휴대폰 세로 ─────────────────────────────────────────────────────────────────────────
def arch_phone():
    W, H = 360, 544
    fig, ax = kit.canvas(W, H)
    ms, ss, ts = 14, 12.5, 16
    L, R = 26, 348                       # 왼쪽 12 ~ 26은 그릴 → 노트북 되돌림 길
    IL = L + 14
    lane = 13
    BE, HE, NE, SE, PE = (TINT[t][0] for t in (B, Hn, N, S, P))
    G = 32

    # 노트북
    y1 = 8
    frame(ax, L, y1, R - L, 96, '노트북', N, size=ts)
    n1 = (IL, y1 + 40, 140, 46)
    kit.rbox(ax, *n1, r=8, fc=WHITE, ec=NE, lw=1.2, z=3)
    chip(ax, n1[0] + 24, n1[1] + 23, 20, NE, TINT[N][2])
    kit.lines(ax, n1[0] + 46, n1[1] + 23, [('CPU · GPU', ms, 700, INK), ('발열', ms, 700, INK)], ha='left')
    n2 = (234, y1 + 40, 100, 46)
    kit.block(ax, *n2, [('하판', ms, 700, INK), ('방출열', ms, 700, INK)], N)
    kit.arrow(ax, [(n1[0] + n1[2], n1[1] + 23), (n2[0], n1[1] + 23)], head=7)
    kit.text(ax, (n1[0] + n1[2] + n2[0]) / 2, n1[1] + 16, '폐열', ss, 600, INK2, ha='center')

    # 변환 · 외부
    y2 = y1 + 96 + G
    vw = 212
    frame(ax, L, y2, vw, 96, '변환', Hn, size=ts)
    v1 = (IL, y2 + 38, vw - 28, 48)
    kit.rbox(ax, *v1, r=8, fc=TINT[Hn][2], ec=HE, lw=1.2, z=3)
    peltier(ax, v1[0] + 28, v1[1] + 20, 34, INK2)
    kit.lines(ax, v1[0] + 56, v1[1] + 24, [('펠티어 소자', ms, 700, INK), ('열전 발전', ss, 500, INK2)], ha='left')
    xn, xd = n2[0] + 22, v1[0] + v1[2] - 22
    ye = y2 - 16
    kit.arrow(ax, [(xn, n2[1] + n2[3]), (xn, ye), (xd, ye), (xd, v1[1])], head=7)
    kit.text(ax, xd - 8, ye + 5, '온도차', ss, 700, HE, ha='right')
    ox = L + vw + 12
    frame(ax, ox, y2, R - ox, 96, '외부', P, size=ts)
    o1 = (ox + 12, y2 + 38, R - ox - 24, 48)
    kit.block(ax, *o1, [('충전 ·', ms, 700, INK), ('서드파티', ms, 700, INK)], P, solid=False)
    kit.arrow(ax, [(v1[0] + v1[2], v1[1] + 24), (o1[0], v1[1] + 24)], color=SE, lw=1.8, head=7)

    # 냉각
    y3 = y2 + 96 + G
    frame(ax, L, y3, R - L, 100, '냉각', B, size=ts, inline='폐열 리사이클', inline_size=ss)
    c1 = (IL, y3 + 40, 128, 48)
    kit.rbox(ax, *c1, r=8, fc=WHITE, ec=BE, lw=1.2, z=3)
    grille(ax, c1[0] + 24, c1[1] + 24, 26, 22, BE)
    kit.lines(ax, c1[0] + 46, c1[1] + 24, [('통풍 그릴', ms, 700, INK), ('상판', ss, 500, INK2)], ha='left')
    c2 = (200, y3 + 40, 134, 48)
    kit.rbox(ax, *c2, r=8, fc=TINT[B][2], ec=BE, lw=1.2, z=3)
    fan(ax, c2[0] + 22, c2[1] + 24, 11, BE, WHITE)
    kit.lines(ax, c2[0] + 44, c2[1] + 24, [('12V 냉각 팬', ms, 700, INK), ('×2 · 뒷면', ss, 500, INK2)], ha='left')
    kit.arrow(ax, [(c2[0], c2[1] + 24), (c1[0] + c1[2], c1[1] + 24)], head=7)
    xv = c2[0] + 14
    kit.arrow(ax, [(xv, v1[1] + v1[3]), (xv, c2[1])], color=SE, lw=1.8, head=7)
    kit.text(ax, xv + 8, y3 - 11, '회수 전력으로 팬 구동', ss, 700, SE)
    # 그릴 → 노트북(냉각)
    yc, yn = c1[1] + 24, n1[1] + 23
    kit.arrow(ax, [(c1[0], yc), (lane, yc), (lane, yn), (n1[0], yn)], color=BE, lw=1.8, head=7)

    # 전원 · 표시
    y4 = y3 + 100 + G
    frame(ax, L, y4, R - L, H - 8 - y4, '전원 · 표시', S, size=ts)
    p1 = (c2[0], y4 + 40, c2[2], 48)
    kit.rbox(ax, *p1, r=8, fc=TINT[S][2], ec=SE, lw=1.2, z=3)
    battery(ax, p1[0] + 22, p1[1] + 24, 26, 14, SE, SE)
    kit.lines(ax, p1[0] + 42, p1[1] + 24, [('내장 배터리', ms, 700, INK), ('케이블 없이 휴대', ss, 500, INK2)], ha='left')
    xb = p1[0] + 100
    kit.arrow(ax, [(xb, p1[1]), (xb, c2[1] + c2[3])], color=SE, head=7)
    kit.text(ax, xb + 8, y4 - 11, '전원', ss, 700, SE)
    kit.block(ax, IL, y4 + 40, 128, 48, [('회로 기판', ms, 600, INK), ('스위치', ms, 600, INK)], S, solid=False)
    kit.block(ax, IL, y4 + 96, R - 14 - IL, 30, [('숫자 표시창 · 소형 디스플레이', ms, 600, INK)], S, solid=False)
    return fig


def build():
    kit.save(arch_wide(), 'peltier-cooler-arch.svg')
    kit.save(arch_phone(), 'peltier-cooler-arch-sm.svg')
