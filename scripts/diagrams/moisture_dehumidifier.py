"""수분을 이용한 자가발전 제습기(moisture-dehumidifier) — 에너지 순환 구조도.

  moisture-dehumidifier-arch.svg / -arch-sm.svg
      흡습부(실리카겔 B형 · 좌우 흡습 칸) → 일정량 이상 쌓이면 재생부(PTC 도자기 발열소자 · 5V)가 가열 · 재생 →
      수분 이동 구조(한곳으로 집중) → 발전부(수분자가발전부 · 탄소섬유 멤브레인 원리 응용) → 전기에너지 → 배터리 저장 →
      시스템 보조전력으로 다시 PTC 재생에 사용. 제어부 · 온 · 습도 LCD · 버튼, 그리고 세 번의 대회로 다듬은 고도화 3단계(1차 · 2차 · 3차 꼬리표).

사실의 근거: Notion 프로젝트 페이지(시스템 작동 원리 · 에너지 순환 구조 · 주요 구성 요소 · 기대 효과), 2024 수상 페이지(1 · 2 · 3차),
성과공유회 포스터(public/media/projects/moisture-dehumidifier/03.webp), 시제품 사진(01 · 02 · 04), awards.json.
발전량 · 제습량 · 출력 전압 · 가열 시작 기준 · 가열 시간 · 제어 로직 · 부품 모델명은 기록이 없어 그리지 않는다.
숫자는 5V(PTC 저전압 구동)와 대회 날짜뿐. 아이콘(물방울 · 열 · 번개 · 배터리)은 기호일 뿐이다.
"""
import math
from matplotlib.patches import Circle, Polygon, PathPatch
from matplotlib.path import Path
from matplotlib.lines import Line2D
import kit
from kit import INK, INK2, MUTE, LINE, TINT

WHITE = '#FFFDF9'
S, Hn, B, P, N = 'sage', 'honey', 'blue', 'plum', 'stone'
STAGE = [('1차', '2024.12.06', '수분 자가발전 + 미니 제습 결합'),
         ('2차', '2024.12.19', '재사용 실리카겔 · 3D 설계'),
         ('3차', '2024.12.24', 'PTC 도자기 발열체 · 5V 저전압')]


# ── 조각 ────────────────────────────────────────────────────────────────────────────────
def frame(ax, x, y, w, h, title, tint, size=17, inline=None, inline_size=13.5):
    kit.module(ax, x, y, w, h, title, tint, size=size)
    if inline:
        kit.text(ax, x + 18 + kit.width(title, size, 700) + 10, y + 14 + size, inline, inline_size, 500, MUTE)


def seg(ax, pts, color=INK2, lw=1.4, ls='-', z=4):
    xs, ys = zip(*pts)
    ax.add_line(Line2D(xs, ys, color=color, lw=lw * kit.PT, ls=ls, zorder=z, solid_capstyle='round', dash_capstyle='butt'))


def pill(ax, cx, cy, s, size=13.5, fc=INK, h=None):
    """고도화 단계 꼬리표(1차 · 2차 · 3차) — 검은 알약, cy는 가운데"""
    h = h or size * 1.7
    tw = kit.width(s, size, 600)
    kit.rbox(ax, cx - tw / 2 - 9, cy - h / 2, tw + 18, h, r=h / 2, fc=fc, ec='none', lw=0, z=7)
    kit.text(ax, cx, cy + size * .36, s, size, 600, WHITE, ha='center', z=8)
    return tw + 18


def battery(ax, cx, cy, w, h, color, fill, bars=3, z=5):
    x, y = cx - w / 2, cy - h / 2
    kit.rbox(ax, x, y, w - 4, h, r=3, fc=WHITE, ec=color, lw=1.4, z=z)
    kit.rbox(ax, x + w - 4, cy - h * .2, 4, h * .4, r=1, fc=color, ec='none', lw=0, z=z)
    pad, gap = 3, 2
    bw = (w - 4 - 2 * pad - (bars - 1) * gap) / bars
    for i in range(bars):
        kit.rbox(ax, x + pad + i * (bw + gap), y + pad, bw, h - 2 * pad, r=1, fc=fill, ec='none', lw=0, z=z + .1)


