"""자율주행 SW경진대회(av-competition) — 시스템 구조도.

  av-competition-arch.svg / -arch-sm.svg  주행 로직(조향 · 도로 주행 · 신호등 인식 · 주차 로직) ⇄ 차량 플랫폼(유아용 자동차를
                                          전동 드릴로 분해 · 개조, 차량 위 거치대의 카메라 · 차체 측면의 초음파 센서) ⇄ 대회 코스
                                          (차선 도로 · 신호등 · 횡단보도 · 주차 칸, 같은 구성의 코스 3면).
                                          아래: 개발 · 점검(노트북 코드 작업 → 바닥 트랙 매트 위 주행 점검 · 배선 손보기),
                                          대회(제3회 미래형자동차 자율주행 SW경진대회 · 2024.08.16 가천대학교 실내체육관 ·
                                          산업통상자원부 주최 · 가천대학교 주관 · 25개 대학 참가 · 장려상).

근거: 조사 결과(alldiag/mobility) av-competition의 사실 목록 — Notion 717faf73…(주요 구현 4항목), 사진 02 · 04 · 05 · 06 · 07 · 08,
현수막(01 · 06), 장려상 보드(01), briefs.json results.
'모름' 항목 — 팀 인원 · 개인 담당, 보드 · 언어 · 인식 방법 · 제어 알고리즘, 센서별 역할, 구동 · 조향 액추에이터, 점수 · 순위 — 은 그리지 않는다.
그래서 센서와 로직 블록을 1:1로 잇지 않고, 화살표는 모듈 사이(인식 입력 · 조향 · 주행 제어)에만 긋는다.
차량 그림은 사진(04 · 07)의 구성(차량 위 거치대의 카메라, 차체 측면의 초음파 센서)을 나타내는 기호일 뿐 치수 · 부품이 아니다.
코스 아이콘(차선 · 신호등 · 횡단보도 · 주차 칸)도 기호다.
"""
import math
from matplotlib.patches import Circle, Rectangle, Polygon
from matplotlib.lines import Line2D
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
import kit
from kit import INK, INK2, MUTE, TINT

WHITE = '#FFFDF9'
ROAD = '#4A3F37'
DASH = (0, (5, 3))
S, Hn, B, P, N = 'sage', 'honey', 'blue', 'plum', 'stone'   # 코스 · 개발 점검 · 센서/대회 · 주행 로직 · 차량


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
def car(ax, cx, gy, s=1.0):
    """옆에서 본 유아용 자동차(앞이 오른쪽) + 차량 위 거치대의 카메라 + 차체 측면의 초음파 센서.
    지시선을 붙일 점 {'cam': (x, y), 'sonar': (x, y)}을 돌려준다(기호일 뿐 치수가 아님)"""
    be, bbg, bf = TINT[B]
    ne, nbg, nf = TINT[N]
    # 차체 — 뒤 데크 · 열린 좌석 · 앞 보닛이 낮아지는 옆모습
    body = [(-100, -27), (-103, -55), (-97, -64), (-42, -64), (-37, -59), (22, -59), (66, -55), (94, -46), (102, -36), (100, -27)]
    ax.add_patch(Polygon([(cx + X * s, gy + Y * s) for X, Y in body], closed=True, fc=WHITE, ec=INK2, lw=1.3 * kit.PT,
                         joinstyle='round', zorder=4))
    # 앞 유리 · 좌석 등받이 · 핸들
    ax.add_line(Line2D([cx + 24 * s, cx + 8 * s], [gy - 59 * s, gy - 86 * s], color=INK2, lw=3.0 * kit.PT,
                       solid_capstyle='round', zorder=4.2))
    kit.rbox(ax, cx - 66 * s, gy - 86 * s, 18 * s, 23 * s, r=4 * s, fc=nf, ec=ne, lw=1.0, z=3.9)
    ax.add_line(Line2D([cx - 4 * s, cx + 6 * s], [gy - 59 * s, gy - 72 * s], color=INK2, lw=2.0 * kit.PT,
                       solid_capstyle='round', zorder=3.9))
    # 바퀴
    for wx in (cx - 62 * s, cx + 64 * s):
        ax.add_patch(Circle((wx, gy - 22 * s), 22 * s, fc=INK2, ec='none', zorder=4.5))
        ax.add_patch(Circle((wx, gy - 22 * s), 9 * s, fc=nf, ec='none', zorder=4.6))
    # 바닥 선
    ax.add_line(Line2D([cx - 118 * s, cx + 118 * s], [gy, gy], color=ne, lw=1.2 * kit.PT, zorder=3.5))
    # 카메라 거치대(삼각대) + 카메라
    mx = cx - 22 * s
    for lx in (mx - 13 * s, mx + 13 * s):
        ax.add_line(Line2D([mx, lx], [gy - 104 * s, gy - 60 * s], color=INK2, lw=1.4 * kit.PT, zorder=3.8))
    ax.add_line(Line2D([mx, mx], [gy - 60 * s, gy - 138 * s], color=INK2, lw=1.8 * kit.PT, zorder=3.8))
    kit.rbox(ax, mx - 17 * s, gy - 156 * s, 34 * s, 19 * s, r=4 * s, fc=bf, ec=be, lw=1.3, z=4.4)
    ax.add_patch(Circle((mx + 17 * s + 3.5 * s, gy - 146.5 * s), 5 * s, fc=be, ec='none', zorder=4.3))
    # 초음파 센서(눈 두 개)
    sx, sy = cx - 14 * s, gy - 52 * s
    kit.rbox(ax, sx - 15 * s, sy - 7.5 * s, 30 * s, 15 * s, r=3 * s, fc=bf, ec=be, lw=1.1, z=4.8)
    for ox in (-7 * s, 7 * s):
        ax.add_patch(Circle((sx + ox, sy), 4.6 * s, fc=WHITE, ec=be, lw=1.0 * kit.PT, zorder=4.9))
    return {'cam': (mx + 17 * s + 8.5 * s, gy - 146.5 * s), 'sonar': (sx + 15 * s, sy)}


