"""에듀팜 「초록친구」(edufarm) — 보상 기반 행동유도 서비스 고리.

  edufarm-arch.svg / -arch-sm.svg
      아이: 식물 키우기 → 돌봄 → 스마트팜(투명 재배함 · 3D 프린팅 하우징 · 센서 · 디스플레이) → 초록친구 앱(관제 · 추적 →
      화분 캐릭터 성장: 빈 화분 → 새싹 → 잎 → 열매 → 보상) → 행동유도 → 성취감 → 꾸준한 행동(점선)으로 다시 식물 키우기.
      기르는 과정은 타임랩스 영상 → 추억으로 간직. 아래 꼬리표: 2026 호남 · 제주권 기술창업 메이커톤 대상 · 3일 제작.

사실의 근거: 부스 배너 · 사진(public/media/projects/edufarm/01.webp: 아이디어 명칭 · 설명, 재배함 시제품, 노트북 화면의 화분 캐릭터 단계),
상장(award-2026-09-04.webp), src/data/projects.json(story · metrics), briefs.json.
센서 종류 · 보드 · 통신 방식 · 보상 규칙 · 타임랩스 촬영 장치는 기록이 없어 그리지 않는다.
아이콘(아이 · 재배함 · 화분)은 기호일 뿐 시제품 · 앱 화면의 실제 모양이 아니다.
"""
import math
from matplotlib.patches import Circle, Polygon, Ellipse, PathPatch
from matplotlib.path import Path
from matplotlib.lines import Line2D
import kit
from kit import INK, INK2, MUTE, LINE, TINT

WHITE = '#FFFDF9'
S, Hn, B, P, N = 'sage', 'honey', 'blue', 'plum', 'stone'
FRUIT = '#D04E2D'
SOIL = '#8A6A52'
STAGES = ['빈 화분', '새싹', '잎', '열매']


# ── 조각 ────────────────────────────────────────────────────────────────────────────────
def frame(ax, x, y, w, h, title, tint, size=17, inline=None, inline_size=13.5):
    kit.module(ax, x, y, w, h, title, tint, size=size)
    if inline:
        kit.text(ax, x + 18 + kit.width(title, size, 700) + 10, y + 14 + size, inline, inline_size, 500, MUTE)


def seg(ax, pts, color=INK2, lw=1.4, ls='-', z=4):
    xs, ys = zip(*pts)
    ax.add_line(Line2D(xs, ys, color=color, lw=lw * kit.PT, ls=ls, zorder=z, solid_capstyle='round', dash_capstyle='butt'))


def leaf(ax, cx, cy, w, ang, fc, ec, z=6):
    ax.add_patch(Ellipse((cx, cy), w, w * .48, angle=ang, fc=fc, ec=ec, lw=.9 * kit.PT, zorder=z))


def pot(ax, cx, base, w, stage, z=5):
    """화분 — stage 0 빈 화분 · 1 새싹 · 2 잎 · 3 열매"""
    sg = TINT['sage']
    h = w * .62
    top = base - h
    ax.add_patch(Polygon([(cx - w / 2, top), (cx + w / 2, top), (cx + w * .36, base), (cx - w * .36, base)], closed=True,
                         fc='#E9BE8C', ec=TINT['honey'][0], lw=1.2 * kit.PT, zorder=z))
    kit.rbox(ax, cx - w * .56, top - w * .14, w * 1.12, w * .16, r=2, fc='#EED0AE', ec=TINT['honey'][0], lw=1.2, z=z + .1)
    # 얼굴(웃는 화분 캐릭터)
    for k in (-1, 1):
        ax.add_patch(Circle((cx + k * w * .14, top + h * .4), w * .035, fc=INK, ec='none', zorder=z + .2))
    ax.add_patch(PathPatch(Path([(cx - w * .08, top + h * .58), (cx, top + h * .68), (cx + w * .08, top + h * .58)],
                                [Path.MOVETO, Path.CURVE3, Path.CURVE3]), fc='none', ec=INK, lw=1.0 * kit.PT, zorder=z + .2))
    st = top - w * .14
    if stage == 0:
        return
    if stage == 1:
        seg(ax, [(cx, st), (cx, st - w * .26)], sg[0], 1.6, z=z)
        leaf(ax, cx - w * .12, st - w * .27, w * .26, 25, sg[2], sg[0])
        leaf(ax, cx + w * .12, st - w * .27, w * .26, -25, sg[2], sg[0])
        return
    seg(ax, [(cx, st), (cx, st - w * .5)], sg[0], 1.6, z=z)
    for k, (dx, dy, a) in enumerate(((-.17, .2, 25), (.17, .26, -25), (-.18, .44, 30), (.18, .5, -30), (0, .62, 90))):
        leaf(ax, cx + dx * w, st - dy * w, w * .32, a, sg[2] if stage == 2 else '#B9D3A8', sg[0])
    if stage == 3:
        for dx, dy in ((-.2, .32), (.22, .4), (.04, .2)):
            ax.add_patch(Circle((cx + dx * w, st - dy * w), w * .075, fc=FRUIT, ec='#9E3A20', lw=.8 * kit.PT, zorder=z + 1))