def drop(ax, cx, cy, r, fc, ec, z=5):
    """물방울 — 아래가 둥근 눈물 모양(cy는 둥근 부분 가운데)"""
    k = .5523
    v = [(cx, cy - r * 2.1), (cx + r * .9, cy - r * .9), (cx + r, cy), (cx + r, cy + k * r), (cx + k * r, cy + r), (cx, cy + r),
         (cx - k * r, cy + r), (cx - r, cy + k * r), (cx - r, cy), (cx - r * .9, cy - r * .9), (cx, cy - r * 2.1), (cx, cy - r * 2.1)]
    c = [Path.MOVETO, Path.CURVE3, Path.CURVE3, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.CURVE4,
         Path.CURVE3, Path.CURVE3, Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(v, c), fc=fc, ec=ec, lw=1.2 * kit.PT, zorder=z))


def heat(ax, cx, base, w, color, z=5):
    """열 — 물결 세 줄"""
    for k in (-1, 0, 1):
        x0 = cx + k * w * .32
        pts = [(x0 + math.sin(t / 6 * 2 * math.pi) * w * .07, base - t / 6 * w * .7) for t in range(0, 13)]
        pts = [(x0 + math.sin(i / 12 * 2 * math.pi * 1.5) * w * .07, base - i / 12 * w * .75) for i in range(13)]
        seg(ax, pts, color, 1.6, z=z)


def bolt(ax, cx, cy, h, fc, ec, z=5):
    w = h * .55
    p = [(cx + w * .15, cy - h / 2), (cx - w * .45, cy + h * .06), (cx - w * .02, cy + h * .06), (cx - w * .18, cy + h / 2),
         (cx + w * .45, cy - h * .1), (cx + w * .02, cy - h * .1)]
    ax.add_patch(Polygon(p, closed=True, fc=fc, ec=ec, lw=1.2 * kit.PT, zorder=z, joinstyle='round'))


def funnel(ax, cx, cy, w, color, fill, z=5):
    """흩어진 물방울 셋이 한 통로로 모이는 기호"""
    for k, dy in ((-1, 0), (0, -6), (1, 0)):
        drop(ax, cx + k * w * .34, cy - w * .22 + dy, w * .07, fill, color, z=z)
    seg(ax, [(cx - w * .42, cy + w * .02), (cx - w * .08, cy + w * .26), (cx - w * .08, cy + w * .42)], color, 1.4, z=z)
    seg(ax, [(cx + w * .42, cy + w * .02), (cx + w * .08, cy + w * .26), (cx + w * .08, cy + w * .42)], color, 1.4, z=z)