def icon(ax, kind, x, y, w=40, h=26):
    """코스 요소 기호 — 차선 도로 · 신호등 · 횡단보도 · 주차 칸"""
    kit.rbox(ax, x, y, w, h, r=4, fc=ROAD, ec='none', lw=0, z=4)
    if kind == 'lane':
        for k in range(3):
            ax.add_patch(Rectangle((x + 4 + k * 12.5, y + h / 2 - 1.3), 7.5, 2.6, fc=WHITE, ec='none', zorder=4.2))
    elif kind == 'signal':
        for k, c in enumerate(('#D04E2D', '#E2A23B', '#5FA055')):
            ax.add_patch(Circle((x + w / 2 + (k - 1) * 12, y + h / 2), 4.6, fc=c, ec='none', zorder=4.2))
    elif kind == 'cross':
        for k in range(5):
            ax.add_patch(Rectangle((x + 5 + k * 6.6, y + 4), 3.6, h - 8, fc=WHITE, ec='none', zorder=4.2))
    elif kind == 'park':
        for k in range(3):
            ax.add_line(Line2D([x + 6 + k * 14, x + 6 + k * 14], [y + 4, y + h - 5], color=WHITE, lw=1.6 * kit.PT, zorder=4.2))
        ax.add_line(Line2D([x + 6, x + 34], [y + 4, y + 4], color=WHITE, lw=1.6 * kit.PT, zorder=4.2))


COURSE = [('lane', '차선 도로'), ('signal', '신호등'), ('cross', '횡단보도'), ('park', '주차 칸')]
LOGIC = ['조향 · 도로 주행', '신호등 인식', '주차 로직']


