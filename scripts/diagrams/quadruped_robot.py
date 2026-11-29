"""4족보행 로봇(quadruped-robot) — 조립 완료 단계 · 보행 제어 설계 후보 · 다음 검증 단계.

  quadruped-robot-arch.svg / -arch-sm.svg
    BUILD · 조립 완료(실선): 3D 출력 프레임 + 소형 서보모터 → 몸체 · 네 다리 조립 → 네 다리로 서기
    CONTROL · 설계 후보(점선): 트롯(trot) 보행 → 위상 · 보폭 · 발끝 궤적 → 역기구학 → 관절 PID → 서보모터(측정각 되먹임),
                              몸체 자세 안정화(IMU 피드백 · MPC 검토)
    PLAN · 다음 단계(점선): 과제 정의 → 목표 사양 → 하드웨어 구성(① 설계 기준) → 제어 · 검증 계획 → 시뮬레이션 → 저속 · 무부하 시험

사실의 근거: briefs.json quadruped-robot(solution · results · next · tech.pipeline · tech.deep)과 Notion 항목의
'관련 기술자료'(트롯 · 역기구학 · PID · IMU/MPC는 구현 결과가 아니라 설계 후보) · '다음 기획 단계' 4가지.
서보 개수 · 다리당 자유도 · 제어 보드 · 게인 · 시험 결과는 기록이 없어 그리지 않는다.
로봇 그림(몸체와 갈고리형 네 다리)은 사진 01의 모양을 옮긴 기호일 뿐 관절 수를 나타내지 않는다.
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
SAGE, HONEY, PLUM = TINT['sage'], TINT['honey'], TINT['plum']


# ── 조각 ────────────────────────────────────────────────────────────────────────────────
def ink_base(runs, cy):
    """한 줄 글(runs)의 잉크 위아래 가운데가 cy에 오도록 하는 글 아랫줄 y"""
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


def frame(ax, x, y, w, h, title, tint, size=18, solid=False, ty=None):
    """모듈 — solid면 실선 테두리(완료), 아니면 점선(설계 후보 · 계획). 이름은 왼쪽 위 안쪽 굵게"""
    edge, bg, _ = tint
    kit.rbox(ax, x, y, w, h, r=16, fc=bg, ec=edge, lw=1.9 if solid else 1.6, ls='-' if solid else DASH, z=1)
    kit.text(ax, x + 18, ty if ty else y + 14 + size, title, size, 700, INK)


def box(ax, x, y, w, h, rows, tint, dashed=True, fill=False, size=15, lw=1.4):
    """상자 + 가운데 글. dashed = 설계 후보 · 계획(흰 바탕 점선), 아니면 실선"""
    edge, bg, fc = tint
    kit.rbox(ax, x, y, w, h, r=8, fc=fc if fill else WHITE, ec=edge, lw=lw, ls=DASH if dashed else '-', z=3)
    kit.lines(ax, x + w / 2, y + h / 2, rows, size=size, weight=600)
    return (x, y, w, h)


def runbox(ax, x, y, w, h, runs, tint, dashed=True, fill=False, ha='left', pad=12):
    """한 줄 상자 — 이름은 굵게, 설명은 보통으로 한 줄에(잉크 기준 세로 가운데)"""
    edge, bg, fc = tint
    kit.rbox(ax, x, y, w, h, r=8, fc=fc if fill else WHITE, ec=edge, lw=1.3, ls=DASH if dashed else '-', z=3)
    tx = x + pad if ha == 'left' else x + w / 2
    kit.say(ax, tx, ink_base(runs, y + h / 2), runs, ha=ha, z=6)


def badge(ax, cx, cy, s, color, r=11, size=13.5):
    ax.add_patch(Circle((cx, cy), r, fc=color, ec='none', zorder=7))
    run = [(s, size, 700, None)]
    kit.text(ax, cx, ink_base(run, cy), s, size, 700, WHITE, ha='center', z=8)


def check(ax, cx, cy, r=11):
    """완료 표시 — 초록 동그라미 안 체크"""
    ax.add_patch(Circle((cx, cy), r, fc=SAGE[0], ec='none', zorder=7))
    ax.add_line(Line2D([cx - r * .45, cx - r * .1, cx + r * .5], [cy + r * .02, cy + r * .38, cy - r * .36],
                       color=WHITE, lw=2.0 * kit.PT * r / 11, zorder=8, solid_capstyle='round', solid_joinstyle='round'))


def chip(ax, x, y, s, tint, size=13.5, h=30, pad=10):
    edge, bg, fill = tint
    w = kit.width(s, size, 600) + 2 * pad
    kit.rbox(ax, x, y, w, h, r=h / 2, fc=fill, ec=edge, lw=1.0, z=5)
    run = [(s, size, 600, None)]
    kit.text(ax, x + w / 2, ink_base(run, y + h / 2), s, size, 600, INK, ha='center', z=6)
    return w


def bez(p0, p1, p2, p3, n=36):
    out = []
    for i in range(n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t ** 2, t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def robot(ax, cx, gy, s=1.0):
    """네 다리로 선 로봇 기호 — 납작한 몸체 + 갈고리처럼 휜 네 다리(앞 둘은 진하게, 뒤 둘은 옅게). 관절 표시는 없다"""
    by = gy - 62 * s                        # 몸체 가운데 높이
    back, front = '#B9AB9C', INK2
    for sgn in (-1, 1):                     # 뒤 다리(몸체 뒤쪽, 조금 위)
        hip, knee, foot = (cx + sgn * 26 * s, by - 6 * s), (cx + sgn * 50 * s, by - 20 * s), (cx + sgn * 46 * s, gy - 9 * s)
        pts = [hip, knee] + bez(knee, (cx + sgn * 66 * s, by - 8 * s), (cx + sgn * 56 * s, gy - 30 * s), foot)[1:]
        ax.add_line(Line2D(*zip(*pts), color=back, lw=4.2 * kit.PT * s, zorder=3.4, solid_capstyle='round', solid_joinstyle='round'))
    ax.add_line(Line2D([cx - 84 * s, cx + 84 * s], [gy + 1.5, gy + 1.5], color=LINE, lw=1.4 * kit.PT, zorder=3.3))
    kit.rbox(ax, cx - 42 * s, by - 9 * s, 84 * s, 18 * s, r=6 * s, fc=WHITE, ec=front, lw=1.6, z=3.6)
    for sgn in (-1, 1):                     # 앞 다리
        hip, knee, foot = (cx + sgn * 40 * s, by + 1 * s), (cx + sgn * 68 * s, by - 12 * s), (cx + sgn * 62 * s, gy)
        pts = [hip, knee] + bez(knee, (cx + sgn * 90 * s, by + 2 * s), (cx + sgn * 76 * s, gy - 26 * s), foot)[1:]
        ax.add_line(Line2D(*zip(*pts), color=front, lw=5.0 * kit.PT * s, zorder=3.7, solid_capstyle='round', solid_joinstyle='round'))


def two(main, sub=None, ms=15, ss=13.5):
    rows = [(main, ms, 600, INK)]
    for s in ([sub] if isinstance(sub, str) else (sub or [])):
        rows.append((s, ss, 500, INK2))
    return rows


def legend(ax, x, cy, size=13.5, ha='right'):
    """실선 = 완료 · 점선 = 설계 후보 · 계획"""
    items = [('-', SAGE[0], '완료'), (DASH, PLUM[0], '설계 후보 · 계획')]
    ws = [22 + 8 + kit.width(t, size, 500) for _, _, t in items]
    tot = sum(ws) + 22
    x0 = x - tot if ha == 'right' else (x - tot / 2 if ha == 'center' else x)
    run = [('완료', size, 500, None)]
    for (ls, col, t), w in zip(items, ws):
        kit.rbox(ax, x0, cy - 7, 22, 14, r=4, fc=WHITE, ec=col, lw=1.5, ls=ls, z=3)
        kit.text(ax, x0 + 30, ink_base(run, cy), t, size, 500, INK2)
        x0 += w + 22


# ── 넓은 그림 ───────────────────────────────────────────────────────────────────────────
def arch():
    W, H = 1100, 528
    fig, ax = kit.canvas(W, H)
    ms, ss = 15, 13.5

    # 모듈 자리
    A = (16, 16, 232, 454)
    B = (284, 16, 800, 230)
    C = (284, 266, 800, 204)
    frame(ax, *A, 'BUILD · 조립 완료', SAGE, solid=True)
    frame(ax, *B, 'CONTROL · 설계 후보', PLUM)
    frame(ax, *C, 'PLAN · 다음 단계', HONEY)

    # ── A: 조립 완료(실선)
    ax0, aw = A[0] + 18, A[2] - 36
    acx = ax0 + aw / 2
    pw = (aw - 8) / 2
    box(ax, ax0, 70, pw, 54, two('3D 출력', None) + [('프레임', ms, 600, INK)], SAGE, dashed=False, fill=True)
    box(ax, ax0 + pw + 8, 70, pw, 54, [('소형', ms, 600, INK), ('서보모터', ms, 600, INK)], SAGE, dashed=False, fill=True)
    l1, l2 = ax0 + pw / 2, ax0 + pw + 8 + pw / 2
    seg(ax, [(l1, 124), (l1, 140), (l2, 140), (l2, 124)])
    kit.arrow(ax, [(acx, 140), (acx, 164)])
    box(ax, ax0, 164, aw, 46, [('몸체 · 네 다리 조립', ms, 600, INK)], SAGE, dashed=False, fill=True)
    kit.arrow(ax, [(acx, 210), (acx, 236)])
    # 네 다리로 서기 — 강조(굵은 실선), 로봇 기호 + 체크
    fy0, fy1 = 236, 454
    kit.rbox(ax, ax0, fy0, aw, fy1 - fy0, r=10, fc=SAGE[2], ec=SAGE[0], lw=2.4, z=3)
    kit.rbox(ax, ax0 + 12, fy0 + 12, aw - 24, 142, r=8, fc=WHITE, ec='none', lw=0, z=3.2)
    robot(ax, acx, fy0 + 132, 1.0)
    run = [('네 다리로 서기', 17, 700, INK)]
    tw = kit.width('네 다리로 서기', 17, 700)
    yb = ink_base(run, fy0 + 180)
    check(ax, acx - (tw + 30) / 2 + 11, fy0 + 180, 11)
    kit.text(ax, acx - (tw + 30) / 2 + 30, yb, '네 다리로 서기', 17, 700, INK)

    # ── B: 보행 제어 설계 후보(점선)
    bx0, bx1 = B[0] + 18, B[0] + B[2] - 18
    items = [two('트롯(trot) 보행', '대각선 다리 교대'),
             two('위상 · 보폭 · 발끝 궤적', '지면 접촉 · 무게중심 궤적 고려'),
             two('역기구학', '발끝 좌표 → 관절각'),
             two('관절 PID', '목표각 − 측정각 오차'),
             [('서보모터', ms, 600, INK)]]
    ws = [max(kit.width(r[0], r[1], r[2]) for r in it) + 26 for it in items]
    ws[-1] = 100
    g = (bx1 - bx0 - sum(ws)) / (len(ws) - 1)
    by0, bh = 70, 64
    xs = []
    x = bx0
    for i, (it, w) in enumerate(zip(items, ws)):
        last = i == len(items) - 1
        box(ax, x, by0, w, bh, it, SAGE if last else PLUM, dashed=not last, fill=last)
        xs.append((x, w))
        x += w + g
    for (x0, w0), (x1, _) in zip(xs, xs[1:]):
        kit.arrow(ax, [(x0 + w0, by0 + bh / 2), (x1, by0 + bh / 2)])
    # 측정각 되먹임: 서보모터 → 관절 PID
    pid_c = xs[3][0] + xs[3][1] / 2
    sv_c = xs[4][0] + xs[4][1] / 2
    fb = by0 + bh + 28
    seg(ax, [(sv_c, by0 + bh), (sv_c, fb), (pid_c, fb), (pid_c, by0 + bh + 9)], color=PLUM[0], lw=1.6)
    head(ax, (pid_c, fb), (pid_c, by0 + bh), color=PLUM[0])
    lab = [('측정각', ss, 600, None)]
    kit.text(ax, (pid_c + sv_c) / 2, ink_base(lab, fb + 18), '측정각', ss, 600, PLUM[0], ha='center')
    # 몸체 자세 안정화(따로 검토하는 후보)
    sw = kit.width('IMU 피드백 · MPC 검토', ss, 500) + 30
    box(ax, bx0, 160, sw, 62, two('몸체 자세 안정화', 'IMU 피드백 · MPC 검토'), PLUM)

    # ── C: 다음 단계(점선)
    cx0, cx1 = C[0] + 18, C[0] + C[2] - 18
    cy0, ch = 322, 80
    citems = [two('과제 정의', '작업 · 운용 공간'),
              two('목표 사양', ['보행 안정성 ·', '적재 조건 · 운용 시간']),
              two('하드웨어 구성', ['프레임 · 구동부 · 센서', '후보 비교']),
              two('제어 · 검증 계획', ['보행 제어 방식', '시험 기준'])]
    cws = [max(kit.width(r[0], r[1], r[2]) for r in it) + 28 for it in citems]
    lastw = kit.width('저속 · 무부하 시험', ms, 600) + 28
    cg = (cx1 - cx0 - sum(cws) - lastw) / 4
    cxs = []
    x = cx0
    for it, w in zip(citems, cws):
        box(ax, x, cy0, w, ch, it, HONEY)
        cxs.append((x, w))
        x += w + cg
    # 시뮬레이션 ↓ 저속 · 무부하 시험
    sh = 33
    runbox(ax, x, cy0, lastw, sh, [('시뮬레이션', ms, 600, INK)], HONEY, ha='center')
    runbox(ax, x, cy0 + ch - sh, lastw, sh, [('저속 · 무부하 시험', ms, 600, INK)], HONEY, ha='center')
    kit.arrow(ax, [(x + lastw / 2, cy0 + sh), (x + lastw / 2, cy0 + ch - sh)], head=7)
    for (x0, w0), (x1, _) in zip(cxs, cxs[1:]):
        kit.arrow(ax, [(x0 + w0, cy0 + ch / 2), (x1, cy0 + ch / 2)])
    kit.arrow(ax, [(cxs[3][0] + cxs[3][1], cy0 + sh / 2), (x, cy0 + sh / 2)])
    # A 네 다리로 서기 → C 과제 정의(다음)
    kit.arrow(ax, [(ax0 + aw, cy0 + ch / 2), (cxs[0][0], cy0 + ch / 2)], lw=1.9, head=10)
    # B → C 제어 · 검증 계획(후보 검토, 점선)
    t4 = cxs[3][0] + cxs[3][1] / 2
    seg(ax, [(t4, B[1] + B[3]), (t4, cy0 - 9)], color=PLUM[0], lw=1.6, ls=DASH)
    head(ax, (t4, cy0 - 20), (t4, cy0), color=PLUM[0])
    lab = [('후보 검토', ss, 600, None)]
    kit.text(ax, t4 + 10, ink_base(lab, (B[1] + B[3] + cy0) / 2 + 6), '후보 검토', ss, 600, PLUM[0])
    # ① 설계 기준 — 하드웨어 구성에서 내려오는 칸
    crit = ['연속 · 피크 토크', '링크 길이', '다리 강성', '배터리 전류 용량', '발끝 접촉 감지']
    cw_ = [kit.width(s, ss, 600) + 20 for s in crit]
    head_w = 22 + 8 + kit.width('설계 기준', ms, 700) + 16
    pw_ = 16 + head_w + sum(cw_) + 6 * (len(crit) - 1) + 14
    hcx = cxs[2][0] + cxs[2][1] / 2
    px0 = max(cx0, min(hcx - pw_ / 2, cx1 - pw_))
    py0, ph = 417, 40
    kit.rbox(ax, px0, py0, pw_, ph, r=10, fc=WHITE, ec=HONEY[0], lw=1.2, ls=DASH, z=3)
    seg(ax, [(hcx, cy0 + ch), (hcx, py0)], color=HONEY[0], lw=1.3)
    badge(ax, px0 + 16 + 11, py0 + ph / 2, '1', HONEY[0])
    run = [('설계 기준', ms, 700, None)]
    kit.text(ax, px0 + 16 + 30, ink_base(run, py0 + ph / 2), '설계 기준', ms, 700, INK)
    x = px0 + 16 + head_w
    for s in crit:
        x += chip(ax, x, py0 + 6, s, HONEY, size=ss, h=28, pad=10) + 6

    legend(ax, W - 16, 499)
    return fig


# ── 휴대폰 세로 ─────────────────────────────────────────────────────────────────────────
def arch_sm():
    W = 360
    ms, ss, ts = 14, 12.5, 16
    L, R = 12, 348
    IX, IR = L + 14, R - 14             # 안쪽 왼쪽 · 오른쪽
    h2 = 48                             # 두 줄 상자
    rh_, rg = 29, 10                    # 한 줄 상자 · 사이
    a0 = 3
    a1 = a0 + 100
    b0 = a1 + 10
    r1 = b0 + 40
    r2 = r1 + h2 + 22
    r3 = r2 + h2 + 28
    b1 = r3 + h2 + 10
    c0 = b1 + 16
    rows0 = c0 + 38
    py0 = rows0 + 5 * rh_ + 4 * rg + 12
    ph = 54
    c1 = py0 + ph + 10
    H = c1 + 3
    fig, ax = kit.canvas(W, H)

    # ── A 조립 완료: 부품 —(몸체 · 네 다리 조립)→ 네 다리로 서기
    frame(ax, L, a0, R - L, a1 - a0, 'BUILD · 조립 완료', SAGE, size=ts, solid=True)
    ry, rh = a0 + 40, 50
    w1 = max(kit.width('3D 출력 프레임', ms, 600), kit.width('+ 소형 서보모터', ms, 600)) + 18
    tw3 = kit.width('네 다리로', ms, 700)
    w3 = 10 + 18 + 7 + tw3 + 12
    box(ax, IX, ry, w1, rh, [('3D 출력 프레임', ms, 600, INK), ('+ 소형 서보모터', ms, 600, INK)], SAGE, dashed=False, fill=True, size=ms)
    x3 = IR - w3
    kit.rbox(ax, x3, ry, w3, rh, r=8, fc=SAGE[2], ec=SAGE[0], lw=2.2, z=3)
    check(ax, x3 + 10 + 9, ry + rh / 2, 9)
    kit.lines(ax, x3 + 10 + 18 + 7 + tw3 / 2, ry + rh / 2, [('네 다리로', ms, 700, INK), ('서기', ms, 700, INK)])
    ay = ry + rh / 2
    kit.arrow(ax, [(IX + w1, ay), (x3, ay)], head=7)
    mid = (IX + w1 + x3) / 2
    lab = [('몸체 · 네 다리', ss, 600, None)]
    kit.text(ax, mid, ink_base(lab, ay - 11), '몸체 · 네 다리', ss, 600, INK2, ha='center')
    kit.text(ax, mid, ink_base(lab, ay + 12), '조립', ss, 600, INK2, ha='center')

    # ── B 설계 후보
    frame(ax, L, b0, R - L, b1 - b0, 'CONTROL · 설계 후보', PLUM, size=ts)
    w11 = max(kit.width('트롯(trot) 보행', ms, 600), kit.width('대각선 다리 교대', ss, 500)) + 20
    w12 = max(kit.width('위상 · 보폭 · 발끝 궤적', ms, 600), kit.width('지면 접촉 · 무게중심 궤적 고려', ss, 500)) + 18
    box(ax, IX, r1, w11, h2, two('트롯(trot) 보행', '대각선 다리 교대', ms, ss), PLUM, size=ms)
    box(ax, IR - w12, r1, w12, h2, two('위상 · 보폭 · 발끝 궤적', '지면 접촉 · 무게중심 궤적 고려', ms, ss), PLUM, size=ms)
    kit.arrow(ax, [(IX + w11, r1 + h2 / 2), (IR - w12, r1 + h2 / 2)], head=7)
    w21 = kit.width('발끝 좌표 → 관절각', ss, 500) + 20
    w22 = kit.width('목표각 − 측정각 오차', ss, 500) + 20
    box(ax, IX, r2, w21, h2, two('역기구학', '발끝 좌표 → 관절각', ms, ss), PLUM, size=ms)
    px = IR - 22 - w22
    box(ax, px, r2, w22, h2, two('관절 PID', '목표각 − 측정각 오차', ms, ss), PLUM, size=ms)
    kit.arrow(ax, [(IX + w21, r2 + h2 / 2), (px, r2 + h2 / 2)], head=7)
    # 1행 → 2행
    sx = IR - w12 / 2
    my = r1 + h2 + 11
    seg(ax, [(sx, r1 + h2), (sx, my), (IX + w21 / 2, my), (IX + w21 / 2, r2 - 7)])
    head(ax, (IX + w21 / 2, my), (IX + w21 / 2, r2), size=7)
    # 3행: 자세 안정화 · 서보모터(측정각 되먹임은 오른쪽 길)
    w31 = kit.width('IMU 피드백 · MPC 검토', ss, 500) + 20
    box(ax, IX, r3, w31, h2, two('몸체 자세 안정화', 'IMU 피드백 · MPC 검토', ms, ss), PLUM, size=ms)
    svw, svh = w22, 36
    sy = r3 + (h2 - svh) / 2
    runbox(ax, px, sy, svw, svh, [('서보모터', ms, 600, INK)], SAGE, dashed=False, fill=True, ha='center')
    dx = px + 26
    kit.arrow(ax, [(dx, r2 + h2), (dx, sy)], head=7)
    fx = px + svw + 11
    seg(ax, [(px + svw, sy + svh / 2), (fx, sy + svh / 2), (fx, r2 + h2 / 2), (px + svw + 7, r2 + h2 / 2)], color=PLUM[0], lw=1.5)
    head(ax, (fx, r2 + h2 / 2), (px + svw, r2 + h2 / 2), color=PLUM[0], size=7)
    lab = [('측정각', ss, 600, None)]
    kit.text(ax, fx - 9, ink_base(lab, (r2 + h2 + sy) / 2), '측정각', ss, 600, PLUM[0], ha='right')

    # ── C 다음 단계
    frame(ax, L, c0, R - L, c1 - c0, 'PLAN · 다음 단계', HONEY, size=ts)
    rows = [('과제 정의', '작업 · 운용 공간'),
            ('목표 사양', '보행 안정성 · 적재 조건 · 운용 시간'),
            ('하드웨어 구성', '프레임 · 구동부 · 센서 후보 비교'),
            ('제어 · 검증 계획', '보행 제어 방식 · 시험 기준')]
    lane = IR - 4
    rw = lane - 14 - IX
    y = rows0
    ys = []
    for m, s_ in rows:
        runbox(ax, IX, y, rw, rh_, [(m, ms, 600, INK), ('   ' + s_, ss, 500, INK2)], HONEY, pad=10)
        ys.append(y)
        y += rh_ + rg
    sw = kit.width('시뮬레이션', ms, 600) + 22
    tw2 = kit.width('저속 · 무부하 시험', ms, 600) + 22
    runbox(ax, IX, y, sw, rh_, [('시뮬레이션', ms, 600, INK)], HONEY, ha='center')
    runbox(ax, IX + sw + 26, y, tw2, rh_, [('저속 · 무부하 시험', ms, 600, INK)], HONEY, ha='center')
    kit.arrow(ax, [(IX + sw, y + rh_ / 2), (IX + sw + 26, y + rh_ / 2)], head=7)
    ys.append(y)
    for ya, yb_ in zip(ys, ys[1:]):
        kit.arrow(ax, [(IX + 30, ya + rh_), (IX + 30, yb_)], head=6, lw=1.4)
    # ① 표시 — 하드웨어 구성 줄 오른쪽 끝
    badge(ax, IX + rw - 16, ys[2] + rh_ / 2, '1', HONEY[0], r=9, size=12.5)
    # B → 제어 · 검증 계획(후보 검토)
    seg(ax, [(lane, b1), (lane, ys[3] + rh_ / 2), (IX + rw + 7, ys[3] + rh_ / 2)], color=PLUM[0], lw=1.5, ls=DASH)
    head(ax, (lane, ys[3] + rh_ / 2), (IX + rw, ys[3] + rh_ / 2), color=PLUM[0], size=7)
    lab = [('후보 검토', ss, 600, None)]
    kit.text(ax, lane - 9, ink_base(lab, c0 + 13 + ts - 6), '후보 검토', ss, 600, PLUM[0], ha='right')
    # ① 설계 기준
    kit.rbox(ax, IX, py0, IR - IX, ph, r=8, fc=WHITE, ec=HONEY[0], lw=1.1, ls=DASH, z=3)
    l1, l2 = py0 + 17, py0 + ph - 16
    badge(ax, IX + 19, l1, '1', HONEY[0], r=9, size=12.5)
    run = [('설계 기준', 13.5, 700, None), ('연속', ss, 500, None)]
    kit.text(ax, IX + 34, ink_base(run, l1), '설계 기준', 13.5, 700, INK)
    kit.text(ax, IX + 34 + kit.width('설계 기준', 13.5, 700) + 10, ink_base(run, l1), '연속 · 피크 토크 · 링크 길이', ss, 500, INK2)
    kit.text(ax, IX + 34, ink_base(run, l2), '다리 강성 · 배터리 전류 용량 · 발끝 접촉 감지', ss, 500, INK2)
    return fig


def build():
    kit.save(arch(), 'quadruped-robot-arch.svg')
    kit.save(arch_sm(), 'quadruped-robot-arch-sm.svg')


if __name__ == '__main__':
    kit.start()
    build()
