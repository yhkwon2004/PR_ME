"""한옥형 ESS 아이디어(hanok-ess) — 문제에서 제안까지의 흐름도.

  hanok-ess-arch.svg / -arch-sm.svg  위 줄(기존): 전주 한옥 · 태양광 설비 → 잉여 에너지 → ESS 외관 · 크기 제약 → 저장되지 못하고 폐기
                                     아래 줄(제안): 한옥의 전통 구조 → 벽지 · 문 일체형 배터리 팩 → 공간 제약 없이 에너지 저장 → 결과
                                     잉여 에너지 → 배터리 팩(구조에 맞춘 저장)이 두 줄을 잇는다.

사실의 근거: Notion 2025 수상 페이지(Energy Up! 토글) · src/data/projects.json · briefs.json · awards.json(2025-07-18 우수상).
아이디어 단계라 배터리 소재 · 셀 · 용량 · 인버터 · 배선 · 효율은 기록이 없어 그리지 않는다. 숫자는 수상일 하나뿐.
아이콘(한옥 · 태양광 패널 · 벽지 · 문 · 배터리)은 기호일 뿐 설비의 실제 모양 · 배치가 아니다.
"""
import math
from matplotlib.patches import Circle, Polygon, PathPatch
from matplotlib.path import Path
from matplotlib.lines import Line2D
import kit
from kit import INK, INK2, MUTE, LINE, TINT

WHITE = '#FFFDF9'
S, Hn, B, P, N = 'sage', 'honey', 'blue', 'plum', 'stone'


# ── 조각 ────────────────────────────────────────────────────────────────────────────────
def frame(ax, x, y, w, h, title, tint, size=17, inline=None, inline_size=13.5):
    """kit.module + 이름 옆 작은 글"""
    kit.module(ax, x, y, w, h, title, tint, size=size)
    if inline:
        kit.text(ax, x + 18 + kit.width(title, size, 700) + 10, y + 14 + size, inline, inline_size, 500, MUTE)


def seg(ax, pts, color=INK2, lw=1.4, ls='-', z=4):
    xs, ys = zip(*pts)
    ax.add_line(Line2D(xs, ys, color=color, lw=lw * kit.PT, ls=ls, zorder=z, solid_capstyle='round', dash_capstyle='butt'))


def battery(ax, cx, cy, w, h, color, fill, bars=3, z=5):
    """배터리 기호 — 몸통 + 오른쪽 꼭지 + 칸"""
    x, y = cx - w / 2, cy - h / 2
    kit.rbox(ax, x, y, w - 4, h, r=3, fc=WHITE, ec=color, lw=1.4, z=z)
    kit.rbox(ax, x + w - 4, cy - h * .2, 4, h * .4, r=1, fc=color, ec='none', lw=0, z=z)
    pad, gap = 3, 2
    bw = (w - 4 - 2 * pad - (bars - 1) * gap) / bars
    for i in range(bars):
        kit.rbox(ax, x + pad + i * (bw + gap), y + pad, bw, h - 2 * pad, r=1, fc=fill, ec='none', lw=0, z=z + .1)


def hanok(ax, cx, base, w, color=INK2, roof='#DDD2C4', wall=WHITE, z=5):
    """한옥 기호 — 처마 끝이 들린 지붕 · 기둥 · 문살"""
    h = w * .62
    top = base - h
    ry = top + h * .42                       # 처마 높이
    # 지붕 — 짧은 용마루, 오목하게 내려와 끝이 들린 처마
    v = [(cx - w * .2, top), (cx + w * .2, top), (cx + w * .33, ry + h * .04), (cx + w * .53, ry - h * .1),
         (cx + w * .42, ry + h * .07), (cx - w * .42, ry + h * .07), (cx - w * .53, ry - h * .1),
         (cx - w * .33, ry + h * .04), (cx - w * .2, top), (cx - w * .2, top)]
    c = [Path.MOVETO, Path.LINETO, Path.CURVE3, Path.CURVE3, Path.LINETO, Path.LINETO, Path.LINETO,
         Path.CURVE3, Path.CURVE3, Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(v, c), fc=roof, ec=color, lw=1.4 * kit.PT, zorder=z, joinstyle='round'))
    # 몸채
    bx0, bx1 = cx - w * .34, cx + w * .34
    by0 = ry + h * .07
    ax.add_patch(Polygon([(bx0, by0), (bx1, by0), (bx1, base), (bx0, base)], closed=True, fc=wall, ec=color, lw=1.4 * kit.PT, zorder=z - .1))
    # 기둥 · 문(문살)
    for xx in (bx0 + w * .1, bx1 - w * .1):
        seg(ax, [(xx, by0), (xx, base)], color, 1.1, z=z + .1)
    dx0, dx1 = cx - w * .1, cx + w * .1
    dy0 = by0 + h * .1
    ax.add_patch(Polygon([(dx0, dy0), (dx1, dy0), (dx1, base), (dx0, base)], closed=True, fc='#EED0AE', ec=color, lw=1.1 * kit.PT, zorder=z + .1))
    seg(ax, [(cx, dy0), (cx, base)], color, .9, z=z + .2)
    for k in (1, 2):
        yy = dy0 + (base - dy0) * k / 3
        seg(ax, [(dx0, yy), (dx1, yy)], color, .9, z=z + .2)
    seg(ax, [(cx - w * .55, base), (cx + w * .55, base)], color, 1.4, z=z + .2)


