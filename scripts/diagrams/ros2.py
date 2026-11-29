"""ROS 2 Nav2 웨이포인트 주행(ros2-nav2) — 시스템 구조도.

  ros2-nav2-arch.svg / -arch-sm.svg  03 구조도: Gazebo Classic(turtlebot3_house 월드 · burger 로봇 · 2D LiDAR)
                                     → map.pgm(352×296 px, 3값 점유 격자) → Nav2(AMCL · 비용지도 · Global Planner ·
                                     Controller · Follow Waypoint) ⇄ Gazebo 주행, 그리고 RViz2(Displays · Navigation 2
                                     패널의 한 장면 수치), 바탕은 ROS 2 Humble · Linux.
                                     모듈마다 기술 노트 '처리 흐름' 4단계 꼬리표(1 3D 월드 구성 · 2 LiDAR 2D 지도 ·
                                     3 RViz 시각화 · 4 Follow Waypoint 주행)를 붙여 바로 위 목록과 이어 읽히게 한다.

사실의 근거: src/data/briefs.json ros2-nav2 기술 노트(env · pipeline · deep · records)와 결과(results).
SLAM 도구 · 지도 해상도 · Nav2 플래너/컨트롤러 플러그인 종류 · 웨이포인트 개수 · 토픽 이름은 기록이 없어 그리지 않는다.
지도 칸 그림은 3값(254 빈 공간 · 205 미확인 · 0 장애물)을 보여 주는 예시 — 그림에 '예시'로 적는다.
LiDAR 그림(로봇 둘레 광선)은 센서를 나타내는 기호일 뿐 실제 스캔 값이 아니다.
"""
import math
from matplotlib.patches import Circle
from matplotlib.lines import Line2D
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
import kit
from kit import INK, INK2, MUTE, LINE, TINT

WHITE = '#FFFDF9'
SAGE_E = TINT['sage'][0]
S, Hn, B, P, N = 'sage', 'honey', 'blue', 'plum', 'stone'
# 점유 격자 칸 색 — 254 빈 공간(흰) · 205 미확인(회색) · 0 장애물(검정)
CELL = {'F': (WHITE, LINE), 'U': ('#CBC1B6', '#CBC1B6'), 'W': ('#3A2E26', '#3A2E26')}
LEGEND = [('F', '빈 공간', '254', '58%'), ('U', '미확인', '205', '38%'), ('W', '장애물', '0', '4%')]
# 예시 격자 — 바깥 미확인, 벽, 안쪽 빈 공간, 원기둥 두 칸
GRID = ['UUUUUUUUUU',
        'UWWWWWWWWW',
        'UWFFFFFFFF',
        'UWFFWFFFFF',
        'UWFFFFFFWF']
# 기술 노트 '처리 흐름' 4단계(briefs.json tech.pipeline[].t 그대로)
STEP = {1: '3D 월드 구성', 2: 'LiDAR 2D 지도', 3: 'RViz 시각화', 4: 'Follow Waypoint 주행'}
# RViz2 Displays — 기술 노트 순서(LaserScan · Map · Amcl Particle Swarm · Global Planner · Controller), 칸 색은 그 표시가 오는 모듈
DISPLAYS = [('LaserScan', S), ('Map', Hn), ('Amcl Particle Swarm', B), ('Global Planner', B), ('Controller', B)]
PANEL = [('52 s', '경과'), ('12.94 m', '남은 거리'), ('66 s', '도착까지 예상'), ('0', 'Recoveries')]


# ── 조각 ────────────────────────────────────────────────────────────────────────────────
def ink_base(runs, cy):
    """한 줄 글(runs)의 잉크(실제 글자 모양) 위아래 가운데가 cy에 오도록 하는 글 아랫줄(baseline) y"""
    asc = desc = 0
    for t, sz, wt, _ in runs:
        e = TextPath((0, 0), t, size=sz, prop=FontProperties(family='Pretendard', weight=kit.ic.WEIGHT[wt])).get_extents()
        asc, desc = max(asc, e.y1), max(desc, -e.y0)
    return cy + (asc - desc) / 2


def frame(ax, x, y, w, h, title, tint, size=17, sub_size=13.5, inline=None):
    """kit.module + 이름 옆 작은 글(inline)"""
    kit.module(ax, x, y, w, h, title, tint, size=size, sub=None)
    if inline:
        tw = kit.width(title, size, 700)
        kit.text(ax, x + 18 + tw + 10, y + 14 + size, inline, sub_size, 500, MUTE)