def terrarium(ax, cx, cy, w, z=5):
    """투명 재배함 기호 — 위 하우징(디스플레이) + 투명 통 + 흙 + 식물"""
    h = w * .66
    x0, y0 = cx - w / 2, cy - h / 2
    kit.rbox(ax, x0 - 3, y0, w + 6, h * .18, r=3, fc='#F1E6D2', ec=INK2, lw=1.2, z=z + .2)
    kit.rbox(ax, x0 + w * .72, y0 + h * .2, w * .16, h * .16, r=1.5, fc=INK, ec='none', lw=0, z=z + .3)
    kit.rbox(ax, x0, y0 + h * .18, w, h * .82, r=3, fc='#EAF1F5', ec=TINT['blue'][0], lw=1.2, z=z)
    kit.rbox(ax, x0 + 2, y0 + h * .72, w - 4, h * .26, r=2, fc=SOIL, ec='none', lw=0, z=z + .1)
    sg = TINT['sage']
    for dx, r in ((.28, .11), (.52, .14), (.74, .1)):
        ax.add_patch(Circle((x0 + w * dx, y0 + h * .7), w * r, fc=sg[0] if r > .12 else '#6FA063', ec='none', zorder=z + .2))


def child(ax, cx, cy, s, z=5):
    """아이 기호 — 머리 + 몸"""
    hn = TINT['honey']
    ax.add_patch(Circle((cx, cy - s * .34), s * .2, fc='#EED0AE', ec=hn[0], lw=1.3 * kit.PT, zorder=z))
    kit.rbox(ax, cx - s * .3, cy - s * .08, s * .6, s * .52, r=s * .22, fc='#EED0AE', ec=hn[0], lw=1.3, z=z)


