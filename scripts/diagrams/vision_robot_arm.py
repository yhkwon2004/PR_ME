"""비전 기반 로봇팔 제어(vision-robot-arm) — 로봇 프로젝트 흐름 속 이 프로젝트의 자리.

  vision-robot-arm-arch.svg / -arch-sm.svg
    2023 · 로봇 해커톤: 로봇 밀어내기 해커톤(최우수상) — 3D 설계 · 회로 · 모터 제어 · 앱을 처음으로 한 로봇에 묶음
    2026 · Physical AI (로봇): 4족보행 로봇(서보모터로 네 다리 조립 · 네 다리로 서기 · 보행 제어 설계 후보)과
                              비전 기반 로봇팔(탐색 중): 비전 인식 → 로봇팔 제어, 3D 설계와 함께
    아래 시간 줄 2023 → 2026 (시간 순서만 — 인과를 뜻하지 않는다)

사실의 근거: projects.json · briefs.json vision-robot-arm(oneLiner · summary · headline · solution: '비전 인식으로 로봇팔을
제어하는 흐름을 3D 설계와 함께 탐색'), 포트폴리오 성장 기록(2026년 4족보행 로봇과 비전 로봇팔로 Physical AI(로봇)에 집중 ·
해커톤에서 처음으로 3D 설계 · 회로 · 모터 제어 · 앱을 한 로봇으로 묶음), robot-push-hackathon · quadruped-robot 브리프.
카메라 · 로봇팔 모델 · 자유도 · 비전 모델 · 제어 방식 · 결과는 기록이 없어 그리지 않는다.
4족보행 칸의 로봇 그림은 사진 01의 모양을 옮긴 기호일 뿐이다.
"""
import math
from matplotlib.patches import Circle, Polygon
from matplotlib.lines import Line2D
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
import kit
from kit import INK, INK2, MUTE, LINE, TINT

WHITE = '#FFFDF9'
DASH = (0, (5, 3))
SAGE, HONEY, BLUE, PLUM, STONE = (TINT[k] for k in ('sage', 'honey', 'blue', 'plum', 'stone'))


# ── 조각 ────────────────────────────────────────────────────────────────────────────────
def ink_base(runs, cy):
    asc = desc = 0
    for t, sz, wt, _ in runs:
        e = TextPath((0, 0), t, size=sz, prop=FontProperties(family='Pretendard', weight=kit.ic.WEIGHT[wt])).get_extents()
        asc, desc = max(asc, e.y1), max(desc, -e.y0)
    return cy + (asc - desc) / 2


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


def label(ax, x, cy, s, size=15, weight=600, color=INK, ha='center', z=6):
    return kit.text(ax, x, ink_base([(s, size, weight, None)], cy), s, size, weight, color, ha=ha, z=z)


def pill(ax, cx, cy, s, size=13.5, fc=INK, color=WHITE, weight=700, padx=10):
    tw = kit.width(s, size, weight)
    h = size + 16
    kit.rbox(ax, cx - tw / 2 - padx, cy - h / 2, tw + 2 * padx, h, r=h / 2, fc=fc, ec='none', lw=0, z=7)
    label(ax, cx, cy, s, size, weight, color, z=8)
    return tw + 2 * padx


def check(ax, cx, cy, r=9):
    ax.add_patch(Circle((cx, cy), r, fc=SAGE[0], ec='none', zorder=7))
    ax.add_line(Line2D([cx - r * .45, cx - r * .1, cx + r * .5], [cy + r * .02, cy + r * .38, cy - r * .36],
                       color=WHITE, lw=2.0 * kit.PT * r / 11, zorder=8, solid_capstyle='round', solid_joinstyle='round'))


