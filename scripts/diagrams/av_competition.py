"""자율주행 SW경진대회(av-competition) — 시스템 구조도.

  av-competition-arch.svg / -arch-sm.svg
    주행 로직(주행 로직 · 장애물 회피 · 신호등 인식 · YOLOv2 · 라이다 활용 주차) ⇄ 차량 · 센서(대회 지정 유아용 전동차,
    차량 위 거치대의 카메라 · 차체 측면의 초음파 센서 · 라이다 · 아두이노와 노트북) ⇄ 대회 코스 · 미션(시간 측정 2바퀴 →
    장애물 회피 → 횡단보도 신호등 → 수직 주차). 아래: 미션 A 상태 기계(알고리즘 1의 예시 구현: 차선 주행 ⇄ 장애물 회피 묶음 — 둘 중 어디서든 →
    빨간불 정지 → 초록불 출발 → 끝), 대회(제3회 미래형자동차 자율주행 SW경진대회 · 2024.08.16 가천대학교 실내체육관 ·
    산업통상자원부 주최 · 가천대학교 주관 · 22개 대학 참가 · 장려상).

근거 — 본인 진술(주행 로직 · 라이다를 활용한 주차 · 장애물 회피 · 신호등 인식, YOLOv2를 활용한 로직), 사진 02 · 04 · 05 · 06 · 07 · 08
(카메라 거치대 · 측면 초음파 센서 · Arduino IDE · 지정 전동차 · 코스 3면), 현수막(01 · 06), 대회 규정집 ver4.1(미션 순서 · 시간 ·
5초 · 2초 정지 · OUT, 장애물 3대 · 추첨 9가지, 센서는 지정 부품), 공식 구매 목록 ver03(라이다 RPLIDAR A1M8 R6 · A2M8 중 택1),
서울경제TV 보도(22개 대학).
그리지 않는 것 — 라이다 장착 위치 · 기종(둘 중 무엇인지), 팀 인원 · 역할, 제어 이득 · 임계값, 점수 · 순위.
그래서 라이다는 차량 그림에 붙이지 않고 따로 상자로 두고, 센서 → 로직 화살표는 근거가 있는 둘만 잇는다:
카메라 영상 → 신호등 인식(색을 보는 센서는 카메라뿐), 라이다 점 → 라이다 활용 주차(본인 진술). 장애물 회피에 라이다를 쓴 것은
이 사이트의 구현(알고리즘 3)이므로 '예시'를 붙이고, 상태 기계도 알고리즘 1의 예시 구현이라고 적는다.
차량 그림 · 코스 아이콘은 기호일 뿐 치수 · 부품이 아니다.
"""
from matplotlib.patches import Circle, Rectangle, Polygon
from matplotlib.lines import Line2D
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
import kit
from kit import INK, INK2, MUTE, TINT

WHITE = '#FFFDF9'
ROAD = '#4A3F37'
S, Hn, B, P, N = 'sage', 'honey', 'blue', 'plum', 'stone'   # 코스 · 상태 기계 · 대회 · 주행 로직 · 차량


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


def W(s, size=15, weight=600):
    return kit.width(s, size, weight)


def box(ax, x, y, w, h, rows, tint, gap=7, r=8, ha='center', pad=14):
    """둥근 상자 + 글 — 글이 상자 폭을 넘으면 멈춘다"""
    edge, bg, fill = TINT[tint]
    for row in rows:
        assert sum(W(t, sz, wt) for t, sz, wt, _ in row) <= w - 2 * pad + .5, (row, w)
    kit.rbox(ax, x, y, w, h, r=r, fc=fill, ec=edge, lw=1.3, z=3)
    stack(ax, x + (w / 2 if ha == 'center' else pad), y + h / 2, rows, gap, ha=ha)


def frame(ax, x, y, w, h, title, tint, size=17, sub=None, sub_size=13.5):
    """kit.module + 이름 옆 작은 글(sub)"""
    kit.module(ax, x, y, w, h, title, tint, size=size)
    if sub:
        assert 18 + W(title, size, 700) + 10 + W(sub, sub_size, 500) <= w - 14, (title, sub)
        kit.text(ax, x + 18 + W(title, size, 700) + 10, y + 14 + size, sub, sub_size, 500, MUTE)