# ── 1. 시스템 구조(넓은 그림) ─────────────────────────────────────────────────────────────
def arch_wide():
    W, H = 1100, 560
    fig, ax = kit.canvas(W, H)
    ms, ss, ts = 15, 13.5, 17
    t0, t1 = 16, 364                      # 윗줄 모듈
    b0, b1 = 400, 544                     # 아랫줄 모듈
    A = (16, 264)                         # 주행 로직
    Bm = (392, 352)                       # 차량 플랫폼
    C = (856, 228)                        # 대회 코스
    ya, yb = 150, 300                     # 모듈 사이 화살표 높이(위: 들어오는 정보 · 아래: 나가는 제어)

    # ── 주행 로직
    frame(ax, A[0], t0, A[1], t1 - t0, '주행 로직', P, size=ts)
    lx, lw_ = A[0] + 18, A[1] - 36
    bh, gap = 66, 20
    y = 84
    for s in LOGIC:
        box(ax, lx, y, lw_, bh, [R(s, 16, 600)], P)
        y += bh + gap

    # ── 차량 플랫폼
    bx0 = Bm[0]
    frame(ax, bx0, t0, Bm[1], t1 - t0, '차량 플랫폼', N, size=ts, sub='유아용 자동차')
    pts = car(ax, bx0 + 128, 250, s=1.0)
    colx = bx0 + 246                      # 그림 풀이 글 왼쪽 끝
    for key, main, sub in (('cam', '카메라', '차량 위 거치대'), ('sonar', '초음파 센서', '차체 측면')):
        px, py = pts[key]
        lead(ax, [(px, py), (colx - 8, py)])
        stack(ax, colx, py, [R(main, ms, 700), R(sub, ss, 500, INK2)], gap=6, ha='left')
    box(ax, bx0 + 18, 280, Bm[1] - 36, 64, [R('전동 드릴로 차체 분해', ms, 700), R('자율주행 플랫폼으로 개조', ss, 500, INK2)], N, gap=7)

    # ── 대회 코스
    cx0 = C[0]
    frame(ax, cx0, t0, C[1], t1 - t0, '대회 코스', S, size=ts)
    ix, iw = cx0 + 18, C[1] - 36
    ch, cg = 52, 12
    y = 66
    for kind, name in COURSE:
        kit.rbox(ax, ix, y, iw, ch, r=8, fc=TINT[S][2], ec=TINT[S][0], lw=1.3, z=3)
        icon(ax, kind, ix + 14, y + (ch - 26) / 2)
        label(ax, ix + 14 + 40 + 16, y + ch / 2, name, ms, 600, INK, ha='left')
        y += ch + cg
    label(ax, cx0 + C[1] / 2, y + 16, '같은 구성의 코스 3면', ss, 500, MUTE)

    # ── 모듈 사이 화살표
    g1 = (A[0] + A[1] + bx0) / 2          # 주행 로직 ↔ 차량 사이 가운데
    g2 = (bx0 + Bm[1] + cx0) / 2          # 차량 ↔ 코스 사이 가운데
    arw(ax, [(bx0, ya), (A[0] + A[1], ya)])
    label(ax, g1, ya - 15, '인식 입력')
    arw(ax, [(A[0] + A[1], yb), (bx0, yb)])
    label(ax, g1, yb - 15, '조향 · 주행 제어')
    arw(ax, [(cx0, ya), (bx0 + Bm[1], ya)], ls=(0, (4, 3)))
    label(ax, g2, ya - 15, '주행 환경')
    arw(ax, [(bx0 + Bm[1], yb), (cx0, yb)])
    label(ax, g2, yb - 15, '코스 주행')

    # ── 개발 · 점검
    D = (16, 600)
    frame(ax, D[0], b0, D[1], b1 - b0, '개발 · 점검', Hn, size=ts)
    dy, dh = b0 + 56, 70
    d1 = (lx, lw_)                                    # 주행 로직 블록과 같은 세로줄
    d2 = (bx0 - 70, D[0] + D[1] - 18 - (bx0 - 70))
    box(ax, d1[0], dy, d1[1], dh, [R('노트북', ms, 700), R('코드 작업', ss, 500, INK2)], Hn)
    box(ax, d2[0], dy, d2[1], dh, [R('바닥 트랙 매트', ms, 700), R('주행 점검 · 배선 손보기', ss, 500, INK2)], Hn)
    arw(ax, [(d1[0] + d1[1], dy + dh / 2), (d2[0], dy + dh / 2)])
    ux1 = lx + lw_ / 2
    arw(ax, [(ux1, dy), (ux1, t1)])
    label(ax, ux1 + 10, (t1 + b0) / 2, '로직 개발', ha='left')
    ux2 = bx0 + 70
    arw(ax, [(ux2, dy), (ux2, t1)])
    label(ax, ux2 + 10, (t1 + b0) / 2, '주행 점검', ha='left')

    # ── 대회
    E = (640, W - 16 - 640)
    frame(ax, E[0], b0, E[1], b1 - b0, '대회', B, size=ts)
    pill(ax, E[0] + E[1] - 18, head_cy(b0, ts), R('장려상', ss, 700, WHITE), fc=TINT[B][0], ha='right')
    stack(ax, E[0] + 18, b0 + 98, [R('제3회 미래형자동차 자율주행 SW경진대회', 16, 700),
                                  R('2024.08.16 · 가천대학교 실내체육관', ss, 600, INK2),
                                  R('산업통상자원부 주최 · 가천대학교 주관 · 25개 대학 참가', ss, 500, INK2)], gap=10, ha='left')
    return fig


