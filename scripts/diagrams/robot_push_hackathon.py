"""로봇 밀어내기 해커톤 로봇(robot-push-hackathon) — 조작 · 전장 · 기구 · 미션 시스템 구조도.

  robot-push-hackathon-arch.svg / -arch-sm.svg
    조작(사용자 → 앱 기반 조작) —사용자 명령→ 전장(전원 —전원 배선→ 제어 보드 —모터 제어→ 모터)
    —구동→ 기구(바퀴 주행 · 리프트 · 집게(클램핑), 3D 모델링) → 미션(상대 로봇 밀어내기 · 최우수상)
    ① 기구의 하중 · 구동 조건 → 모터 선택 · 전원 설계(되돌아가는 점선)
    ② 통합 점검: 전원 배선 안정성 · 부품 간 간섭 · 제어 명령과 실제 동작 일치

사실의 근거: briefs.json robot-push-hackathon(problem · solution · results · tech.env · tech.pipeline · tech.deep),
Notion 해커톤 항목('설계·구현' · '통합 과정과 학습')과 2023 연도 페이지(로봇 밀어내기 · 리프트 · 집게 · 직관적인 조작),
상장(2023.12.10 · 최우수상 · SW중심대학사업단장상 · 4명). 앱과 보드 사이 통신 방식 · 보드 · 모터 종류 · PWM · PID ·
H-브리지(구현 후보로만 기록) · 경기 수치는 그리지 않는다. 미션 칸의 두 로봇 그림은 과제를 나타내는 기호일 뿐이다.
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


def frame(ax, x, y, w, h, title, tint, sub=None, size=18, sub_size=13.5):
    kit.module(ax, x, y, w, h, title, TINT_NAME[tint], size=size)
    if sub:
        kit.text(ax, x + 18 + kit.width(title, size, 700) + 9, y + 14 + size, sub, sub_size, 500, MUTE)


TINT_NAME = {SAGE: 'sage', HONEY: 'honey', BLUE: 'blue', PLUM: 'plum', STONE: 'stone'}


def two(main, sub=None, ms=15, ss=13.5, mw=600):
    rows = [(main, ms, mw, INK)]
    if sub:
        rows.append((sub, ss, 500, INK2))
    return rows


def label(ax, cx, cy, s, size=13.5, color=INK2, ha='center', weight=600):
    kit.text(ax, cx, ink_base([(s, size, weight, None)], cy), s, size, weight, color, ha=ha)


def badge(ax, cx, cy, s, color, r=11, size=13.5):
    ax.add_patch(Circle((cx, cy), r, fc=color, ec='none', zorder=7))
    kit.text(ax, cx, ink_base([(s, size, 700, None)], cy), s, size, 700, WHITE, ha='center', z=8)


def chip(ax, x, y, s, tint, size=13.5, h=30, pad=11, solid=True):
    edge, bg, fill = tint
    w = kit.width(s, size, 600) + 2 * pad
    kit.rbox(ax, x, y, w, h, r=h / 2, fc=fill if solid else WHITE, ec=edge, lw=1.0, z=5)
    kit.text(ax, x + w / 2, ink_base([(s, size, 600, None)], y + h / 2), s, size, 600, INK, ha='center', z=6)
    return w


def pill(ax, cx, cy, s, size=13.5, fc=INK, color=WHITE, weight=600, padx=10):
    tw = kit.width(s, size, weight)
    h = size + 16
    kit.rbox(ax, cx - tw / 2 - padx, cy - h / 2, tw + 2 * padx, h, r=h / 2, fc=fc, ec='none', lw=0, z=7)
    kit.text(ax, cx, ink_base([(s, size, weight, None)], cy), s, size, weight, color, ha='center', z=8)
    return tw + 2 * padx


def arena(ax, x, y, w, h, s=1.0):
    """미션 기호 — 경기장 안에서 우리 로봇(보라)이 상대 로봇을 바깥쪽으로 미는 모습"""
    kit.rbox(ax, x, y, w, h, r=10, fc=WHITE, ec=INK2, lw=1.2, z=3)
    cy = y + h / 2
    rw, rh = 34 * s, 26 * s
    ox = x + w * .36
    tx = ox + rw + 2
    for bx, fc, ec in ((ox, PLUM[2], PLUM[0]), (tx, STONE[2], INK2)):
        for wx in (bx + 5 * s, bx + rw - 13 * s):          # 바퀴
            kit.rbox(ax, wx, cy - rh / 2 - 4 * s, 8 * s, rh + 8 * s, r=2, fc=INK2, ec='none', lw=0, z=3.9)
        kit.rbox(ax, bx, cy - rh / 2, rw, rh, r=5, fc=fc, ec=ec, lw=1.4, z=4)
    kit.arrow(ax, [(ox - 30 * s, cy), (ox - 7, cy)], color=PLUM[0], lw=1.9, head=8)
    seg(ax, [(tx + rw + 6, cy), (x + w + 14 * s, cy)], color=MUTE, lw=1.4, ls=(0, (3, 3)), z=4.5)
    head(ax, (x + w, cy), (x + w + 16 * s, cy), color=MUTE, size=7, z=4.6)


# ── 넓은 그림 ───────────────────────────────────────────────────────────────────────────
def arch():
    W, H = 1100, 520
    fig, ax = kit.canvas(W, H)
    ms, ss = 15, 13.5
    top, bot = 16, 392
    A = (16, 170); B = (272, 328); C = (672, 190); D = (902, 182)
    frame(ax, A[0], top, A[1], bot - top, '조작', BLUE, 'INTERFACE')
    frame(ax, B[0], top, B[1], bot - top, '전장', HONEY, 'ELECTRICAL')
    frame(ax, C[0], top, C[1], bot - top, '기구', SAGE, 'MECHANISM')
    frame(ax, D[0], top, D[1], bot - top, '미션', PLUM, 'MISSION')
    Y = 242                                  # 흐름 줄 가운데

    # ── A 조작: 사용자 → 앱 기반 조작
    ax0, aw = A[0] + 18, A[1] - 36
    ub = (ax0 + 22, 126, aw - 44, 44)
    kit.block(ax, *ub, ['사용자'], 'stone', solid=False)
    kit.arrow(ax, [(ax0 + aw / 2, ub[1] + ub[3]), (ax0 + aw / 2, Y - 30)])
    kit.block(ax, ax0, Y - 30, aw, 60, two('앱 기반 조작', '직관적인 조작'), 'blue')

    # ── B 전장: 전원 → (전원 배선) → 제어 보드 · 모터
    bx0, bw = B[0] + 18, B[1] - 36
    pb = (bx0, 104, bw, 46)
    kit.block(ax, *pb, ['전원'], 'honey', solid=False)
    cbw, mw = 104, 84
    cb = (bx0, Y - 28, cbw, 56)
    mo = (bx0 + bw - mw, Y - 28, mw, 56)
    kit.block(ax, *cb, ['제어 보드'], 'honey')
    kit.block(ax, *mo, ['모터'], 'honey')
    for bx in (cb, mo):
        kit.arrow(ax, [(bx[0] + bx[2] / 2, pb[1] + pb[3]), (bx[0] + bx[2] / 2, bx[1])])
    label(ax, (cb[0] + cb[2] / 2 + mo[0] + mo[2] / 2) / 2, (pb[1] + pb[3] + cb[1]) / 2, '전원 배선')
    kit.arrow(ax, [(cb[0] + cbw, Y), (mo[0], Y)])
    gx = (cb[0] + cbw + mo[0]) / 2
    label(ax, gx, Y - 15, '모터 제어', size=ms)
    label(ax, gx, Y + 17, '주행 · 기구 동작', weight=500)

    # A → B: 사용자 명령
    kit.arrow(ax, [(ax0 + aw, Y), (cb[0], Y)])
    label(ax, (A[0] + A[1] + B[0]) / 2, Y - 15, '사용자 명령')

    # ── C 기구: 3D 모델링 · 바퀴 주행 / 리프트 / 집게(클램핑)
    cx0, cw = C[0] + 18, C[1] - 36
    pill(ax, cx0 + kit.width('3D 모델링', ss, 600) / 2 + 10, 82, '3D 모델링', ss, fc=SAGE[0])
    rows = [('바퀴 주행', '이동'), ('리프트', '들어 올리기'), ('집게 (클램핑)', '고정')]
    bh, gap = 56, 22
    ys = [Y - bh / 2 - (bh + gap), Y - bh / 2, Y + bh / 2 + gap]
    for (m, s_), y in zip(rows, ys):
        kit.block(ax, cx0, y, cw, bh, two(m, s_), 'sage')
    # B 모터 → C (구동): 갈래
    jx = (B[0] + B[1] + C[0]) / 2 + 14
    seg(ax, [(mo[0] + mw, Y), (jx, Y)])
    seg(ax, [(jx, ys[0] + bh / 2), (jx, ys[2] + bh / 2)])
    for y in ys:
        kit.arrow(ax, [(jx, y + bh / 2), (cx0, y + bh / 2)])
    label(ax, (B[0] + B[1] + jx) / 2, Y - 15, '구동')
    # C → D: 모음
    kx = (C[0] + C[1] + D[0]) / 2
    for y in ys:
        seg(ax, [(cx0 + cw, y + bh / 2), (kx, y + bh / 2)])
    seg(ax, [(kx, ys[0] + bh / 2), (kx, ys[2] + bh / 2)])

    # ── D 미션: 상대 로봇 밀어내기 + 결과
    dx0, dw = D[0] + 18, D[1] - 36
    arena(ax, dx0, 90, dw - 24, 84)
    mb = (dx0, Y - 30, dw, 60)
    kit.block(ax, *mb, [('상대 로봇', 16, 700, INK), ('밀어내기', 16, 700, INK)], 'plum')
    kit.arrow(ax, [(kx, Y), (dx0, Y)])
    rb = (dx0, 296, dw, 80)
    kit.rbox(ax, *rb, r=10, fc=INK, ec='none', lw=0, z=3)
    kit.lines(ax, rb[0] + dw / 2, rb[1] + rb[3] / 2, [('최우수상', 17, 700, WHITE), ('SW중심대학사업단장상', ss, 500, '#EADFD3'),
                                                     ('2023.12.10 · 4인 팀', ss, 500, '#EADFD3')], lh=1.32)
    kit.arrow(ax, [(dx0 + dw / 2, mb[1] + mb[3]), (dx0 + dw / 2, rb[1])])

    # ① 하중 · 구동 조건 → 모터 선택 · 전원 설계 (C → B, 되돌아가는 점선)
    ry = 416
    c_out, b_in = C[0] + C[1] / 2 + 20, B[0] + B[1] / 2 - 20
    lab = '하중 · 구동 조건 → 모터 선택 · 전원 설계'
    lw_ = 24 + 8 + kit.width(lab, ss, 600)
    mid = (c_out + b_in) / 2
    l0, l1 = mid - lw_ / 2, mid + lw_ / 2
    seg(ax, [(c_out, bot), (c_out, ry), (l1 + 12, ry)], color=HONEY[0], lw=1.6, ls=DASH)
    seg(ax, [(l0 - 12, ry), (b_in, ry), (b_in, bot + 9)], color=HONEY[0], lw=1.6, ls=DASH)
    head(ax, (b_in, ry), (b_in, bot), color=HONEY[0])
    badge(ax, l0 + 11, ry, '1', HONEY[0])
    label(ax, l0 + 30, ry, lab, ha='left')

    # ② 통합 점검 — 바닥 띠
    edge, bg, fill = STONE
    b0, bh2 = 440, 62
    kit.rbox(ax, 16, b0, W - 32, bh2, r=12, fc=bg, ec=edge, lw=1.3, z=1)
    cyb = b0 + bh2 / 2
    badge(ax, 16 + 18 + 11, cyb, '2', INK2)
    tw = kit.width('통합 점검', ms, 700)
    label(ax, 16 + 18 + 30, cyb, '통합 점검', size=ms, color=INK, ha='left', weight=700)
    label(ax, 16 + 18 + 30 + tw + 10, cyb, '한 로봇으로 묶으며 함께 점검', color=MUTE, ha='left', weight=500)
    items = ['전원 배선 안정성', '부품 간 간섭', '제어 명령과 실제 동작 일치']
    ws = [kit.width(s, ss, 600) + 22 for s in items]
    x = W - 16 - 18 - sum(ws) - 10 * (len(items) - 1)
    for s, w in zip(items, ws):
        chip(ax, x, cyb - 15, s, STONE, size=ss, h=30)
        x += w + 10
    return fig


# ── 휴대폰 세로 ─────────────────────────────────────────────────────────────────────────
def arch_sm():
    W = 360
    ms, ss, ts = 14, 12.5, 16
    L, R = 16, 344
    IX, IR = L + 14, R - 14

    def mod(y, h, title, tint, sub=None):
        frame(ax, L, y, R - L, h, title, tint, sub, size=ts, sub_size=ss)
    a0 = 3; a1 = a0 + 80
    b0 = a1 + 26; b1 = b0 + 172
    c0 = b1 + 46; c1 = c0 + 98
    d0 = c1 + 24; d1 = d0 + 130
    e0 = d1 + 10; e1 = e0 + 84
    H = e1 + 3
    fig, ax = kit.canvas(W, H)
    RC0 = IX + 150                       # B 오른쪽 열(제어 보드 · 모터)
    RCC = (RC0 + IR) / 2

    # A 조작
    mod(a0, a1 - a0, '조작', BLUE, 'INTERFACE')
    ab = (IX, a0 + 40, IR - IX, 30)
    edge, bg, fill = BLUE
    kit.rbox(ax, *ab, r=8, fc=fill, ec=edge, lw=1.3, z=3)
    run = [('사용자 → ', ss, 500, INK2), ('앱 기반 조작', ms, 600, INK), (' · 직관적인 조작', ss, 500, INK2)]
    kit.say(ax, ab[0] + ab[2] / 2, ink_base(run, ab[1] + 15), run, ha='center', z=6)

    # B 전장: 전원(왼쪽) → 제어 보드 · 모터(오른쪽 열), 제어 보드 ↓ 모터
    mod(b0, b1 - b0, '전장', HONEY, 'ELECTRICAL')
    r1 = b0 + 42
    bh, gap = 40, 40
    r2 = r1 + bh + gap
    cb = (RC0, r1, IR - RC0, bh)
    mo = (RC0, r2, IR - RC0, bh)
    pb = (IX, r1, 80, r2 + bh - r1)
    kit.block(ax, *pb, ['전원'], 'honey', size=ms, solid=False)
    kit.block(ax, *cb, ['제어 보드'], 'honey', size=ms)
    kit.block(ax, *mo, ['모터'], 'honey', size=ms)
    for y in (r1 + bh / 2, r2 + bh / 2):
        kit.arrow(ax, [(pb[0] + pb[2], y), (RC0, y)], head=7)
    label(ax, (pb[0] + pb[2] + RC0) / 2, (r1 + r2 + bh) / 2, '전원 배선', size=ss)
    vx = RC0 + 22
    kit.arrow(ax, [(vx, r1 + bh), (vx, r2)], head=7)
    label(ax, vx + 10, r1 + bh + 12, '모터 제어', size=ss, ha='left')
    label(ax, vx + 10, r1 + bh + 29, '주행 · 기구 동작', size=ss, ha='left', weight=500)
    # A → B: 사용자 명령
    kit.arrow(ax, [(RCC, ab[1] + ab[3]), (RCC, r1)], head=7)
    label(ax, RCC - 9, (a1 + b0) / 2, '사용자 명령', size=ss, ha='right')

    # C 기구
    mod(c0, c1 - c0, '기구', SAGE, 'MECHANISM')
    tx = L + 18 + kit.width('기구', ts, 700) + 9 + kit.width('MECHANISM', ss, 500) + 12
    pw = kit.width('3D 모델링', ss, 600) + 20
    pill(ax, tx + pw / 2, c0 + 13 + ts - 6, '3D 모델링', ss, fc=SAGE[0])
    items = [('바퀴 주행', '이동'), ('리프트', '들어 올리기'), ('집게 (클램핑)', '고정')]
    ws = [max(kit.width(m, ms, 600), kit.width(s_, ss, 500)) + 18 for m, s_ in items]
    g = (IR - IX - sum(ws)) / 2
    x = IX
    cxs = []
    for (m, s_), w in zip(items, ws):
        kit.block(ax, x, c0 + 40, w, 48, two(m, s_, ms, ss), 'sage', size=ms)
        cxs.append((x, w))
        x += w + g
    # B 모터 → C (구동)
    gx_ = RCC + 20
    kit.arrow(ax, [(gx_, r2 + bh), (gx_, c0)], head=7)
    label(ax, gx_ + 9, (b1 + c0) / 2, '구동', size=ss, ha='left')
    # ① C → B (되돌아가는 점선) + 두 줄 설명
    lx = IX + 18
    seg(ax, [(lx, c0), (lx, b1 + 7)], color=HONEY[0], lw=1.5, ls=DASH)
    head(ax, (lx, c0), (lx, b1), color=HONEY[0], size=7)
    badge(ax, lx + 20, b1 + 14, '1', HONEY[0], r=9, size=12.5)
    kit.text(ax, lx + 35, ink_base([('하중', ss, 600, None)], b1 + 14), '하중 · 구동 조건 →', ss, 600, INK2)
    kit.text(ax, lx + 35, ink_base([('하중', ss, 600, None)], b1 + 32), '모터 선택 · 전원 설계', ss, 600, INK2)

    # D 미션
    mod(d0, d1 - d0, '미션', PLUM, 'MISSION')
    mx = cxs[1][0] + cxs[1][1] / 2
    jy = c1 + 11                        # 세 기구 상자가 모이는 줄(모듈 사이 틈)
    for x0_, w0_ in cxs:
        seg(ax, [(x0_ + w0_ / 2, c0 + 88), (x0_ + w0_ / 2, jy)])
    seg(ax, [(cxs[0][0] + cxs[0][1] / 2, jy), (cxs[2][0] + cxs[2][1] / 2, jy)])
    kit.arrow(ax, [(mx, jy), (mx, d0 + 40)], head=7)
    mb = (IX, d0 + 40, IR - IX, 32)
    kit.block(ax, *mb, [('상대 로봇 밀어내기', 15, 700, INK)], 'plum')
    rb = (IX, mb[1] + mb[3] + 8, IR - IX, 48)
    kit.rbox(ax, *rb, r=8, fc=INK, ec='none', lw=0, z=3)
    kit.lines(ax, rb[0] + rb[2] / 2, rb[1] + rb[3] / 2, [('최우수상 · SW중심대학사업단장상', 14, 700, WHITE),
                                                        ('2023.12.10 · 4인 팀', ss, 500, '#EADFD3')], lh=1.28)

    # ② 통합 점검
    edge, bg, fill = STONE
    kit.rbox(ax, L, e0, R - L, e1 - e0, r=12, fc=bg, ec=edge, lw=1.3, z=1)
    y1 = e0 + 10
    badge(ax, IX + 9, y1 + 14, '2', INK2, r=9, size=12.5)
    label(ax, IX + 24, y1 + 14, '통합 점검', size=15, color=INK, ha='left', weight=700)
    x = IX + 24 + kit.width('통합 점검', 15, 700) + 12
    x0c = x
    for s_ in ('전원 배선 안정성', '부품 간 간섭'):
        x += chip(ax, x, y1, s_, STONE, size=ss, h=28, pad=10) + 6
    chip(ax, x0c, y1 + 36, '제어 명령과 실제 동작 일치', STONE, size=ss, h=28, pad=10)
    return fig


def build():
    kit.save(arch(), 'robot-push-hackathon-arch.svg')
    kit.save(arch_sm(), 'robot-push-hackathon-arch-sm.svg')


if __name__ == '__main__':
    kit.start()
    build()