# ── 넓은 그림 ───────────────────────────────────────────────────────────────────────────
def arch_wide():
    W, H = 1100, 540
    fig, ax = kit.canvas(W, H)
    ms, ss = 15, 13.5
    BE, HE, NE, SE, PE = (TINT[t][0] for t in (B, Hn, N, S, P))
    yl = 442                                  # 보상 → 성취감 흐름 높이

    # 아이
    frame(ax, 16, 16, 212, 508, '아이', Hn)
    k1 = (36, 66, 172, 76)
    kit.block(ax, *k1, [('식물 키우기', 17, 700, INK), ('정서발달에 도움', ss, 500, INK2)], Hn)
    k2 = (36, yl - 36, 172, 72)
    kit.block(ax, *k2, [('성취감', 17, 700, INK)], Hn)
    xk = 72
    seg(ax, [(xk, k2[1]), (xk, k1[1] + k1[3] + 12)], HE, 1.8, ls=(0, (5, 4)))
    kit.arrow(ax, [(xk, k1[1] + k1[3] + 12), (xk, k1[1] + k1[3])], color=HE, lw=1.8)
    child(ax, 150, 262, 70)
    kit.text(ax, 150, 318, '꾸준한 행동', ms, 700, HE, ha='center')

    # 스마트팜
    fx, fw = 308, 262
    frame(ax, fx, 16, fw, 236, '스마트팜', S)
    f1 = (fx + 20, 62, fw - 40, 92)
    kit.rbox(ax, *f1, r=8, fc=TINT[S][2], ec=SE, lw=1.3, z=3)
    terrarium(ax, f1[0] + 54, f1[1] + 48, 72)
    kit.text(ax, f1[0] + 104, f1[1] + 52, '투명 재배함', 17, 700, INK)
    kit.block(ax, fx + 20, 166, fw - 40, 30, [('3D 프린팅 하우징', ms, 600, INK)], S, solid=False)
    kit.block(ax, fx + 20, 204, fw - 40, 30, [('센서 · 디스플레이', ms, 600, INK)], S, solid=False)
    kit.arrow(ax, [(k1[0] + k1[2], 104), (f1[0], 104)])
    kit.text(ax, (k1[0] + k1[2] + f1[0]) / 2, 94, '돌봄', ss, 700, INK2, ha='center')

    # 기록
    r0, r1 = 300, 402
    frame(ax, fx, r0, fw, r1 - r0, '기록', P)
    t1 = (fx + 20, r0 + 40, 100, 50)
    kit.block(ax, *t1, [('타임랩스', ms, 700, INK), ('영상', ms, 700, INK)], P)
    t2 = (fx + fw - 20 - 100, r0 + 40, 100, 50)
    kit.block(ax, *t2, [('추억으로', ms, 700, INK), ('간직', ms, 700, INK)], P, solid=False)
    kit.arrow(ax, [(t1[0] + t1[2], t1[1] + 25), (t2[0], t1[1] + 25)])
    xt = t1[0] + t1[2] / 2
    kit.arrow(ax, [(xt, 252 - 18), (xt, t1[1])], color=PE)
    kit.text(ax, xt + 12, (252 + r0) / 2 + 5, '기르는 과정', ss, 700, PE)

    # 초록친구 앱
    ax0 = 650
    frame(ax, ax0, 16, 1084 - ax0, 508, '초록친구 앱', B, inline='보상기반 행동유도 아동교육 앱')
    a1 = (ax0 + 20, 66, 1084 - ax0 - 40, 76)
    kit.block(ax, *a1, [('관제 · 추적', 17, 700, INK), ('스마트팜과 앱으로', ss, 500, INK2)], B)
    kit.arrow(ax, [(f1[0] + f1[2], 104), (a1[0], 104)])
    a2 = (ax0 + 20, 178, a1[2], 190)
    kit.rbox(ax, *a2, r=8, fc=WHITE, ec=BE, lw=1.3, z=3)
    kit.text(ax, a2[0] + a2[2] / 2, a2[1] + 28, '화분 캐릭터가 자라는 화면', ms, 700, INK, ha='center')
    n = 4
    step = (a2[2] - 40) / n
    for i in range(n):
        cx = a2[0] + 20 + step * (i + .5)
        pot(ax, cx, a2[1] + 146, 52, i)
        kit.text(ax, cx, a2[1] + 176, STAGES[i], ss, 600, INK2, ha='center')
        if i:
            kit.text(ax, cx - step / 2, a2[1] + 128, '→', ms, 600, MUTE, ha='center')
    kit.arrow(ax, [(a1[0] + a1[2] / 2, a1[1] + a1[3]), (a1[0] + a1[2] / 2, a2[1])])
    a3 = (ax0 + 20, yl - 36, a1[2], 72)
    kit.block(ax, *a3, [('보상', 17, 700, INK), ('성취감을 주는 보상 제공', ss, 500, INK2)], B)
    kit.arrow(ax, [(a1[0] + a1[2] / 2, a2[1] + a2[3]), (a1[0] + a1[2] / 2, a3[1])])

    # 보상 → 성취감
    kit.arrow(ax, [(a3[0], yl), (k2[0] + k2[2], yl)], color=HE, lw=2)
    kit.text(ax, (k2[0] + k2[2] + a3[0]) / 2, yl - 12, '행동유도', ms, 700, HE, ha='center')
    kit.tag(ax, (k2[0] + k2[2] + a3[0]) / 2, 500, '2026 호남 · 제주권 기술창업 메이커톤 대상 · 3일 제작', ss)
    return fig