# ── 넓은 그림 ───────────────────────────────────────────────────────────────────────────
def arch_wide():
    W, H = 1100, 548
    fig, ax = kit.canvas(W, H)
    ms, ss = 15, 13.5
    BE, HE, NE, SE, PE = (TINT[t][0] for t in (B, Hn, N, S, P))
    top, bot = 16, 286
    mw, gap = 198, 92
    X = [16 + i * (mw + gap) for i in range(4)]          # 16 · 306 · 596 · 886
    for x, title, tint in zip(X, ('흡습부', '재생부', '수분 이동 구조', '발전부'), (B, Hn, N, S)):
        frame(ax, x, top, mw, bot - top, title, tint)
    bx = [x + 18 for x in X]
    bw = mw - 36
    yf, bh = 186, 72                                     # 흐름 줄 가운데 · 상자 높이
    by = yf - bh / 2

    # 흡습부
    a1 = (bx[0], 62, bw, 46)
    kit.block(ax, *a1, [('외부의 습한 공기', ms, 600, INK)], B, solid=False)
    kit.arrow(ax, [(bx[0] + 46, a1[1] + a1[3]), (bx[0] + 46, by)])
    kit.text(ax, bx[0] + 56, (a1[1] + a1[3] + by) / 2 + 5, '흡습', ss, 600, INK2)
    kit.block(ax, bx[0], by, bw, bh, [('실리카겔 B형', ms, 700, INK), ('다공성 · 좌우 흡습 칸', ss, 500, INK2)], B)
    pill(ax, bx[0] + bw - 20, by - 18, '2차')
    kit.text(ax, X[0] + mw / 2, by + bh + 30, '재사용 가능한 제습제', ss, 500, MUTE, ha='center')

    # 재생부
    heat(ax, X[1] + 40, 116, 34, HE)
    kit.text(ax, X[1] + 66, 94, '온도↑ → 저항↑', ss, 600, INK2)
    kit.text(ax, X[1] + 66, 114, '발열량 스스로 제한', ss, 500, INK2)
    kit.block(ax, bx[1], by, bw, bh, [('PTC 도자기', ms, 700, INK), ('발열소자', ms, 700, INK), ('5V 저전압', ss, 500, INK2)], Hn)
    pill(ax, bx[1] + bw - 20, by - 18, '3차')

    # 수분 이동 구조
    funnel(ax, X[2] + mw / 2, 96, 64, NE, TINT[B][2])
    kit.block(ax, bx[2], by, bw, bh, [('수분 이동 통로', ms, 700, INK), ('한곳으로 집중', ss, 500, INK2)], N)

    # 발전부
    bolt(ax, X[3] + mw / 2, 96, 40, '#EED0AE', HE)
    kit.block(ax, bx[3], by, bw, bh, [('수분자가발전부', ms, 700, INK), ('탄소섬유 멤브레인', ss, 500, INK2), ('원리 응용', ss, 500, INK2)], S)
    pill(ax, bx[3] + bw - 20, by - 18, '1차')

    # 모듈 사이 흐름
    def gap_label(i, y, rows, below=False):
        cx = X[i] + mw + gap / 2
        for k, r in enumerate(rows):
            kit.text(ax, cx, y + k * 18, r, ss, 600, INK2, ha='center')
    y1, y2 = yf - 14, yf + 14
    kit.arrow(ax, [(bx[0] + bw, y1), (bx[1], y1)])
    gap_label(0, y1 - 28, ['일정량 이상', '쌓이면 가열'])
    kit.arrow(ax, [(bx[1], y2), (bx[0] + bw, y2)], color=HE)
    kit.text(ax, X[0] + mw + gap / 2, y2 + 24, '재생 · 재사용', ss, 600, HE, ha='center')
    kit.arrow(ax, [(bx[1] + bw, yf), (bx[2], yf)])
    gap_label(1, yf - 12, ['수분 방출'])
    kit.arrow(ax, [(bx[2] + bw, yf), (bx[3], yf)])
    gap_label(2, yf - 12, ['모인 수분'])

    # 전력 · 제어
    b0, b1 = 334, 532
    px0 = X[1]
    frame(ax, px0, b0, 1084 - px0, b1 - b0, '전력 · 제어', P)
    batt = (bx[3], 378, bw, 68)
    kit.rbox(ax, *batt, r=8, fc=TINT[P][2], ec=PE, lw=1.3, z=3)
    battery(ax, batt[0] + 34, batt[1] + batt[3] / 2, 38, 20, PE, PE)
    kit.text(ax, batt[0] + 66, batt[1] + 30, '배터리 저장', ms, 700, INK)
    kit.text(ax, batt[0] + 66, batt[1] + 50, '재생 에너지', ss, 500, INK2)
    # 발전부 → 배터리
    xb = batt[0] + bw - 40
    kit.arrow(ax, [(xb, by + bh), (xb, batt[1])], color=SE, lw=2)
    kit.text(ax, xb - 10, by + bh + 32, '전기에너지', ss, 700, SE, ha='right')
    # 배터리 → PTC (시스템 보조전력)
    xr, yr = batt[0] + 30, (bot + b0) / 2
    xp = X[1] + mw / 2
    kit.arrow(ax, [(xr, batt[1]), (xr, yr), (xp, yr), (xp, by + bh)], color=PE, lw=2)
    kit.text(ax, (xp + xr) / 2, yr - 8, '시스템 보조전력 · 다시 PTC 재생에 사용', ss, 700, PE, ha='center')
    # 확장
    ext = (bx[3], 462, bw, 54)
    kit.rbox(ax, *ext, r=8, fc=WHITE, ec=PE, lw=1.2, ls=(0, (4, 3)), z=3)
    kit.lines(ax, ext[0] + bw / 2, ext[1] + ext[3] / 2, [('확장: 저전력 센서 ·', ss, 600, INK), ('IoT 장치 보조전력', ss, 600, INK)])
    # 제어부 · 표시
    c1 = (px0 + 20, 378, 220, 138)
    kit.block(ax, *c1, [('제어부', 17, 700, INK), ('흡습 · 가열 · 발전', ms, 600, INK2), ('과정 제어', ms, 600, INK2),
                        ('릴레이 배선', ss, 500, MUTE)], P)
    c2 = (c1[0] + c1[2] + 16, 378, 200, 138)
    kit.block(ax, *c2, [('온 · 습도 LCD', ms, 700, INK), ('버튼', ms, 700, INK), ('필요 없을 때 끄기', ss, 500, INK2)], P, solid=False)

    # 고도화 3단계
    g = (16, b0, X[1] - 16 - 18, b1 - b0)
    kit.rbox(ax, *g, r=16, fc=WHITE, ec=LINE, lw=1.3, z=1)
    kit.text(ax, g[0] + 18, g[1] + 31, '고도화 3단계', 17, 700, INK)
    for i, (k, d, t) in enumerate(STAGE):
        yy = g[1] + 64 + i * 50
        pill(ax, g[0] + 18 + 18, yy + 4, k)
        kit.text(ax, g[0] + 64, yy, d, ss, 700, INK)
        kit.text(ax, g[0] + 64, yy + 20, t, ss, 500, INK2)
    return fig