def bez(p0, p1, p2, p3, n=36):
    out = []
    for i in range(n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t ** 2, t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def robot(ax, cx, gy, s=1.0):
    """네 다리로 선 로봇 기호(quadruped_robot.py와 같은 모양) — 관절 표시 없음"""
    by = gy - 62 * s
    back, front = '#B9AB9C', INK2
    for sgn in (-1, 1):
        hip, knee, foot = (cx + sgn * 26 * s, by - 6 * s), (cx + sgn * 50 * s, by - 20 * s), (cx + sgn * 46 * s, gy - 9 * s)
        pts = [hip, knee] + bez(knee, (cx + sgn * 66 * s, by - 8 * s), (cx + sgn * 56 * s, gy - 30 * s), foot)[1:]
        ax.add_line(Line2D(*zip(*pts), color=back, lw=4.2 * kit.PT * s, zorder=3.4, solid_capstyle='round', solid_joinstyle='round'))
    ax.add_line(Line2D([cx - 84 * s, cx + 84 * s], [gy + 1.5, gy + 1.5], color=LINE, lw=1.4 * kit.PT, zorder=3.3))
    kit.rbox(ax, cx - 42 * s, by - 9 * s, 84 * s, 18 * s, r=6 * s, fc=WHITE, ec=front, lw=1.6 * max(s, .7), z=3.6)
    for sgn in (-1, 1):
        hip, knee, foot = (cx + sgn * 40 * s, by + 1 * s), (cx + sgn * 68 * s, by - 12 * s), (cx + sgn * 62 * s, gy)
        pts = [hip, knee] + bez(knee, (cx + sgn * 90 * s, by + 2 * s), (cx + sgn * 76 * s, gy - 26 * s), foot)[1:]
        ax.add_line(Line2D(*zip(*pts), color=front, lw=5.0 * kit.PT * s, zorder=3.7, solid_capstyle='round', solid_joinstyle='round'))


def flow(ax, x0, x1, y, h, size=17, gap=60, ah=9):
    """비전 인식 → 로봇팔 제어 — 두 상자와 화살표. 두 상자의 (x, w)를 돌려준다"""
    w = (x1 - x0 - gap) / 2
    for i, t in enumerate(('비전 인식', '로봇팔 제어')):
        kit.block(ax, x0 + i * (w + gap), y, w, h, [(t, size, 700, INK)], 'plum')
    kit.arrow(ax, [(x0 + w, y + h / 2), (x0 + w + gap, y + h / 2)], color=PLUM[0], lw=1.9, head=ah)
    return w


# ── 넓은 그림 ───────────────────────────────────────────────────────────────────────────
def arch():
    W, H = 1100, 520
    fig, ax = kit.canvas(W, H)
    ms, ss = 15, 13.5
    top, bot = 16, 424
    A = (16, 320); B = (372, 712)
    kit.module(ax, A[0], top, A[1], bot - top, '2023 · 로봇 해커톤', 'sage', size=18)
    kit.module(ax, B[0], top, B[1], bot - top, '2026 · Physical AI (로봇)', 'plum', size=18)

    # ── A: 로봇 밀어내기 해커톤 — 네 가지를 처음으로 한 로봇에
    ax0, aw = A[0] + 18, A[1] - 36
    acx = ax0 + aw / 2
    hb = (ax0, 64, aw, 72)
    kit.rbox(ax, *hb, r=10, fc=SAGE[2], ec=SAGE[0], lw=1.3, z=3)
    label(ax, acx, hb[1] + 24, '로봇 밀어내기 해커톤', 17, 700)
    pill(ax, acx, hb[1] + 52, '최우수상', ss, fc=SAGE[0])
    cb = (ax0, 156, aw, 150)
    kit.rbox(ax, *cb, r=10, fc=WHITE, ec=SAGE[0], lw=1.2, z=3)
    label(ax, acx, cb[1] + 22, '처음으로 한 로봇에 묶은 네 가지', ss, 500, INK2)
    cw, chh, g = (aw - 24 - 10) / 2, 44, 10
    for i, t in enumerate(('3D 설계', '회로', '모터 제어', '앱')):
        r, c = divmod(i, 2)
        kit.block(ax, ax0 + 12 + c * (cw + g), cb[1] + 40 + r * (chh + g), cw, chh, [(t, ms, 600, INK)], 'sage')
    kit.arrow(ax, [(acx, cb[1] + cb[3]), (acx, 336)])
    kit.block(ax, ax0, 336, aw, 58, [('한 로봇으로 통합', 17, 700, INK)], 'sage')

    # ── B: 4족보행 로봇 · 비전 기반 로봇팔(이 프로젝트)
    bx0, bx1 = B[0] + 18, B[0] + B[1] - 18
    qb = (bx0, 64, 262, 342)
    kit.rbox(ax, *qb, r=10, fc=WHITE, ec=PLUM[0], lw=1.3, z=3)
    qcx = qb[0] + qb[2] / 2
    label(ax, qcx, qb[1] + 28, '4족보행 로봇', 17, 700)
    kit.rbox(ax, qb[0] + 14, qb[1] + 50, qb[2] - 28, 124, r=8, fc=TINT['stone'][1], ec='none', lw=0, z=3.2)
    robot(ax, qcx, qb[1] + 156, .9)
    label(ax, qcx, qb[1] + 200, '서보모터로 네 다리 조립', ms, 500, INK2)
    # 상태 두 줄: 완료(실선) · 설계 후보(점선)
    sw = qb[2] - 40
    s1 = (qb[0] + 20, qb[1] + 222, sw, 40)
    kit.rbox(ax, *s1, r=8, fc=SAGE[2], ec=SAGE[0], lw=1.3, z=4)
    tw = kit.width('네 다리로 서기', ms, 600)
    check(ax, s1[0] + s1[2] / 2 - (tw + 26) / 2 + 9, s1[1] + 20, 9)
    label(ax, s1[0] + s1[2] / 2 - (tw + 26) / 2 + 26, s1[1] + 20, '네 다리로 서기', ms, 600, ha='left')
    s2 = (qb[0] + 20, qb[1] + 274, sw, 40)
    kit.rbox(ax, *s2, r=8, fc=WHITE, ec=PLUM[0], lw=1.3, ls=DASH, z=4)
    label(ax, s2[0] + s2[2] / 2, s2[1] + 20, '보행 제어 설계 후보', ms, 600)

    # 비전 기반 로봇팔 — 강조(굵은 점선 = 탐색 중)
    hb2 = (qb[0] + qb[2] + 24, 64, bx1 - (qb[0] + qb[2] + 24), 342)
    kit.rbox(ax, *hb2, r=12, fc=WHITE, ec=PLUM[0], lw=2.6, ls=(0, (6, 3)), z=3)
    hx0, hx1 = hb2[0] + 24, hb2[0] + hb2[2] - 24
    tw = label(ax, hx0, hb2[1] + 32, '비전 기반 로봇팔', 20, 700, ha='left')
    pw = kit.width('탐색 중', ss, 700) + 20
    pill(ax, hx0 + tw + 14 + pw / 2, hb2[1] + 32, '탐색 중', ss, fc=PLUM[0])
    label(ax, hx0, hb2[1] + 66, '비전 인식으로 로봇팔을 제어하는 흐름을', ms, 500, INK2, ha='left')
    label(ax, hx0, hb2[1] + 88, '3D 설계와 함께 탐색합니다', ms, 500, INK2, ha='left')
    fy = hb2[1] + 120
    fw = flow(ax, hx0, hx1, fy, 74, size=17, gap=64, ah=10)
    # 3D 설계 — 흐름과 함께
    dy0 = fy + 74 + 52
    kit.rbox(ax, hx0, dy0, hx1 - hx0, 52, r=8, fc=PLUM[1], ec=PLUM[0], lw=1.3, ls=DASH, z=3)
    label(ax, (hx0 + hx1) / 2, dy0 + 26, '3D 설계', 17, 700)
    mx = hx0 + fw + 32
    seg(ax, [(mx, fy + 37 + 9), (mx, dy0)], color=PLUM[0], lw=1.3, ls=(0, (3, 3)))
    label(ax, mx + 10, (fy + 74 + dy0) / 2 + 4, '함께', ss, 600, PLUM[0], ha='left')

    # ── 시간 줄: 2023 → 2026 (순서만)
    ty = 456
    ca, cb_ = A[0] + A[1] / 2, B[0] + B[1] / 2
    seg(ax, [(32, ty), (W - 40, ty)], color=MUTE, lw=1.4)
    head(ax, (W - 60, ty), (W - 28, ty), color=MUTE, size=9)
    for x, yr in ((ca, '2023'), (cb_, '2026')):
        seg(ax, [(x, bot), (x, ty - 7)], color=MUTE, lw=1.2, ls=(0, (2, 3)))
        ax.add_patch(Circle((x, ty), 7, fc=INK, ec=WHITE, lw=2 * kit.PT, zorder=6))
        label(ax, x, ty + 30, yr, 17, 700)
    return fig


# ── 휴대폰 세로 ─────────────────────────────────────────────────────────────────────────
def arch_sm():
    W = 360
    ms, ss, ts = 14, 12.5, 16
    L, R = 14, 346
    IX, IR = L + 14, R - 14
    a0 = 4; a1 = a0 + 206
    b0 = a1 + 46; b1 = b0 + 364
    H = b1 + 4
    fig, ax = kit.canvas(W, H)

    # ── A 2023
    kit.module(ax, L, a0, R - L, a1 - a0, '2023 · 로봇 해커톤', 'sage', size=ts)
    hb = (IX, a0 + 40, IR - IX, 38)
    kit.rbox(ax, *hb, r=8, fc=SAGE[2], ec=SAGE[0], lw=1.3, z=3)
    pw = kit.width('최우수상', ss, 700) + 20
    tw = kit.width('로봇 밀어내기 해커톤', 15, 700)
    x0 = hb[0] + (hb[2] - tw - 10 - pw) / 2
    label(ax, x0, hb[1] + 19, '로봇 밀어내기 해커톤', 15, 700, ha='left')
    pill(ax, x0 + tw + 10 + pw / 2, hb[1] + 19, '최우수상', ss, fc=SAGE[0])
    label(ax, IX, hb[1] + hb[3] + 18, '처음으로 한 로봇에 묶은 네 가지', ss, 500, INK2, ha='left')
    items = ('3D 설계', '회로', '모터 제어', '앱')
    ws = [kit.width(t, ms, 600) + 22 for t in items]
    g = (IR - IX - sum(ws)) / 3
    x = IX
    cy0 = hb[1] + hb[3] + 32
    yb = cy0 + 32 + 9
    cs = []
    for t, w in zip(items, ws):
        kit.block(ax, x, cy0, w, 32, [(t, ms, 600, INK)], 'sage', size=ms)
        cs.append(x + w / 2)
        seg(ax, [(x + w / 2, cy0 + 32), (x + w / 2, yb)], color=INK2, lw=1.3)
        x += w + g
    seg(ax, [(cs[0], yb), (cs[-1], yb)], color=INK2, lw=1.3)
    kit.arrow(ax, [((IX + IR) / 2, yb), ((IX + IR) / 2, cy0 + 62)], head=7)
    kit.block(ax, IX, cy0 + 62, IR - IX, 34, [('한 로봇으로 통합', 15, 700, INK)], 'sage')

    # ── 시간 줄 2023 → 2026
    tx = 40
    seg(ax, [(tx, a1), (tx, b0 - 9)], color=MUTE, lw=1.4)
    head(ax, (tx, a1), (tx, b0), color=MUTE, size=8)
    label(ax, tx + 14, (a1 + b0) / 2, '2023  →  2026', 15, 700, INK, ha='left')

    # ── B 2026
    kit.module(ax, L, b0, R - L, b1 - b0, '2026 · Physical AI (로봇)', 'plum', size=ts)
    qb = (IX, b0 + 40, IR - IX, 82)
    kit.rbox(ax, *qb, r=8, fc=WHITE, ec=PLUM[0], lw=1.3, z=3)
    kit.rbox(ax, qb[0] + 8, qb[1] + 8, 96, qb[3] - 16, r=6, fc=TINT['stone'][1], ec='none', lw=0, z=3.2)
    robot(ax, qb[0] + 56, qb[1] + qb[3] - 16, .5)
    tx0 = qb[0] + 116
    label(ax, tx0, qb[1] + 20, '4족보행 로봇', 15, 700, ha='left')
    label(ax, tx0, qb[1] + 42, '서보모터로 네 다리 조립', ss, 500, INK2, ha='left')
    label(ax, tx0, qb[1] + 62, '보행 제어 설계 후보', ss, 500, INK2, ha='left')

    hb2 = (IX, qb[1] + qb[3] + 14, IR - IX, b1 - 12 - (qb[1] + qb[3] + 14))
    kit.rbox(ax, *hb2, r=10, fc=WHITE, ec=PLUM[0], lw=2.4, ls=(0, (6, 3)), z=3)
    hx0, hx1 = hb2[0] + 14, hb2[0] + hb2[2] - 14
    tw = label(ax, hx0, hb2[1] + 24, '비전 기반 로봇팔', 17, 700, ha='left')
    pw = kit.width('탐색 중', ss, 700) + 20
    pill(ax, hx0 + tw + 10 + pw / 2, hb2[1] + 24, '탐색 중', ss, fc=PLUM[0])
    label(ax, hx0, hb2[1] + 52, '비전 인식으로 로봇팔을 제어하는 흐름을', 13, 500, INK2, ha='left')
    label(ax, hx0, hb2[1] + 71, '3D 설계와 함께 탐색합니다', 13, 500, INK2, ha='left')
    fy = hb2[1] + 90
    fw = flow(ax, hx0, hx1, fy, 46, size=15, gap=40, ah=8)
    dy0 = fy + 46 + 30
    kit.rbox(ax, hx0, dy0, hx1 - hx0, 36, r=8, fc=PLUM[1], ec=PLUM[0], lw=1.3, ls=DASH, z=3)
    label(ax, (hx0 + hx1) / 2, dy0 + 18, '3D 설계', 15, 700)
    mx = hx0 + fw + 20
    seg(ax, [(mx, fy + 23 + 8), (mx, dy0)], color=PLUM[0], lw=1.2, ls=(0, (3, 3)))
    label(ax, mx + 9, (fy + 46 + dy0) / 2 + 3, '함께', ss, 600, PLUM[0], ha='left')
    return fig


def build():
    kit.save(arch(), 'vision-robot-arm-arch.svg')
    kit.save(arch_sm(), 'vision-robot-arm-arch-sm.svg')


if __name__ == '__main__':
    kit.start()
    build()