# ── 1-sm. 시스템 구조(휴대폰 세로) ────────────────────────────────────────────────────────
def arch_phone():
    W = 360
    ms, ss, ts = 14, 12.5, 16
    L, Rr = 22, 338                         # 모듈 왼쪽 · 오른쪽 끝
    ix, iw = L + 16, Rr - L - 32            # 안쪽 상자
    lane = 350                              # 오른쪽 길: 바닥 트랙 점검 → 차량
    band = 28                               # 모듈 사이(화살표 이름 자리)
    top = 42                                # 모듈 위 끝 → 안쪽 상자
    c0 = 6
    c1 = c0 + top + 32 + 6 + 32 + 10
    v0 = c1 + band
    v1 = v0 + 172
    l0 = v1 + band
    l1 = l0 + top + 34 + 10
    d0 = l1 + band
    d1 = d0 + top + 34 + 10
    e0 = d1 + 10
    e1 = e0 + 106
    H = e1 + 6
    assert 520 <= H <= 680, H
    fig, ax = kit.canvas(W, H)

    # 대회 코스 — 2 × 2
    frame(ax, L, c0, Rr - L, c1 - c0, '대회 코스', S, size=ts, sub='같은 구성의 코스 3면', sub_size=ss)
    cw, chh = (iw - 10) / 2, 32
    for k, (kind, name) in enumerate(COURSE):
        rr, cc = divmod(k, 2)
        x, y = ix + cc * (cw + 10), c0 + top + rr * (chh + 6)
        kit.rbox(ax, x, y, cw, chh, r=7, fc=TINT[S][2], ec=TINT[S][0], lw=1.2, z=3)
        icon(ax, kind, x + 9, y + (chh - 20) / 2, w=36, h=20)
        label(ax, x + 9 + 36 + 11, y + chh / 2, name, ms, 600, INK, ha='left')

    # 차량 플랫폼 — 그림은 왼쪽, 풀이는 오른쪽, 아래 한 줄
    frame(ax, L, v0, Rr - L, v1 - v0, '차량 플랫폼', N, size=ts)
    s = .62
    gy = v0 + 42 + 156 * s
    pts = car(ax, ix + 80, gy, s=s)
    colx = ix + 172
    for key, main, sub in (('cam', '카메라', '차량 위 거치대'), ('sonar', '초음파 센서', '차체 측면')):
        px, py = pts[key]
        lead(ax, [(px, py), (colx - 8, py)])
        stack(ax, colx, py, [R(main, ms, 700), R(sub, ss, 500, INK2)], gap=5, ha='left')
    label(ax, (L + Rr) / 2, gy + 17, '유아용 자동차를 전동 드릴로 분해해 개조', ss, 500, INK2)

    # 코스 ⇄ 차량
    xa, xb = 112, 236
    arw(ax, [(xa, c1), (xa, v0)], head=7, ls=(0, (4, 3)))
    label(ax, xa + 9, (c1 + v0) / 2, '주행 환경', ss, ha='left')
    arw(ax, [(xb, v0), (xb, c1)], head=7)
    label(ax, xb + 9, (c1 + v0) / 2, '코스 주행', ss, ha='left')

    # 주행 로직 — 한 줄 칩
    frame(ax, L, l0, Rr - L, l1 - l0, '주행 로직', P, size=ts)
    ws = [kit.width(t, ms, 600) + 22 for t in LOGIC]
    g = (iw - sum(ws)) / 2
    x = ix
    for t, w in zip(LOGIC, ws):
        box(ax, x, l0 + top, w, 34, [R(t, ms, 600)], P, r=7)
        x += w + g

    # 차량 ⇄ 로직
    arw(ax, [(xa, v1), (xa, l0)], head=7)
    label(ax, xa + 9, (v1 + l0) / 2, '인식 입력', ss, ha='left')
    arw(ax, [(xb, l0), (xb, v1)], head=7)
    label(ax, xb + 9, (v1 + l0) / 2, '조향 · 주행 제어', ss, ha='left')

    # 개발 · 점검
    frame(ax, L, d0, Rr - L, d1 - d0, '개발 · 점검', Hn, size=ts)
    dw = (iw - 26) / 2
    dy, dh = d0 + top, 34
    box(ax, ix, dy, dw, dh, [R('노트북 코드 작업', ms, 600)], Hn, r=7)
    box(ax, ix + dw + 26, dy, dw, dh, [R('바닥 트랙 점검', ms, 600)], Hn, r=7)
    arw(ax, [(ix + dw, dy + dh / 2), (ix + dw + 26, dy + dh / 2)], head=7)
    arw(ax, [(xa, dy), (xa, l1)], head=7)
    label(ax, xa + 9, (l1 + d0) / 2, '로직 개발', ss, ha='left')
    # 바닥 트랙 점검 → 차량(오른쪽 길)
    ly = v0 + 104
    arw(ax, [(ix + 2 * dw + 26, dy + dh / 2), (lane, dy + dh / 2), (lane, ly), (Rr, ly)], head=7)
    label(ax, lane - 9, (l1 + d0) / 2, '주행 점검', ss, ha='right')

    # 대회
    frame(ax, L, e0, Rr - L, e1 - e0, '대회', B, size=ts)
    pill(ax, Rr - 16, head_cy(e0, ts), R('장려상', ss, 700, WHITE), fc=TINT[B][0], ha='right')
    stack(ax, ix, e0 + 73, [R('제3회 미래형자동차 자율주행 SW경진대회', ms, 700),
                            R('2024.08.16 · 가천대학교 실내체육관', ss, 600, INK2),
                            R('산업통상자원부 주최 · 25개 대학 참가', ss, 500, INK2)], gap=7, ha='left')
    return fig


def build():
    kit.save(arch_wide(), 'av-competition-arch.svg')
    kit.save(arch_phone(), 'av-competition-arch-sm.svg')