# ── 휴대폰 세로 ─────────────────────────────────────────────────────────────────────────
def arch_phone():
    W, H = 360, 680
    fig, ax = kit.canvas(W, H)
    ms, ss, ts = 14, 12.5, 16
    L, R = 12, 324                                       # 모듈 왼쪽 · 오른쪽(오른쪽 길은 배터리 → PTC 되돌림)
    IL, IR = 26, 310
    lane = 342
    BE, HE, NE, SE, PE = (TINT[t][0] for t in (B, Hn, N, S, P))
    G = 26                                               # 모듈 사이(화살표 이름 자리)

    # 흡습부
    y = 8
    frame(ax, L, y, R - L, 90, '흡습부', B, size=ts)
    pill(ax, R - 30, y + 25, '2차', ss)
    a1 = (IL, y + 36, 100, 48)
    kit.block(ax, *a1, [('외부의', ss, 600, INK2), ('습한 공기', ms, 600, INK)], B, solid=False)
    s1 = (IL + 136, y + 36, IR - IL - 136, 48)
    kit.block(ax, *s1, [('실리카겔 B형', ms, 700, INK), ('좌우 흡습 칸', ss, 500, INK2)], B)
    kit.arrow(ax, [(a1[0] + a1[2], s1[1] + 24), (s1[0], s1[1] + 24)], head=7)
    kit.text(ax, (a1[0] + a1[2] + s1[0]) / 2, s1[1] + 17, '흡습', ss, 600, INK2, ha='center')

    # 재생부
    y2 = y + 90 + G
    frame(ax, L, y2, R - L, 88, '재생부', Hn, size=ts)
    p1 = (IL + 64, y2 + 34, 170, 44)
    kit.block(ax, *p1, [('PTC 도자기 발열소자', ms, 700, INK), ('5V 저전압', ss, 500, INK2)], Hn)
    pill(ax, IL + 24, p1[1] + p1[3] / 2, '3차', ss)
    xs1, xs2 = s1[0] + 14, s1[0] + 58
    kit.arrow(ax, [(xs1, s1[1] + s1[3]), (xs1, p1[1])], head=7)
    kit.arrow(ax, [(xs2, p1[1]), (xs2, s1[1] + s1[3])], color=HE, head=7)
    kit.text(ax, xs1 - 8, y2 - 9, '쌓이면 가열', ss, 600, INK2, ha='right')
    kit.text(ax, xs2 + 8, y2 - 9, '재생 · 재사용', ss, 600, HE)

    # 수분 이동 구조
    y3 = y2 + 88 + G
    frame(ax, L, y3, R - L, 72, '수분 이동 구조', N, size=ts)
    m1 = (IL + 64, y3 + 36, IR - IL - 64, 28)
    kit.rbox(ax, *m1, r=8, fc=TINT[N][2], ec=NE, lw=1.2, z=3)
    kit.say(ax, m1[0] + m1[2] / 2, m1[1] + 19, [('수분 이동 통로', ms, 700, INK), (' · 한곳으로 집중', ss, 500, INK2)], ha='center', z=6)
    xm = m1[0] + 40
    kit.arrow(ax, [(xm, p1[1] + p1[3]), (xm, m1[1])], head=7)
    kit.text(ax, xm + 10, y3 - 9, '수분 방출', ss, 600, INK2)

    # 발전부
    y4 = y3 + 72 + G
    frame(ax, L, y4, R - L, 84, '발전부', S, size=ts)
    g1 = (IL + 64, y4 + 32, IR - IL - 64, 46)
    kit.block(ax, *g1, [('수분자가발전부', ms, 700, INK), ('탄소섬유 멤브레인 원리 응용', ss, 500, INK2)], S)
    pill(ax, IL + 24, g1[1] + g1[3] / 2, '1차', ss)
    kit.arrow(ax, [(xm, m1[1] + m1[3]), (xm, g1[1])], head=7)
    kit.text(ax, xm + 10, y4 - 9, '모인 수분', ss, 600, INK2)

    # 전력 · 제어
    y5 = y4 + 84 + G
    ph5 = 108
    frame(ax, L, y5, R - L, ph5, '전력 · 제어', P, size=ts)
    bt = (IR - 150, y5 + 36, 150, 34)
    kit.rbox(ax, *bt, r=8, fc=TINT[P][2], ec=PE, lw=1.2, z=3)
    battery(ax, bt[0] + 24, bt[1] + 17, 28, 15, PE, PE)
    kit.text(ax, bt[0] + 46, bt[1] + 22, '배터리 저장', ms, 700, INK)
    xg = bt[0] + 104
    kit.arrow(ax, [(xg, g1[1] + g1[3]), (xg, bt[1])], color=SE, lw=1.8, head=7)
    kit.text(ax, xg - 8, y5 - 9, '전기에너지', ss, 700, SE, ha='right')
    # 배터리 → PTC: 오른쪽 길로 올라가 PTC 오른쪽으로
    yb, yp = bt[1] + 17, p1[1] + p1[3] / 2
    kit.arrow(ax, [(bt[0] + bt[2], yb), (lane, yb), (lane, yp), (p1[0] + p1[2], yp)], color=PE, lw=1.8, head=7)
    kit.text(ax, (p1[0] + p1[2] + R) / 2, yp - 7, '보조전력', ss, 700, PE, ha='center')
    c1 = (IL, y5 + 36, 124, 66)
    kit.block(ax, *c1, [('제어부', ms, 700, INK), ('흡습 · 가열 · 발전', ss, 500, INK2)], P)
    kit.block(ax, bt[0], y5 + 76, 150, 26, [('온 · 습도 LCD · 버튼', ss, 600, INK)], P, solid=False)

    # 고도화 3단계
    y6 = y5 + ph5 + 12
    g = (L, y6, R - L, H - 8 - y6)
    kit.rbox(ax, *g, r=14, fc=WHITE, ec=LINE, lw=1.2, z=1)
    kit.text(ax, IL, y6 + 24, '고도화 3단계 · 2024년 12월', ms, 700, INK)
    for i, (k, d, t) in enumerate(STAGE):
        yy = y6 + 47 + i * 23
        w = pill(ax, IL + 19, yy - 4.5, k, ss, h=19)
        kit.text(ax, IL + w + 10, yy, d[5:], ss, 700, INK)
        kit.text(ax, IL + w + 50, yy, t, ss, 500, INK2)
    return fig


def build():
    kit.save(arch_wide(), 'moisture-dehumidifier-arch.svg')
    kit.save(arch_phone(), 'moisture-dehumidifier-arch-sm.svg')