def solar(ax, cx, cy, w, color=INK2, z=5):
    """태양광 패널 기호 — 해 + 기울어진 격자 패널"""
    h = w * .5
    x0, y0 = cx - w * .5, cy + h * .5         # 패널 왼쪽 아래
    sk = w * .18                              # 위쪽 변이 오른쪽으로 비켜 선 정도(기울기)
    p = [(x0, y0), (x0 + w * .78, y0), (x0 + w * .78 + sk, y0 - h * .62), (x0 + sk, y0 - h * .62)]
    ax.add_patch(Polygon(p, closed=True, fc=TINT['blue'][2], ec=color, lw=1.4 * kit.PT, zorder=z))
    for k in (1, 2, 3):
        t = k / 4
        seg(ax, [(p[0][0] + (p[1][0] - p[0][0]) * t, y0), (p[3][0] + (p[2][0] - p[3][0]) * t, p[3][1])], color, .9, z=z + .1)
    seg(ax, [((p[0][0] + p[3][0]) / 2, (p[0][1] + p[3][1]) / 2), ((p[1][0] + p[2][0]) / 2, (p[1][1] + p[2][1]) / 2)], color, .9, z=z + .1)
    # 받침
    seg(ax, [(x0 + w * .39 + sk * .5, y0), (x0 + w * .39 + sk * .5, y0 + h * .34)], color, 1.4, z=z - .1)
    seg(ax, [(x0 + w * .2, y0 + h * .34), (x0 + w * .64, y0 + h * .34)], color, 1.4, z=z - .1)
    # 해
    sx, sy, r = cx + w * .4, cy - h * .55, w * .09
    ax.add_patch(Circle((sx, sy), r, fc='#EED0AE', ec=TINT['honey'][0], lw=1.3 * kit.PT, zorder=z))
    for k in range(8):
        a = k * math.pi / 4
        seg(ax, [(sx + math.cos(a) * r * 1.45, sy + math.sin(a) * r * 1.45), (sx + math.cos(a) * r * 2.0, sy + math.sin(a) * r * 2.0)],
            TINT['honey'][0], 1.2, z=z)


def wallpaper(ax, cx, cy, w, h, color=INK2, z=5):
    """벽지 기호 — 벽 한 칸에 무늬 줄"""
    x, y = cx - w / 2, cy - h / 2
    kit.rbox(ax, x, y, w, h, r=2, fc=WHITE, ec=color, lw=1.3, z=z)
    for k in range(1, 4):
        xx = x + w * k / 4
        seg(ax, [(xx, y + 3), (xx, y + h - 3)], LINE, 1.0, z=z + .1)
    for k in range(3):
        yy = y + h * (k + .5) / 3
        for j in range(4):
            ax.add_patch(Circle((x + w * (j + .5) / 4, yy), 1.6, fc=TINT['sage'][0], ec='none', zorder=z + .2))


def door(ax, cx, cy, w, h, color=INK2, z=5):
    """한옥 문 기호 — 문틀 + 문살(격자)"""
    x, y = cx - w / 2, cy - h / 2
    kit.rbox(ax, x, y, w, h, r=2, fc='#EED0AE', ec=color, lw=1.3, z=z)
    for k in range(1, 3):
        seg(ax, [(x + w * k / 3, y + 3), (x + w * k / 3, y + h - 3)], color, .9, z=z + .1)
    for k in range(1, 5):
        seg(ax, [(x + 3, y + h * k / 5), (x + w - 3, y + h * k / 5)], color, .9, z=z + .1)