def head_cy(y, size=17):
    """모듈 이름 줄의 잉크 가운데 높이"""
    a, d = ext(R('대회', size, 700))
    return y + 14 + size - (a - d) / 2


def pill(ax, x, cy, runs, fc=INK, ha='left', pad=11):
    """어두운 알약 — 글 위아래 8.5 px"""
    w = sum(W(t, sz, wt) for t, sz, wt, _ in runs) + 2 * pad
    a, d = ext(runs)
    h = a + d + 17
    x0 = x - w if ha == 'right' else x - w / 2 if ha == 'center' else x
    kit.rbox(ax, x0, cy - h / 2, w, h, r=h / 2, fc=fc, ec='none', lw=0, z=7)
    kit.say(ax, x0 + pad, cy + (a - d) / 2, runs, z=8)
    return x0, w, h


def label(ax, x, cy, s, size=13.5, weight=600, color=INK2, ha='center'):
    a, d = ext(R(s, size, weight))
    kit.text(ax, x, cy + (a - d) / 2, s, size, weight, color, ha=ha)


def lead(ax, pts):
    """그림 풀이 지시선 — 가는 선 + 시작점(그림 쪽) 점"""
    xs, ys = zip(*pts)
    ax.add_line(Line2D(xs, ys, color=INK2, lw=1.0 * kit.PT, zorder=9))
    ax.add_patch(Circle(pts[0], 2.6, fc=INK2, ec='none', zorder=9.1))


def badge(ax, cx, cy, n, r=10.5, size=13.5, tint=S):
    """순서 번호 동그라미"""
    ax.add_patch(Circle((cx, cy), r, fc=TINT[tint][0], ec='none', zorder=5))
    a, d = ext(R(str(n), size, 700))
    kit.text(ax, cx, cy + (a - d) / 2, str(n), size, 700, WHITE, ha='center', z=6)


# ── 그림 기호 ──────────────────────────────────────────────────────────────────────────
def car(ax, cx, gy, s=1.0):
    """옆에서 본 유아용 전동차(앞이 오른쪽) + 차량 위 거치대의 카메라(사진 07) + 차체 측면의 초음파 센서(사진 04).
    지시선을 붙일 점 {'cam': (x, y), 'sonar': (x, y)}을 돌려준다(기호일 뿐 치수가 아님)"""
    be, bbg, bf = TINT[B]
    ne, nbg, nf = TINT[N]
    body = [(-100, -27), (-103, -55), (-97, -64), (-42, -64), (-37, -59), (22, -59), (66, -55), (94, -46), (102, -36), (100, -27)]
    ax.add_patch(Polygon([(cx + X * s, gy + Y * s) for X, Y in body], closed=True, fc=WHITE, ec=INK2, lw=1.3 * kit.PT,
                         joinstyle='round', zorder=4))
    ax.add_line(Line2D([cx + 24 * s, cx + 8 * s], [gy - 59 * s, gy - 86 * s], color=INK2, lw=3.0 * kit.PT,
                       solid_capstyle='round', zorder=4.2))
    kit.rbox(ax, cx - 66 * s, gy - 86 * s, 18 * s, 23 * s, r=4 * s, fc=nf, ec=ne, lw=1.0, z=3.9)
    ax.add_line(Line2D([cx - 4 * s, cx + 6 * s], [gy - 59 * s, gy - 72 * s], color=INK2, lw=2.0 * kit.PT,
                       solid_capstyle='round', zorder=3.9))
    for wx in (cx - 62 * s, cx + 64 * s):
        ax.add_patch(Circle((wx, gy - 22 * s), 22 * s, fc=INK2, ec='none', zorder=4.5))
        ax.add_patch(Circle((wx, gy - 22 * s), 9 * s, fc=nf, ec='none', zorder=4.6))
    ax.add_line(Line2D([cx - 118 * s, cx + 118 * s], [gy, gy], color=ne, lw=1.2 * kit.PT, zorder=3.5))
    mx = cx - 22 * s
    for lx in (mx - 13 * s, mx + 13 * s):
        ax.add_line(Line2D([mx, lx], [gy - 104 * s, gy - 60 * s], color=INK2, lw=1.4 * kit.PT, zorder=3.8))
    ax.add_line(Line2D([mx, mx], [gy - 60 * s, gy - 138 * s], color=INK2, lw=1.8 * kit.PT, zorder=3.8))
    kit.rbox(ax, mx - 17 * s, gy - 156 * s, 34 * s, 19 * s, r=4 * s, fc=bf, ec=be, lw=1.3, z=4.4)
    ax.add_patch(Circle((mx + 17 * s + 3.5 * s, gy - 146.5 * s), 5 * s, fc=be, ec='none', zorder=4.3))
    sx, sy = cx - 14 * s, gy - 52 * s
    kit.rbox(ax, sx - 15 * s, sy - 7.5 * s, 30 * s, 15 * s, r=3 * s, fc=bf, ec=be, lw=1.1, z=4.8)
    for ox in (-7 * s, 7 * s):
        ax.add_patch(Circle((sx + ox, sy), 4.6 * s, fc=WHITE, ec=be, lw=1.0 * kit.PT, zorder=4.9))
    return {'cam': (mx + 17 * s + 8.5 * s, gy - 146.5 * s), 'sonar': (sx + 15 * s, sy)}