def two(main, sub=None, ms=15, ss=13.5, mw=600):
    rows = [(main, ms, mw, INK)]
    if sub:
        rows.append((sub, ss, 500, INK2))
    return rows


def ink_h(runs):
    """한 줄 글(runs)의 잉크 높이(px)"""
    asc = desc = 0
    for t, sz, wt, _ in runs:
        e = TextPath((0, 0), t, size=sz, prop=FontProperties(family='Pretendard', weight=kit.ic.WEIGHT[wt])).get_extents()
        asc, desc = max(asc, e.y1), max(desc, -e.y0)
    return asc + desc


def pill_h(runs):
    return ink_h(runs) + 17                      # 글 잉크 높이 + 위아래 8.5 px


def step(ax, x, cy, n, size=13.5, ha='right'):
    """처리 흐름 단계 꼬리표 — 어두운 알약 안에 번호(밝게) + 단계 이름. 글 위아래로 8 px 넘게 띄운다. ha='right'면 x가 오른쪽 끝"""
    name = STEP[n]
    w1, w2 = kit.width(str(n), size, 700), kit.width(name, size, 600)
    pad, gap = 11, 7
    runs = [(str(n), size, 700, None), (name, size, 600, None)]
    w, h = pad * 2 + w1 + gap + w2, pill_h(runs)
    x0 = x - w if ha == 'right' else x
    kit.rbox(ax, x0, cy - h / 2, w, h, r=h / 2, fc=INK, ec='none', lw=0, z=7)
    yb = ink_base(runs, cy)
    kit.text(ax, x0 + pad, yb, str(n), size, 700, TINT[Hn][2], z=8)
    kit.text(ax, x0 + pad + w1 + gap, yb, name, size, 600, WHITE, z=8)
    return x0, w


def grid(ax, x, y, cell, gap, rows=GRID, r=2):
    for i, row in enumerate(rows):
        for j, k in enumerate(row):
            fc, ec = CELL[k]
            kit.rbox(ax, x + j * (cell + gap), y + i * (cell + gap), cell, cell, r=r, fc=fc, ec=ec, lw=.8, z=3)
    return len(rows[0]) * cell + (len(rows[0]) - 1) * gap, len(rows) * cell + (len(rows) - 1) * gap


def swatch(ax, x, y, s, key, r=3):
    fc, ec = CELL[key]
    kit.rbox(ax, x, y, s, s, r=r, fc=fc, ec=ec, lw=.9, z=3)


def lidar(ax, cx, cy, rad, robot=13, n=48, lw=.8):
    """로봇 둘레를 훑는 2D LiDAR 기호 — 원판 + 사방 광선 + 가운데 로봇"""
    edge, bg, fill = TINT['sage']
    ax.add_patch(Circle((cx, cy), rad, fc=bg, ec=edge, lw=1.0 * kit.PT, zorder=3.2))
    for k in range(n):
        a = 2 * math.pi * k / n
        ax.add_line(Line2D([cx + robot * math.cos(a), cx + rad * math.cos(a)], [cy + robot * math.sin(a), cy + rad * math.sin(a)],
                           color=edge, lw=lw * kit.PT, alpha=.45, zorder=3.3))
    ax.add_patch(Circle((cx, cy), robot, fc=INK2, ec='none', zorder=3.5))
    ax.add_patch(Circle((cx, cy), robot * .38, fc=WHITE, ec='none', zorder=3.6))


def tick(ax, x, y, s, tint):
    """Displays 목록의 체크 칸 — 색은 그 표시가 오는 모듈"""
    edge, bg, fill = TINT[tint]
    kit.rbox(ax, x, y, s, s, r=3, fc=fill, ec=edge, lw=1.0, z=5)
    ax.add_line(Line2D([x + s * .22, x + s * .43, x + s * .8], [y + s * .52, y + s * .74, y + s * .28],
                       color=edge, lw=1.5 * kit.PT, zorder=5.2, solid_capstyle='round', solid_joinstyle='round'))


def pill(ax, cx, cy, s, size=13.5):
    """'예시' 알약 — kit.tag와 같은 모양, 글 위아래로 8 px 넘게 띄운다"""
    tw = kit.width(s, size, 600)
    h = pill_h([(s, size, 600, None)])
    kit.rbox(ax, cx - tw / 2 - 10, cy - h / 2, tw + 20, h, r=h / 2, fc=INK, ec='none', lw=0, z=7)
    kit.text(ax, cx, ink_base([(s, size, 600, None)], cy), s, size, 600, WHITE, ha='center', z=8)
    return tw + 20