def cross(ax, cx, cy, r, color, lw=2.2):
    seg(ax, [(cx - r, cy - r), (cx + r, cy + r)], color, lw, z=8)
    seg(ax, [(cx - r, cy + r), (cx + r, cy - r)], color, lw, z=8)


def chip(ax, x, y, w, h, s, tint, size=13.5, weight=600, solid=False):
    edge, bg, fill = TINT[tint]
    kit.rbox(ax, x, y, w, h, r=h / 2, fc=fill if solid else WHITE, ec=edge, lw=1.1, z=5)
    kit.text(ax, x + w / 2, y + h / 2 + size * .36, s, size, weight, INK, ha='center', z=6)


# ── 넓은 그림 ───────────────────────────────────────────────────────────────────────────
def arch_wide():
    W, H = 1100, 540
    fig, ax = kit.canvas(W, H)
    ms, ss = 15, 13.5
    HE, SE, PE = TINT['honey'][0], TINT['sage'][0], TINT['plum'][0]

    # 위 줄 — 기존: 현장 → 문제
    t0, t1 = 16, 222
    frame(ax, 16, t0, 300, t1 - t0, '현장', N)
    yc = 140                                  # 위 줄 흐름 높이
    kit.rbox(ax, 34, 62, 128, 142, r=8, fc=WHITE, ec=TINT[N][0], lw=1.3, z=3)
    hanok(ax, 98, 150, 96)
    kit.text(ax, 98, 186, '전주 한옥', ms, 700, INK, ha='center')
    kit.rbox(ax, 176, 62, 122, 142, r=8, fc=TINT[N][2], ec=TINT[N][0], lw=1.3, z=3)
    solar(ax, 232, 112, 74)
    kit.text(ax, 237, 168, '태양광 설비', ms, 700, INK, ha='center')
    kit.text(ax, 237, 188, '한옥에 설치', ss, 500, INK2, ha='center')

    frame(ax, 356, t0, 1084 - 356, t1 - t0, '문제', Hn)
    e1 = (378, yc - 32, 150, 64)
    kit.block(ax, *e1, [('잉여 에너지', 17, 700, INK)], Hn)
    kit.arrow(ax, [(298, yc), (e1[0], yc)])
    e2 = (632, yc - 40, 196, 80)
    kit.block(ax, *e2, [('기존 ESS', 17, 700, INK), ('외관 · 크기 제약', ms, 600, INK2)], Hn, solid=False)
    kit.arrow(ax, [(e1[0] + e1[2], yc), (e2[0], yc)])
    e3 = (906, yc - 40, 158, 80)
    kit.rbox(ax, *e3, r=8, fc=WHITE, ec=HE, lw=1.3, ls=(0, (4, 3)), z=3)
    kit.lines(ax, e3[0] + e3[2] / 2, yc, [('저장되지 못하고', ms, 600, INK2), ('폐기', 17, 700, HE)])
    kit.arrow(ax, [(e2[0] + e2[2], yc), (e3[0], yc)])
    cross(ax, (e2[0] + e2[2] + e3[0]) / 2, yc - 18, 6, HE)

    # 아래 줄 — 제안 → 결과
    b0, b1 = 270, 524
    frame(ax, 16, b0, 740, b1 - b0, '제안', S)
    ym = 412                                  # 아래 줄 흐름 높이
    k1 = (36, ym - 54, 168, 108)
    kit.block(ax, *k1, [('한옥의', ms, 600, INK2), ('전통 구조', 17, 700, INK), ('벽 · 문', ss, 500, INK2)], S, solid=False)
    # 배터리 팩 묶음
    cx0, cy0, cw, ch = 262, 318, 266, 190
    kit.rbox(ax, cx0, cy0, cw, ch, r=10, fc=WHITE, ec=SE, lw=1.3, z=3)
    kit.text(ax, cx0 + cw / 2, cy0 + 26, '벽지 · 문 일체형 배터리 팩', ms, 700, INK, ha='center')
    pw, ph, pg = 113, 132, 12
    for i, (name, ic) in enumerate((('벽지', wallpaper), ('문', door))):
        px = cx0 + (cw - 2 * pw - pg) / 2 + i * (pw + pg)
        py = cy0 + 44
        kit.rbox(ax, px, py, pw, ph, r=8, fc=TINT[S][2], ec=SE, lw=1.2, z=4)
        ic(ax, px + pw / 2 - 14, py + 40, 34 if i == 0 else 30, 46)
        battery(ax, px + pw / 2 + 24, py + 52, 30, 16, SE, TINT[S][0])
        kit.text(ax, px + pw / 2, py + 92, name, 17, 700, INK, ha='center', z=6)
        kit.text(ax, px + pw / 2, py + 114, '배터리 팩', ss, 600, INK2, ha='center', z=6)
    kit.arrow(ax, [(k1[0] + k1[2], ym), (cx0, ym)])
    k3 = (588, ym - 54, 148, 108)
    kit.block(ax, *k3, [('공간 제약 없이', ms, 600, INK2), ('에너지 저장', 17, 700, INK)], S)
    kit.arrow(ax, [(cx0 + cw, ym), (k3[0], ym)])

    # 위 줄 → 아래 줄: 잉여 에너지 → 배터리 팩
    ax_ = e1[0] + e1[2] / 2
    kit.arrow(ax, [(ax_, e1[1] + e1[3]), (ax_, cy0)], color=SE, lw=2)
    kit.text(ax, ax_ + 12, (t1 + b0) / 2 + 5, '구조에 맞춘 저장', ms, 700, SE)

    # 결과
    rx = 796
    frame(ax, rx, b0, 1084 - rx, b1 - b0, '결과', P)
    r1 = (rx + 20, 312, 1084 - rx - 40, 86)
    kit.block(ax, *r1, [('우수상', 19, 700, INK), ('Energy Up! 아이디어 경진대회', ss, 600, INK2), ('2025.07.18', ss, 500, INK2)], P)
    kit.arrow(ax, [(k3[0] + k3[2], 380), (r1[0], 380)])
    r2y = 412
    kit.rbox(ax, r1[0], r2y, r1[2], 96, r=8, fc=WHITE, ec=PE, lw=1.3, z=3)
    kit.text(ax, r1[0] + 14, r2y + 24, '다음 과제', ss, 700, PE)
    xx, yy = r1[0] + 14, r2y + 36
    for s_ in ['소재 내구성', '실제 적용 가능성', '정량 성능 지표']:
        w = kit.width(s_, ss, 600) + 20
        if xx + w > r1[0] + r1[2] - 12:
            xx, yy = r1[0] + 14, yy + 30
        chip(ax, xx, yy, w, 24, s_, P)
        xx += w + 6
    return fig