def icon(ax, kind, x, y, w=40, h=26):
    """코스 요소 기호 — 차선 도로 · 장애물 차량 · 신호등 · 주차 칸"""
    kit.rbox(ax, x, y, w, h, r=4, fc=ROAD, ec='none', lw=0, z=4)
    if kind == 'lane':
        for k in range(3):
            ax.add_patch(Rectangle((x + w * (.1 + .31 * k), y + h / 2 - 1.3), w * .19, 2.6, fc=WHITE, ec='none', zorder=4.2))
    elif kind == 'obstacle':                              # 가운데 점선 + 양쪽 차선의 차량 두 대
        for k in range(3):
            ax.add_patch(Rectangle((x + w * (.08 + .33 * k), y + h / 2 - 1.0), w * .16, 2.0, fc=WHITE, ec='none', zorder=4.2))
        for fx, fy in ((.14, .16), (.58, .58)):
            kit.rbox(ax, x + w * fx, y + h * fy, w * .28, h * .27, r=1.8, fc=TINT[Hn][2], ec='none', lw=0, z=4.3)
    elif kind == 'signal':
        for k, c in enumerate(('#D04E2D', '#E2A23B', '#5FA055')):
            ax.add_patch(Circle((x + w / 2 + (k - 1) * w * .3, y + h / 2), h * .18, fc=c, ec='none', zorder=4.2))
    elif kind == 'park':
        for k in range(3):
            ax.add_line(Line2D([x + w * (.15 + .35 * k)] * 2, [y + h * .16, y + h * .8], color=WHITE, lw=1.6 * kit.PT, zorder=4.2))
        ax.add_line(Line2D([x + w * .15, x + w * .85], [y + h * .16, y + h * .16], color=WHITE, lw=1.6 * kit.PT, zorder=4.2))


# 주행 로직 — (이름, 보조 글) : 본인 진술 네 가지 + YOLOv2
LOGIC = [('주행 로직', '차선을 따라 조향 · 2바퀴'),
         ('장애물 회피', '차량 3대 · 라이다 통로(예시)'),
         ('신호등 인식 · YOLOv2', '빨간불 정지 → 초록불 출발'),
         ('라이다 활용 주차', '빈칸 찾기 → 후진 수직 주차')]
# 대회 코스 · 미션 — 규정집 순서
COURSE = [('lane', '시간 측정', '2바퀴 · 7분 안'),
          ('obstacle', '장애물 회피', '상위 12팀 미션 · 4분'),
          ('signal', '횡단보도 신호등', '초록불 뒤 5초 안 출발'),
          ('park', '수직 주차', '2초 이상 정차 · OUT · 4분')]