def label(ax, cx, cy, s, size=13.5, ha='center'):
    """화살표 이름 — 잉크 가운데가 cy"""
    kit.text(ax, cx, ink_base([(s, size, 600, None)], cy), s, size, 600, INK2, ha=ha)


def run(ax, x, y, w, h, runs, tint, solid=True):
    """한 줄 상자 — 이름은 굵게, 설명은 보통으로 한 줄에(잉크 기준 세로 가운데)"""
    edge, bg, fill = TINT[tint]
    kit.rbox(ax, x, y, w, h, r=8, fc=fill if solid else WHITE, ec=edge, lw=1.3, z=3)
    kit.say(ax, x + w / 2, ink_base(runs, y + h / 2), runs, ha='center', z=6)


# ── 1. 시스템 구조(넓은 그림) ─────────────────────────────────────────────────────────────
def arch_wide():
    W, H = 1080, 534
    fig, ax = kit.canvas(W, H)
    ms, ss = 15, 13.5
    top, bot = 16, 462
    gx, gw = 16, 200                       # Gazebo
    mx, mw = 300, 372                      # map.pgm · Nav2
    rx, rw = 712, 352                      # RViz2
    lane = (gx + gw + mx) / 2              # Gazebo ↔ 가운데 사이 글 자리
    my1 = 196                              # map.pgm 아래 끝
    ny0 = 214                              # Nav2 위 끝
    tcy = top + 25                         # 모듈 이름 줄의 가운데(꼬리표)

    # ── Gazebo Classic — 1 3D 월드 구성
    frame(ax, gx, top, gw, bot - top, 'Gazebo Classic', S)
    bx, bw = gx + 18, gw - 36
    step(ax, bx, 76, 1, ha='left')
    kit.block(ax, bx, 100, bw, 48, two('turtlebot3_house', '벽 · 방 · 원기둥 장애물'), S)
    ry0, ry1 = 160, 446
    kit.rbox(ax, bx, ry0, bw, ry1 - ry0, r=8, fc=WHITE, ec=TINT[S][0], lw=1.3, z=3)
    lidar(ax, bx + bw / 2, 272, 64)
    kit.lines(ax, bx + bw / 2, 398, [('burger 로봇', ms, 700, INK), ('TurtleBot3 계열 모델', ss, 500, INK2),
                                     ('2D LiDAR · 로봇 둘레 스캔', ss, 500, INK2)], lh=1.45)

    # ── map.pgm — 2 LiDAR 2D 지도
    frame(ax, mx, top, mw, my1 - top, 'map.pgm', Hn, inline='352×296 px')
    ix, iw = mx + 18, mw - 36
    step(ax, ix + iw, tcy, 2)
    pw_ = kit.width('예시', ss, 600) + 20
    pill(ax, ix + pw_ / 2, 84, '예시', ss)
    gy0 = 108
    gw_, gh_ = grid(ax, ix, gy0, 13, 2)
    lx = ix + gw_ + 24
    kit.text(ax, lx, ink_base([('점유 격자 3값 · 비율', ss, 500, None)], 84), '점유 격자 3값 · 비율', ss, 500, MUTE)
    for i, (k, name, v, pct) in enumerate(LEGEND):
        yb = 122 + i * 27
        swatch(ax, lx, yb - 12, 14, k)
        tw = kit.text(ax, lx + 22, yb, name, ms, 600, INK)
        kit.text(ax, lx + 22 + tw + 7, yb, v, ss, 500, MUTE)
        kit.text(ax, ix + iw, yb, pct, ms, 700, INK, ha='right')
    # Gazebo 로봇의 LiDAR → map.pgm
    ay = 174
    kit.arrow(ax, [(bx + bw, ay), (mx, ay)])
    label(ax, lane, ay - 17, 'LiDAR 스캔')

    # ── Nav2 — 4 Follow Waypoint 주행
    frame(ax, mx, ny0, mw, bot - ny0, 'Nav2', B, inline='nav2_bringup')
    s4x, _ = step(ax, ix + iw, ny0 + 25, 4)
    w1, gap_ = 176, 24
    c1, c2, w2 = ix, ix + w1 + gap_, iw - w1 - gap_
    r1, r2, bh = 266, 332, 52
    kit.block(ax, c1, r1, w1, bh, two('AMCL', '입자로 위치 추정'), B)
    kit.block(ax, c2, r1, w2, bh, two('비용지도', '장애물과 거리 두기'), B)
    kit.block(ax, c1, r2, w1, bh, two('Global Planner', '전역 경로'), B)
    kit.block(ax, c2, r2, w2, bh, two('Controller', '경로를 따라 주행'), B)
    kit.arrow(ax, [(c1 + w1, r2 + bh / 2), (c2, r2 + bh / 2)])
    fy, fh = 398, 42
    edge, bg, fill = TINT[B]
    kit.rbox(ax, ix, fy, iw, fh, r=8, fc=fill, ec=edge, lw=1.3, z=3)
    fr = [('Follow Waypoint', ms, 700, INK), (' · 웨이포인트를 따라 주행', ss, 500, INK2)]
    kit.say(ax, ix + iw / 2, ink_base(fr, fy + fh / 2), fr, ha='center', z=6)
    # map.pgm → AMCL(nav2_bringup 글과 4단계 꼬리표 사이로)
    b_end = ix + kit.width('Nav2', 17, 700) + 10 + kit.width('nav2_bringup', ss, 500)
    acx = round((b_end + s4x) / 2)
    kit.arrow(ax, [(acx, my1), (acx, r1)])
    # Gazebo LaserScan → AMCL, Follow Waypoint → Gazebo 로봇 주행
    ly = r1 + bh / 2
    kit.arrow(ax, [(bx + bw, ly), (c1, ly)])
    label(ax, lane, ly - 17, 'LaserScan')
    dy = fy + fh / 2
    kit.arrow(ax, [(ix, dy), (bx + bw, dy)])
    label(ax, lane, dy - 17, '주행')

    # ── RViz2 — 3 RViz 시각화
    frame(ax, rx, top, rw, bot - top, 'RViz2', P, inline='nav2_default_view.rviz')
    px, pw = rx + 18, rw - 36
    step(ax, px + pw, tcy, 3)
    dy0, dy1 = 66, 252
    kit.rbox(ax, px, dy0, pw, dy1 - dy0, r=8, fc=WHITE, ec=TINT[P][0], lw=1.3, z=3)
    kit.text(ax, px + 16, dy0 + 24, 'Displays', ss, 600, MUTE)
    kit.say(ax, px + pw - 16, dy0 + 24, [('Fixed Frame ', ss, 500, MUTE), ('map', ss, 700, INK)], ha='right', z=6)
    ax.add_line(Line2D([px + 12, px + pw - 12], [dy0 + 36, dy0 + 36], color=LINE, lw=.9 * kit.PT, zorder=4))
    ys = {}
    for i, (name, t) in enumerate(DISPLAYS):
        yb = dy0 + 62 + i * 27
        tick(ax, px + 16, yb - 13, 15, t)
        kit.text(ax, px + 42, yb, name, ms, 500, INK)
        ys[name] = yb - 5
    # map.pgm → Map, Nav2(입자 · 경로 · 비용지도) → Displays
    kit.arrow(ax, [(mx + mw, ys['Map']), (px, ys['Map'])])
    jx = (mx + mw + rx) / 2
    kit.arrow(ax, [(mx + mw, ly), (jx, ly), (jx, ys['Global Planner']), (px, ys['Global Planner'])])

    # Navigation 2 패널 — Follow Waypoint 진행 상황
    ny_0, ny_1 = 264, 446
    kit.rbox(ax, px, ny_0, pw, ny_1 - ny_0, r=8, fc=WHITE, ec=TINT[P][0], lw=1.3, z=3)
    kit.text(ax, px + 16, ny_0 + 26, 'Navigation 2 패널', ms, 700, INK)
    kit.text(ax, px + pw - 16, ny_0 + 26, '주행 도중 한 장면', ss, 500, MUTE, ha='right')
    kit.say(ax, px + 16, ny_0 + 50, [('Navigation · Localization · Feedback', ss, 600, INK2), (' active', ss, 700, SAGE_E)])
    tw_, th_, tg = (pw - 32 - 10) / 2, 52, 6
    for i, (v, k) in enumerate(PANEL):
        rr, cc = divmod(i, 2)
        tx, ty = px + 16 + cc * (tw_ + 10), ny_0 + 62 + rr * (th_ + tg)
        kit.block(ax, tx, ty, tw_, th_, [(v, 19, 700, INK), (k, ss, 500, INK2)], P)
    kit.arrow(ax, [(ix + iw, dy), (px, dy)])

    # ── 바탕: ROS 2 Humble · Linux
    edge, bg, fill = TINT[N]
    b0, bh_ = 476, 42
    kit.rbox(ax, 16, b0, W - 32, bh_, r=10, fc=bg, ec=edge, lw=1.3, z=1)
    lr = [('ROS 2 Humble', ms, 700, INK), ('   미들웨어 · /opt/ros/humble 설치본', ss, 500, INK2)]
    rr_ = [('OS  ', ss, 600, MUTE), ('Linux (GNOME 데스크톱)', ss, 500, INK2)]
    kit.say(ax, 34, ink_base(lr, b0 + bh_ / 2), lr)
    kit.say(ax, W - 34, ink_base(lr, b0 + bh_ / 2), rr_, ha='right')
    return fig