# ── 휴대폰 세로 ─────────────────────────────────────────────────────────────────────────
def arch_phone():
    W, H = 360, 600
    fig, ax = kit.canvas(W, H)
    ms, ss, ts = 14, 12.5, 16
    L, R = 12, 334                       # 오른쪽 334 ~ 352는 보상 → 성취감 되돌림 길
    IL, IR = 26, 320
    lane = 346
    BE, HE, NE, SE, PE = (TINT[t][0] for t in (B, Hn, N, S, P))
    G = 28

    # 아이
    y1 = 8
    frame(ax, L, y1, R - L, 94, '아이', Hn, size=ts)
    k1 = (IL, y1 + 38, 112, 44)
    kit.block(ax, *k1, [('식물 키우기', ms, 700, INK), ('정서발달에 도움', ss, 500, INK2)], Hn)
    k2 = (IR - 92, y1 + 38, 92, 44)
    kit.block(ax, *k2, [('성취감', 15, 700, INK)], Hn)
    yk = k1[1] + 22
    seg(ax, [(k2[0], yk), (k1[0] + k1[2] + 12, yk)], HE, 1.6, ls=(0, (5, 4)))
    kit.arrow(ax, [(k1[0] + k1[2] + 12, yk), (k1[0] + k1[2], yk)], color=HE, lw=1.6, head=7)
    kit.text(ax, (k1[0] + k1[2] + k2[0]) / 2, yk - 8, '꾸준한 행동', ss, 700, HE, ha='center')

    # 스마트팜 · 기록
    y2 = y1 + 94 + G
    fw = 204
    ph2 = 126
    frame(ax, L, y2, fw, ph2, '스마트팜', S, size=ts)
    f1 = (IL, y2 + 36, fw - 28, 78)
    kit.rbox(ax, *f1, r=8, fc=TINT[S][2], ec=SE, lw=1.2, z=3)
    terrarium(ax, f1[0] + 26, f1[1] + 40, 36)
    kit.text(ax, f1[0] + 54, f1[1] + 24, '투명 재배함', ms, 700, INK)
    kit.text(ax, f1[0] + 54, f1[1] + 46, '3D 프린팅 하우징', ss, 500, INK2)
    kit.text(ax, f1[0] + 54, f1[1] + 65, '센서 · 디스플레이', ss, 500, INK2)
    xk = k1[0] + 94
    kit.arrow(ax, [(xk, k1[1] + k1[3]), (xk, f1[1])], head=7)
    kit.text(ax, xk + 8, y2 - 9, '돌봄', ss, 700, INK2)
    rx = L + fw + 10
    frame(ax, rx, y2, R - rx, ph2, '기록', P, size=ts)
    t1 = (rx + 10, y2 + 36, R - rx - 20, 32)
    kit.block(ax, *t1, [('타임랩스 영상', ss, 700, INK)], P)
    t2 = (rx + 10, y2 + 82, R - rx - 20, 32)
    kit.block(ax, *t2, [('추억으로 간직', ss, 700, INK)], P, solid=False)
    kit.arrow(ax, [(t1[0] + t1[2] / 2, t1[1] + t1[3]), (t1[0] + t1[2] / 2, t2[1])], head=6)
    kit.arrow(ax, [(f1[0] + f1[2], t1[1] + 16), (t1[0], t1[1] + 16)], color=PE, head=6)

    # 초록친구 앱
    y3 = y2 + ph2 + G
    ph3 = H - 8 - 34 - y3
    frame(ax, L, y3, R - L, ph3, '초록친구 앱', B, size=ts)
    a1 = (IL, y3 + 36, IR - IL, 34)
    kit.block(ax, *a1, [('관제 · 추적', ms, 700, INK)], B)
    xa = f1[0] + 120
    kit.arrow(ax, [(xa, f1[1] + f1[3]), (xa, a1[1])], head=7)
    a2 = (IL, a1[1] + a1[3] + 14, IR - IL, 118)
    kit.rbox(ax, *a2, r=8, fc=WHITE, ec=BE, lw=1.2, z=3)
    kit.text(ax, a2[0] + a2[2] / 2, a2[1] + 22, '화분 캐릭터가 자라는 화면', ms, 700, INK, ha='center')
    step = (a2[2] - 16) / 4
    for i in range(4):
        cx = a2[0] + 8 + step * (i + .5)
        pot(ax, cx, a2[1] + 88, 34, i)
        kit.text(ax, cx, a2[1] + 108, STAGES[i], ss, 600, INK2, ha='center')
    kit.arrow(ax, [(180, a1[1] + a1[3]), (180, a2[1])], head=7)
    a3 = (IL, a2[1] + a2[3] + 14, IR - IL, 36)
    kit.block(ax, *a3, [('보상', 15, 700, INK)], B)
    kit.arrow(ax, [(180, a2[1] + a2[3]), (180, a3[1])], head=7)
    # 보상 → 성취감(오른쪽 길)
    yb = a3[1] + 18
    kit.arrow(ax, [(a3[0] + a3[2], yb), (lane, yb), (lane, k2[1] + 22 + 0), (k2[0] + k2[2], k2[1] + 22)], color=HE, lw=1.8, head=7)
    kit.text(ax, lane - 6, y3 - 9, '행동유도', ss, 700, HE, ha='right')
    kit.tag(ax, W / 2 - 8, H - 21, '메이커톤 대상 · 3일 제작', ss)
    return fig


def build():
    kit.save(arch_wide(), 'edufarm-arch.svg')
    kit.save(arch_phone(), 'edufarm-arch-sm.svg')