# 미션 A 상태 기계 (알고리즘 1의 예시 구현)
STATES = [('LANE', '차선 주행'), ('AVOID', '장애물 회피'), ('STOP', '빨간불 정지'), ('GO', '초록불 출발'), ('DONE', '끝')]
CONTEST = ('제3회 미래형자동차 자율주행 SW경진대회', '2024.08.16 · 가천대학교 실내체육관',
           '산업통상자원부 주최 · 가천대학교 주관 · 22개 대학 참가')


# ── 1. 시스템 구조(넓은 그림) ─────────────────────────────────────────────────────────────
def arch_wide():
    Wd, H = 1100, 576
    fig, ax = kit.canvas(Wd, H)
    ms, ss, ts, al = 15, 13.5, 17, 13.5
    t0, t1 = 16, 380                      # 윗줄 모듈
    b0, b1 = 412, 560                     # 아랫줄 모듈
    A = (16, 300)                         # 주행 로직
    V = (392, 316)                        # 차량 · 센서
    C = (800, 284)                        # 대회 코스 · 미션
    by0, bh, bg = 72, 62, 12              # 블록 줄: 위 · 높이 · 사이
    rows = [by0 + k * (bh + bg) for k in range(4)]
    mid = [y + bh / 2 for y in rows]

    # ── 주행 로직
    frame(ax, A[0], t0, A[1], t1 - t0, '주행 로직', P, size=ts)
    lx, lw_ = A[0] + 18, A[1] - 36
    for (name, sub), y in zip(LOGIC, rows):
        box(ax, lx, y, lw_, bh, [R(name, ms, 700), R(sub, ss, 500, INK2)], P, gap=7)

    # ── 차량 · 센서
    vx = V[0]
    frame(ax, vx, t0, V[1], t1 - t0, '차량 · 센서', N, size=ts, sub='대회 지정 유아용 전동차')
    pts = car(ax, vx + 118, 246, s=.96)
    colx = vx + 226
    for key, main, sub in (('cam', '카메라', '차량 위 거치대'), ('sonar', '초음파 센서', '차체 측면')):
        px, py = pts[key]
        lead(ax, [(px, py), (colx - 8, py)])
        stack(ax, colx, py, [R(main, ms, 700), R(sub, ss, 500, INK2)], gap=6, ha='left')
    hw = (V[1] - 36 - 12) / 2
    box(ax, vx + 18, rows[3], hw, bh, [R('라이다', ms, 700), R('지정 RPLIDAR', ss, 500, INK2)], N)
    box(ax, vx + 18 + hw + 12, rows[3], hw, bh, [R('아두이노', ms, 700), R('노트북 연결', ss, 500, INK2)], N)

    # ── 대회 코스 · 미션
    cx0 = C[0]
    frame(ax, cx0, t0, C[1], t1 - t0, '대회 코스 · 미션', S, size=ts)
    ix, iw = cx0 + 18, C[1] - 36
    for k, ((kind, name, sub), y) in enumerate(zip(COURSE, rows)):
        kit.rbox(ax, ix, y, iw, bh, r=8, fc=TINT[S][2], ec=TINT[S][0], lw=1.3, z=3)
        badge(ax, ix + 20, y + bh / 2, k + 1)
        icon(ax, kind, ix + 40, y + (bh - 26) / 2)
        tx = ix + 40 + 40 + 14
        assert tx + max(W(name, ms, 700), W(sub, ss, 500)) <= ix + iw - 10, name
        stack(ax, tx, y + bh / 2, [R(name, ms, 700), R(sub, ss, 500, INK2)], gap=6, ha='left')

    # ── 모듈 사이 화살표: 근거가 있는 센서 → 로직만 잇는다
    g1 = (A[0] + A[1] + vx) / 2
    g2 = (vx + V[1] + cx0) / 2
    gap1, gap2 = vx - (A[0] + A[1]), cx0 - (vx + V[1])
    for s_ in ('조향 · 구동', '카메라 영상', '라이다 점'):
        assert W(s_, al, 600) <= gap1 - 10, s_
    for s_ in ('코스 주행', '주행 환경'):
        assert W(s_, al, 600) <= gap2 - 10, s_
    kit.arrow(ax, [(A[0] + A[1], mid[0]), (vx, mid[0])])
    label(ax, g1, mid[0] - 15, '조향 · 구동', al)
    kit.arrow(ax, [(vx, mid[2]), (A[0] + A[1], mid[2])])
    label(ax, g1, mid[2] - 15, '카메라 영상', al)
    kit.arrow(ax, [(vx, mid[3]), (A[0] + A[1], mid[3])])
    label(ax, g1, mid[3] - 15, '라이다 점', al)
    kit.arrow(ax, [(vx + V[1], mid[0]), (cx0, mid[0])])
    label(ax, g2, mid[0] - 15, '코스 주행', al)
    kit.arrow(ax, [(cx0, mid[2]), (vx + V[1], mid[2])], ls=(0, (4, 3)))
    label(ax, g2, mid[2] - 15, '주행 환경', al)

    # ── 미션 A 상태 기계
    Mx, Mw = 16, 636
    frame(ax, Mx, b0, Mw, b1 - b0, '미션 A 상태 기계', Hn, size=ts, sub='알고리즘 1 · 예시 구현')
    n = len(STATES)
    cw, ag = 100, 24
    x0 = Mx + 18
    assert n * cw + (n - 1) * ag <= Mw - 36
    sy, sh = b0 + 50, 56
    xs = [x0 + k * (cw + ag) for k in range(n)]
    for (en, ko), x in zip(STATES, xs):
        box(ax, x, sy, cw, sh, [R(en, 13.5, 700, INK2), R(ko, ms, 700)], Hn, gap=7, pad=8)
    # LANE · AVOID는 한 묶음(주행 중) — mission_step은 둘 중 어디서든 빨간불이 가까우면 STOP으로 넘어간다
    y, gp = sy + sh / 2, 6
    gx1 = xs[1] + cw + gp
    kit.rbox(ax, xs[0] - gp, sy - gp, gx1 - (xs[0] - gp), sh + 2 * gp, r=12, fc='none', ec=TINT[Hn][0], lw=1.2,
             ls=(0, (3, 2.5)), z=2.6)
    kit.arrow(ax, [(xs[0] + cw, y - 9), (xs[1], y - 9)], head=8)   # LANE ⇄ AVOID (회피했다 복귀)
    kit.arrow(ax, [(xs[1], y + 9), (xs[0] + cw, y + 9)], head=8)
    kit.arrow(ax, [(gx1, y), (xs[2], y)], head=8)                   # 묶음 → STOP
    for k in range(2, n - 1):
        kit.arrow(ax, [(xs[k] + cw, y), (xs[k + 1], y)], head=8)
    # 화살표 아래 짧은 조건 — 상자 사이(ag)는 좁아서 아래 줄에
    cap = '앞이 막히면 회피 · 지나면 복귀 — 둘 중 어디서든 빨간불 앞이면 정지 → 초록불 투표에 출발'
    cy_cap = sy + sh + gp + 19
    assert W(cap, 13.5, 500) <= Mw - 36 and cy_cap + 8 <= b1 - 2
    label(ax, Mx + Mw / 2, cy_cap, cap, 13.5, 500, MUTE)

    # ── 대회
    E = (Mx + Mw + 16, Wd - 16 - (Mx + Mw + 16))
    frame(ax, E[0], b0, E[1], b1 - b0, '대회', B, size=ts)
    pill(ax, E[0] + E[1] - 18, head_cy(b0, ts), R('장려상', ss, 700, WHITE), fc=TINT[B][0], ha='right')
    rows_e = [R(CONTEST[0], ms, 700), R(CONTEST[1], ss, 600, INK2), R(CONTEST[2], ss, 500, INK2)]
    for r in rows_e:
        assert W(*r[0][:3]) <= E[1] - 36, r
    stack(ax, E[0] + 18, b0 + 96, rows_e, gap=10, ha='left')
    return fig