# ── 1-sm. 시스템 구조(휴대폰 세로) ────────────────────────────────────────────────────────
def arch_phone():
    W = 360
    ms, ss, ts = 14, 12.5, 16
    L, R = 22, 338                               # 모듈 왼쪽 · 오른쪽 끝
    ix, iw = L + 18, R - L - 36                  # 안쪽 상자 x · 폭
    lane_l, lane_r = 10, 350                     # LaserScan(왼쪽) · 주행(오른쪽) 길
    band = 28                                    # 화살표 이름이 붙는 모듈 사이 띠(글 위아래 8 px)
    h7 = 7
    tdy = 24                                     # 모듈 위 끝 → 꼬리표 가운데(이름 글자의 가운데 높이)
    br = [('ROS 2 Humble', ms, 700, INK), (' · /opt/ros/humble · Linux (GNOME)', ss, 500, INK2)]
    bb = math.ceil(ink_h(br) + 17)
    g0 = 3
    g1 = g0 + 116
    m0, m1 = g1 + band, g1 + band + 112
    n0 = m1 + band
    n1 = n0 + 155
    v0 = n1 + 12
    v1 = v0 + 185
    b0 = v1 + 8
    H = b0 + bb + 2
    assert H <= 679, H
    fig, ax = kit.canvas(W, H)

    # Gazebo Classic — 1
    frame(ax, L, g0, R - L, g1 - g0, 'Gazebo Classic', S, size=ts)
    step(ax, ix + iw, g0 + tdy, 1, size=ss)
    run(ax, ix, g0 + 44, iw, 28, [('turtlebot3_house', ms, 600, INK), (' · 벽 · 방 · 원기둥 장애물', ss, 500, INK2)], S)
    rb0, rbh = g0 + 76, 30
    kit.rbox(ax, ix, rb0, iw, rbh, r=8, fc=WHITE, ec=TINT[S][0], lw=1.3, z=3)
    rcy = rb0 + rbh / 2
    lidar(ax, ix + 22, rcy, 11.5, robot=4.5, n=24, lw=.7)
    rr = [('burger 로봇', ms, 600, INK), (' · TurtleBot3 계열', ss, 500, INK2)]
    kit.say(ax, ix + 42, ink_base(rr, rcy), rr, z=6)

    # map.pgm — 2. 범례는 왼쪽, 예시 격자는 오른쪽
    frame(ax, L, m0, R - L, m1 - m0, 'map.pgm', Hn, size=ts, sub_size=ss, inline='352×296 px')
    step(ax, ix + iw, m0 + tdy, 2, size=ss)
    cell, gap, cols = 9, 1.4, 8
    gwid = cols * cell + (cols - 1) * gap
    gx0, gy0 = ix + iw - gwid, m0 + 44
    gw_, gh_ = grid(ax, gx0, gy0, cell, gap, rows=[r[:cols] for r in GRID[:4]], r=1.5)
    kit.text(ax, gx0 + gw_, m0 + 102.5, '점유 격자', ss, 600, INK2, ha='right')
    pill(ax, gx0 - 8 - (kit.width('예시', ss, 600) + 20) / 2, gy0 + gh_ / 2, '예시', ss)
    for i, (k, name, v, pct) in enumerate(LEGEND):
        yb = m0 + 56 + i * 18
        swatch(ax, ix, yb - 11, 12, k)
        tw = kit.text(ax, ix + 20, yb, name, ms, 600, INK)
        kit.text(ax, ix + 20 + tw + 5, yb, v, ss, 500, MUTE)
        kit.text(ax, ix + 138, yb, pct, ms, 700, INK, ha='right')
    a1x = 280
    kit.arrow(ax, [(a1x, rb0 + rbh), (a1x, m0)], head=h7)
    label(ax, a1x - 9, (g1 + m0) / 2, 'LiDAR 스캔', ss, ha='right')

    # Nav2 — 4. AMCL은 왼쪽(넓은 그림과 같게), 지도 화살표는 이름과 꼬리표 사이로
    frame(ax, L, n0, R - L, n1 - n0, 'Nav2', B, size=ts)
    s4x, _ = step(ax, ix + iw, n0 + tdy, 4, size=ss)
    bw = (iw - 24) / 2
    c1, c2 = ix, ix + bw + 24
    bh = 30
    r1, r2 = n0 + 44, n0 + 80
    for (x, y, t) in ((c1, r1, 'AMCL 위치 추정'), (c2, r1, '비용지도'), (c1, r2, 'Global Planner'), (c2, r2, 'Controller')):
        run(ax, x, y, bw, bh, [(t, ms, 600, INK)], B)
    kit.arrow(ax, [(c1 + bw, r2 + bh / 2), (c2, r2 + bh / 2)], head=h7)
    fy, fh = n0 + 116, 30
    run(ax, ix, fy, iw, fh, [('Follow Waypoint', ms, 700, INK), (' · 웨이포인트를 따라 주행', ss, 500, INK2)], B)
    # map.pgm → AMCL
    a2x = round((ix + kit.width('Nav2', ts, 700) + s4x) / 2)
    kit.arrow(ax, [(a2x, m1), (a2x, r1)], head=h7)
    # LaserScan(왼쪽 길) · 주행(오른쪽 길)
    kit.arrow(ax, [(ix, rcy), (lane_l, rcy), (lane_l, r1 + bh / 2), (c1, r1 + bh / 2)], head=h7)
    label(ax, lane_l + 9, (m1 + n0) / 2, 'LaserScan', ss, ha='left')
    kit.arrow(ax, [(ix + iw, fy + fh / 2), (lane_r, fy + fh / 2), (lane_r, rcy), (ix + iw, rcy)], head=h7)
    label(ax, lane_r - 9, (m1 + n0) / 2, '주행', ss, ha='right')

    # RViz2 — 3
    frame(ax, L, v0, R - L, v1 - v0, 'RViz2', P, size=ts, sub_size=ss, inline='Fixed Frame map')
    step(ax, ix + iw, v0 + tdy, 3, size=ss)
    kit.arrow(ax, [(180, n1), (180, v0)], head=h7)
    rows_ = [[('LaserScan', S), ('Map', Hn), ('Controller', B)], [('Amcl Particle Swarm', B), ('Global Planner', B)]]
    for i, row in enumerate(rows_):
        x = ix
        yb = v0 + 56 + i * 20
        for name, t in row:
            tick(ax, x, yb - 11, 12, t)
            x += 20 + kit.text(ax, x + 20, yb, name, 13, 500, INK) + 14
    p0 = v0 + 86
    p1 = p0 + 90
    kit.rbox(ax, ix, p0, iw, p1 - p0, r=8, fc=WHITE, ec=TINT[P][0], lw=1.3, z=3)
    px = ix + 12
    kit.text(ax, px, p0 + 21, 'Navigation 2 패널', ms, 700, INK)
    kit.text(ax, ix + iw - 12, p0 + 21, '주행 도중 한 장면', ss, 500, MUTE, ha='right')
    kit.say(ax, px, p0 + 40, [('Navigation · Localization · Feedback', ss, 600, INK2), (' active', ss, 700, SAGE_E)], z=6)
    ws = [max(kit.width(v, 15, 700), kit.width(k, ss, 500)) for v, k in PANEL]
    gapc = (iw - 24 - sum(ws)) / 3
    x = px
    for (v, k), w in zip(PANEL, ws):
        kit.text(ax, x, p0 + 62, v, 15, 700, INK)
        kit.text(ax, x, p0 + 79, k, ss, 500, INK2)
        x += w + gapc

    # 바탕 — ROS 2 Humble
    edge, bg, fill = TINT[N]
    kit.rbox(ax, L, b0, R - L, bb, r=8, fc=bg, ec=edge, lw=1.2, z=1)
    kit.say(ax, (L + R) / 2, ink_base(br, b0 + bb / 2), br, ha='center')
    return fig


def build():
    kit.save(arch_wide(), 'ros2-nav2-arch.svg')
    kit.save(arch_phone(), 'ros2-nav2-arch-sm.svg')