# ── 휴대폰 세로 ─────────────────────────────────────────────────────────────────────────
def arch_phone():
    W, H = 360, 676
    fig, ax = kit.canvas(W, H)
    ms, ss, ts = 14, 12.5, 16
    L, R = 12, 348
    IL, IR = 28, 332
    HE, SE, PE = TINT['honey'][0], TINT['sage'][0], TINT['plum'][0]

    # 현장
    y0 = 8
    ph0 = 98
    frame(ax, L, y0, R - L, ph0, '현장', N, size=ts)
    bh = 50
    kit.rbox(ax, IL, y0 + 38, 146, bh, r=8, fc=WHITE, ec=TINT[N][0], lw=1.2, z=3)
    hanok(ax, IL + 33, y0 + 38 + 38, 46)
    kit.text(ax, IL + 68, y0 + 38 + bh / 2 + 5, '전주 한옥', ms, 700, INK)
    sx = IR - 146
    kit.rbox(ax, sx, y0 + 38, 146, bh, r=8, fc=TINT[N][2], ec=TINT[N][0], lw=1.2, z=3)
    solar(ax, sx + 26, y0 + 38 + 26, 32)
    kit.text(ax, sx + 56, y0 + 38 + 21, '태양광 설비', ms, 700, INK)
    kit.text(ax, sx + 56, y0 + 38 + 39, '한옥에 설치', ss, 500, INK2)

    # 문제
    y1 = y0 + ph0 + 20
    ph1 = 144
    frame(ax, L, y1, R - L, ph1, '문제', Hn, size=ts)
    e1 = (sx, y1 + 40, 146, 48)
    kit.block(ax, *e1, [('잉여 에너지', 15, 700, INK)], Hn)
    xa = sx + 73
    kit.arrow(ax, [(xa, y0 + 38 + bh), (xa, e1[1])], head=7)
    e2 = (IL, y1 + 40, 132, 48)
    kit.block(ax, *e2, [('기존 ESS', ms, 700, INK), ('외관 · 크기 제약', ss, 500, INK2)], Hn, solid=False)
    kit.arrow(ax, [(e1[0], e1[1] + 24), (e2[0] + e2[2], e2[1] + 24)], head=7)
    e3 = (IL, y1 + 106, 196, 30)
    kit.rbox(ax, *e3, r=8, fc=WHITE, ec=HE, lw=1.2, ls=(0, (4, 3)), z=3)
    kit.say(ax, e3[0] + e3[2] / 2, e3[1] + 20, [('저장되지 못하고 ', ss, 600, INK2), ('폐기', 15, 700, HE)], ha='center', z=6)
    xe = IL + 66
    kit.arrow(ax, [(xe, e2[1] + e2[3]), (xe, e3[1])], head=7)
    cross(ax, xe + 16, (e2[1] + e2[3] + e3[1]) / 2, 4, HE, lw=2)

    # 제안
    y2 = y1 + ph1 + 26
    ph2 = 228
    frame(ax, L, y2, R - L, ph2, '제안', S, size=ts)
    k1 = (IL, y2 + 40, 150, 32)
    kit.rbox(ax, *k1, r=8, fc=WHITE, ec=SE, lw=1.2, z=3)
    kit.say(ax, k1[0] + k1[2] / 2, k1[1] + 21, [('한옥의 ', ss, 500, INK2), ('전통 구조', ms, 700, INK)], ha='center', z=6)
    cy0, ch0 = y2 + 82, 94
    kit.rbox(ax, IL, cy0, IR - IL, ch0, r=10, fc=WHITE, ec=SE, lw=1.2, z=3)
    kit.text(ax, (IL + IR) / 2, cy0 + 20, '벽지 · 문 일체형 배터리 팩', 13, 700, INK, ha='center')
    pw, pg = 140, 8
    for i, (name, ic) in enumerate((('벽지', wallpaper), ('문', door))):
        px = IL + 8 + i * (pw + pg)
        py = cy0 + 30
        kit.rbox(ax, px, py, pw, 56, r=8, fc=TINT[S][2], ec=SE, lw=1.1, z=4)
        ic(ax, px + 22, py + 28, 22 if i == 0 else 20, 34)
        kit.text(ax, px + 44, py + 24, name, 15, 700, INK, z=6)
        battery(ax, px + 58, py + 39, 24, 12, SE, TINT[S][0])
        kit.text(ax, px + 76, py + 44, '배터리 팩', ss, 600, INK2, z=6)
    kit.arrow(ax, [(k1[0] + k1[2] / 2, k1[1] + k1[3]), (k1[0] + k1[2] / 2, cy0)], head=7)
    # 잉여 에너지 → 배터리 팩
    kit.arrow(ax, [(xa, e1[1] + e1[3]), (xa, cy0)], color=SE, lw=2, head=8)
    kit.text(ax, xa - 10, y1 + ph1 + 19, '구조에 맞춘 저장', ms, 700, SE, ha='right')
    k3 = (IL, cy0 + ch0 + 14, IR - IL, 32)
    kit.block(ax, *k3, [('공간 제약 없이 에너지 저장', 15, 700, INK)], S)
    kit.arrow(ax, [(180, cy0 + ch0), (180, k3[1])], head=7)

    # 결과 — 상은 오른쪽(제안에서 내려오는 화살표가 이름 줄 글을 비켜 가게)
    y3 = y2 + ph2 + 16
    frame(ax, L, y3, R - L, H - 8 - y3, '결과', P, size=ts, inline='Energy Up! 아이디어 경진대회', inline_size=ss)
    r1 = (IR - 140, y3 + 44, 140, 62)
    kit.block(ax, *r1, [('우수상', 17, 700, INK), ('2025.07.18', ss, 500, INK2)], P)
    xr = r1[0] + r1[2] / 2
    kit.arrow(ax, [(xr, k3[1] + k3[3]), (xr, r1[1])], head=7)
    kit.text(ax, IL, y3 + 58, '다음 과제', ss, 700, PE)
    for k, s_ in enumerate(['소재 내구성', '실제 적용 가능성', '정량 성능 지표']):
        kit.text(ax, IL, y3 + 77 + k * 17, '· ' + s_, ss, 500, INK)
    return fig


def build():
    kit.save(arch_wide(), 'hanok-ess-arch.svg')
    kit.save(arch_phone(), 'hanok-ess-arch-sm.svg')