# ── 1-sm. 시스템 구조(휴대폰 세로) ────────────────────────────────────────────────────────
def arch_phone():
    Wd = 360
    ms, ss, ts = 14, 12.5, 16
    L, Rr = 14, 346                         # 모듈 왼쪽 · 오른쪽 끝
    ix, iw = L + 14, Rr - L - 28            # 안쪽 상자
    band = 24                               # 모듈 사이(화살표 이름 자리)
    top = 38                                # 모듈 위 끝 → 안쪽 상자
    ch, cg = 30, 6                          # 코스 칸 높이 · 사이
    lh, lg = 26, 4                          # 로직 줄 높이 · 사이
    s = .46                                 # 차량 그림 배율 (높이 156·s)
    rows_e = [R(CONTEST[0], ms, 700), R(CONTEST[1], ss, 600, INK2), R('산업통상자원부 주최 · 22개 대학 참가', ss, 500, INK2)]
    ex = [ext(r) for r in rows_e]
    tot_e = sum(a_ + d_ for a_, d_ in ex) + 6 * (len(rows_e) - 1)
    c0 = 6
    c1 = c0 + top + 2 * ch + cg + 8
    v0 = c1 + band
    gy = v0 + top + 156 * s                 # 차량 바닥 선
    v1 = gy + 6 + 24 + 8
    l0 = v1 + band
    l1 = l0 + top + 4 * lh + 3 * lg + 8
    m0 = l1 + 8
    m1 = m0 + top + 4 + 26 + 10             # 칩 위아래에 묶음 테두리 자리
    e0 = m1 + 8
    e1 = e0 + top + 4 + tot_e + 10
    H = round(e1 + 6)
    assert 520 <= H <= 680, H
    fig, ax = kit.canvas(Wd, H)

    # 대회 코스 · 미션 — 2 × 2, 번호 순
    frame(ax, L, c0, Rr - L, c1 - c0, '대회 코스 · 미션', S, size=ts)
    cw = (iw - 8) / 2
    for k, (kind, name, _) in enumerate(COURSE):
        rr, cc = divmod(k, 2)
        x, y = ix + cc * (cw + 8), c0 + top + rr * (ch + cg)
        kit.rbox(ax, x, y, cw, ch, r=7, fc=TINT[S][2], ec=TINT[S][0], lw=1.2, z=3)
        badge(ax, x + 13, y + ch / 2, k + 1, r=8.5, size=12)
        icon(ax, kind, x + 26, y + (ch - 20) / 2, w=30, h=20)
        assert x + 26 + 30 + 7 + W(name, 12.5, 600) <= x + cw - 4, name
        label(ax, x + 26 + 30 + 7, y + ch / 2, name, 12.5, 600, INK, ha='left')

    # 차량 · 센서 — 그림 왼쪽, 풀이 오른쪽, 아래 두 상자 (이름 옆 작은 글은 넓은 그림에만)
    frame(ax, L, v0, Rr - L, v1 - v0, '차량 · 센서', N, size=ts)
    pts = car(ax, ix + 70, gy, s=s)
    colx = ix + 150
    for key, main, sub in (('cam', '카메라', '차량 위 거치대'), ('sonar', '초음파 센서', '차체 측면')):
        px, py = pts[key]
        lead(ax, [(px, py), (colx - 7, py)])
        stack(ax, colx, py, [R(main, ms, 700), R(sub, ss, 500, INK2)], gap=5, ha='left')
    hw = (iw - 8) / 2
    box(ax, ix, gy + 6, hw, 24, [R('라이다 · 지정 RPLIDAR', 12.5, 600)], N, r=7, pad=6)
    box(ax, ix + hw + 8, gy + 6, hw, 24, [R('아두이노 · 노트북', 12.5, 600)], N, r=7, pad=6)

    # 코스 ⇄ 차량
    xa, xb = 104, 236
    kit.arrow(ax, [(xa, c1), (xa, v0)], head=7, ls=(0, (4, 3)))
    label(ax, xa + 9, (c1 + v0) / 2, '주행 환경', ss, ha='left')
    kit.arrow(ax, [(xb, v0), (xb, c1)], head=7)
    label(ax, xb + 9, (c1 + v0) / 2, '코스 주행', ss, ha='left')

    # 주행 로직 — 한 줄씩
    frame(ax, L, l0, Rr - L, l1 - l0, '주행 로직', P, size=ts)
    for k, (name, sub) in enumerate(LOGIC):
        y = l0 + top + k * (lh + lg)
        kit.rbox(ax, ix, y, iw, lh, r=7, fc=TINT[P][2], ec=TINT[P][0], lw=1.2, z=3)
        assert 10 + W(name, ms, 700) + 10 + W(sub, ss, 500) <= iw - 10, name
        label(ax, ix + 10, y + lh / 2, name, ms, 700, INK, ha='left')
        label(ax, ix + iw - 10, y + lh / 2, sub, ss, 500, INK2, ha='right')

    # 차량 ⇄ 로직 — 카메라 · 라이다 → 로직, 로직 → 조향 · 구동
    xs3 = (64, 160, 262)
    kit.arrow(ax, [(xs3[0], v1), (xs3[0], l0)], head=7)
    label(ax, xs3[0] + 8, (v1 + l0) / 2, '카메라', ss, ha='left')
    kit.arrow(ax, [(xs3[1], v1), (xs3[1], l0)], head=7)
    label(ax, xs3[1] + 8, (v1 + l0) / 2, '라이다', ss, ha='left')
    kit.arrow(ax, [(xs3[2], l0), (xs3[2], v1)], head=7)
    label(ax, xs3[2] + 8, (v1 + l0) / 2, '조향 · 구동', ss, ha='left')

    # 미션 A 상태 기계 — 한 줄 칩
    frame(ax, L, m0, Rr - L, m1 - m0, '미션 A 상태 기계', Hn, size=ts, sub='알고리즘 1 · 예시', sub_size=ss)
    # LANE ⇄ AVOID 묶음(둘 중 어디서든 빨간불이면 STOP) → STOP → GO → DONE
    n = len(STATES)
    gin, gout, ag, gp = 12, 16, 10, 3
    cw = (iw - gin - gout - 2 * ag) / n
    xs = [ix, ix + cw + gin]
    xs += [xs[1] + cw + gout + k * (cw + ag) for k in range(3)]
    sy = m0 + top + 4
    for (en, _), x in zip(STATES, xs):
        box(ax, x, sy, cw, 26, [R(en, 12.5, 700, INK)], Hn, r=7, pad=3)
    kit.rbox(ax, xs[0] - gp, sy - gp, xs[1] + cw - xs[0] + 2 * gp, 26 + 2 * gp, r=9, fc='none', ec=TINT[Hn][0], lw=1.1,
             ls=(0, (3, 2.5)), z=2.6)
    kit.arrow(ax, [(xs[0] + cw + 1, sy + 9), (xs[1] - 1, sy + 9)], head=4.5, lw=1.2)
    kit.arrow(ax, [(xs[1] - 1, sy + 17), (xs[0] + cw + 1, sy + 17)], head=4.5, lw=1.2)
    kit.arrow(ax, [(xs[1] + cw + gp, sy + 13), (xs[2] - 1, sy + 13)], head=5, lw=1.4)
    for k in (2, 3):
        kit.arrow(ax, [(xs[k] + cw + 1, sy + 13), (xs[k + 1] - 1, sy + 13)], head=5, lw=1.4)

    # 대회
    frame(ax, L, e0, Rr - L, e1 - e0, '대회', B, size=ts)
    pill(ax, Rr - 14, head_cy(e0, ts), R('장려상', ss, 700, WHITE), fc=TINT[B][0], ha='right')
    for r in rows_e:
        assert W(*r[0][:3]) <= iw, r
    stack(ax, ix, e0 + top + 4 + tot_e / 2, rows_e, gap=6, ha='left')
    return fig


def build():
    kit.save(arch_wide(), 'av-competition-arch.svg')
    kit.save(arch_phone(), 'av-competition-arch-sm.svg')
