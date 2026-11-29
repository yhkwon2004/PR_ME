"""Pixhawk 자율비행 드론(pixhawk-drone) — 시스템 구조도.

  pixhawk-drone-arch.svg / -arch-sm.svg  03 구조도: 지상국(Mission Planner · 노트북) —경로 · 미션→ Pixhawk, RC 조종기 —조종→ Pixhawk,
                                         기체(쿼드콥터 기반 멀티콥터 · 4개 암 프레임 · 상판 Pixhawk · 마스트 위 GPS 모듈) —위치 정보→ Pixhawk
                                         —비행 제어→ 기체, 기체 —경로를 따라 자율 비행→ 실제 환경 적용(위치 추정 · 경로 추종).
                                         대회 기록 줄: 2023.12.20 ROS 대회(Pixhawk 로버 + ROS 센서 처리 · 주행 알고리즘),
                                         2023.12.22 Adventure Design(Pixhawk 제어 + GPS 데이터 → 위치 인식 · 경로 계획 알고리즘).
                                         바탕은 야외 현장 운용. 모듈마다 기술 노트 4단계(기체 구성 · 경로 계획 · 제어 연계 · 현장 점검 · 운용) 꼬리표.

근거: src/data/briefs.json pixhawk-drone 기술 노트(lead · env · pipeline · deep · records)와 조사 파일(research-mobility.json).
조사 파일의 '모름' 항목 — Pixhawk 세부 모델 · 펌웨어(ArduPilot/PX4), 텔레메트리 무선 장비, 프레임 · 모터 · ESC · 프로펠러 ·
배터리 사양, 비행 로그(횟수 · 웨이포인트 수 · 오차), 로버 사양 — 은 그리지 않는다. 노트북과 Pixhawk 사이 연결 수단도 적지 않는다.
기체 그림은 사진(02)의 구성(4개 암 · 상판의 비행제어기 · 마스트 위 GPS)을 나타내는 기호일 뿐 치수 · 부품이 아니다.
"""
import math
from matplotlib.patches import Circle, Ellipse, Polygon
from matplotlib.lines import Line2D
import kit
from kit import INK, INK2, MUTE, TINT

WHITE = '#FFFDF9'
B, Hn, S, P, N = 'blue', 'honey', 'sage', 'plum', 'stone'   # 지상국 · 비행제어기 · 기체 · 대회 기록 · 현장 운용


# ── 공용 조각 ────────────────────────────────────────────────────────────────────────────
def rows(main, *subs, ms=15, ss=13, mw=700):
    return [(main, ms, mw, INK)] + [(s, ss, 500, INK2) for s in subs]


def step(ax, x, yc, n, s, size=13, ha='right'):
    """기술 노트 4단계 꼬리표 — 어두운 알약 안에 번호(밝게) + 단계 이름. ha='right'면 x가 오른쪽 끝"""
    w1, w2 = kit.width(n, size, 700), kit.width(s, size, 600)
    pad, gap = 10, 7
    w = pad * 2 + w1 + gap + w2
    x0 = x - w if ha == 'right' else x
    kit.rbox(ax, x0, yc - size * .85, w, size * 1.7, r=size * .85, fc=INK, ec='none', lw=0, z=7)
    kit.text(ax, x0 + pad, yc + size * .36, n, size, 700, TINT[Hn][2], z=8)
    kit.text(ax, x0 + pad + w1 + gap, yc + size * .36, s, size, 600, WHITE, z=8)
    return w


def plus(ax, cx, cy, size=18):
    kit.text(ax, cx, cy + size * .36, '+', size, 600, MUTE, ha='center')


def label(ax, cx, y, s, size=14):
    kit.text(ax, cx, y, s, size, 600, INK2, ha='center')


def lead(ax, pts, dot=True):
    """그림 풀이 지시선 — 가는 선 + 끝점"""
    xs, ys = zip(*pts)
    ax.add_line(Line2D(xs, ys, color=INK2, lw=1.0 * kit.PT, zorder=9))
    if dot:
        ax.add_patch(Circle(pts[-1], 2.6, fc=INK2, ec='none', zorder=9.1))


# ── 기체 그림(비스듬히 내려다본 쿼드콥터) ─────────────────────────────────────────────────
def quad(ax, cx, cy, L=100, R=34, k=.45, rot=0, mast=(26, -22), mast_h=62, half=30, box=(18, 12, 10), puck=19, sc=1):
    """4개 암 프레임 · 상판 비행제어기 · 마스트 위 GPS — 지시선 끝점들을 돌려준다(그림 기호일 뿐 치수가 아님)"""
    sage_e, sage_bg, sage_f = TINT[S]
    hon_e, hon_bg, hon_f = TINT[Hn]
    ARM = '#5E7F55'

    def P2(X, Y, Z=0):
        return (cx + X, cy + Y * k - Z)

    tips = []
    for i in range(4):
        a = math.radians(rot + 45 + 90 * i)
        tips.append((L * math.cos(a), L * math.sin(a)))
    pts = {}
    lift = 9 * sc                                  # 프로펠러 원판 높이(암 끝 위)
    for X, Y in sorted(tips, key=lambda t: t[1]):  # 뒤쪽(Y<0) 먼저
        z = 3.2 if Y < 0 else 4.4
        (x0, y0), (x1, y1) = P2(0, 0), P2(X, Y)
        ax.add_line(Line2D([x0, x1], [y0, y1], color=ARM, lw=7 * sc * kit.PT, solid_capstyle='round', zorder=3.1))
        mx, my = x1, y1
        ax.add_patch(Polygon([(mx - 5 * sc, my), (mx + 5 * sc, my), (mx + 5 * sc, my - lift), (mx - 5 * sc, my - lift)], closed=True,
                             fc=INK2, ec='none', zorder=z + .05))
        ax.add_patch(Ellipse((mx, my - lift), 2 * R, 2 * R * k, fc=sage_f, ec=sage_e, lw=1.1 * kit.PT, zorder=z + .1))
        ax.add_patch(Ellipse((mx, my - lift), 9 * sc, (9 * k + 2) * sc, fc=INK2, ec='none', zorder=z + .12))
    lf = [t for t in tips if t[0] < 0 and t[1] > 0][0]
    pts['arm_lf'] = P2(lf[0] * .5, lf[1] * .5)     # 왼쪽 앞 암 중간

    corners = []                                   # 상판(중앙판)
    for i in range(4):
        a = math.radians(rot + 90 * i)
        corners.append(P2(half * math.cos(a) * 1.25, half * math.sin(a) * 1.25))
    ax.add_patch(Polygon(corners, closed=True, fc=sage_f, ec=sage_e, lw=1.2 * kit.PT, zorder=3.5))

    # 마스트(상판 뒤쪽) — 비행제어기 상자보다 뒤에 그린다
    gx, gy = mast
    m0, m1 = P2(gx, gy, 0), P2(gx, gy, mast_h)
    ax.add_line(Line2D([m0[0], m1[0]], [m0[1], m1[1]], color=INK2, lw=2.4 * kit.PT, zorder=3.7))

    # 비행제어기 상자(상판 위)
    bw, bd, bh = box
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    def rp(u, v):
        return (u * ca - v * sa, u * sa + v * ca)
    base = [rp(-bw, -bd), rp(bw, -bd), rp(bw, bd), rp(-bw, bd)]
    top = [P2(X, Y, bh) for X, Y in base]
    bot = [P2(X, Y, 0) for X, Y in base]
    order = sorted(range(4), key=lambda i: base[i][1] + base[(i + 1) % 4][1], reverse=True)
    for i in order[:2]:
        j = (i + 1) % 4
        ax.add_patch(Polygon([bot[i], bot[j], top[j], top[i]], closed=True, fc='#D9A877', ec=hon_e, lw=1.0 * kit.PT, zorder=3.9))
    ax.add_patch(Polygon(top, closed=True, fc=hon_f, ec=hon_e, lw=1.1 * kit.PT, zorder=3.95))
    pts['fc_l'] = (min(p[0] for p in bot) - 1, (min(p[1] for p in bot) + max(p[1] for p in bot)) / 2 - 2)

    # GPS 모듈(마스트 위 원판)
    gr, gt = puck, 6 * sc
    c_lo, c_hi = P2(gx, gy, mast_h), P2(gx, gy, mast_h + gt)
    ax.add_patch(Ellipse(c_lo, 2 * gr, 2 * gr * k, fc='#2A1F18', ec='none', zorder=4.6))
    ax.add_patch(Polygon([(c_lo[0] - gr, c_lo[1]), (c_lo[0] + gr, c_lo[1]), (c_hi[0] + gr, c_hi[1]), (c_hi[0] - gr, c_hi[1])],
                         closed=True, fc='#2A1F18', ec='none', zorder=4.61))
    ax.add_patch(Ellipse(c_hi, 2 * gr, 2 * gr * k, fc='#5B4B3F', ec='#2A1F18', lw=.8 * kit.PT, zorder=4.62))
    pts['gps'] = (c_hi[0] - gr, c_hi[1] + 2)
    return pts


# ── 1. 시스템 구조(넓은 그림) ─────────────────────────────────────────────────────────────
def arch_wide():
    # 916 px로 보일 때도 가장 작은 글(13.5 px)이 11 px을 넘도록 폭 1080 · 보조 글 13.5 px,
    # 1024×768 슬라이드(높이 350 px에 맞춤)에서 덜 작아지도록 비율 2.1
    W, H = 1080, 513
    ms, ss, ts, al, tg = 15, 13.5, 18, 14, 13.5   # 주 글 · 보조 글 · 모듈 이름 · 화살표 이름 · 단계 꼬리표
    fig, ax = kit.canvas(W, H)
    top, bot = 14, 262                       # 윗줄(드론 시스템)
    gx0, gx1 = 14, 256                       # 지상국
    fx0, fx1 = 340, 560                      # 비행제어기
    ax0, ax1 = 644, 1066                     # 기체
    tyc = top + 14 + ts - ts * .36           # 모듈 이름 줄의 가운데 — 꼬리표를 여기에 맞춘다

    def rw(main, *subs):
        return rows(main, *subs, ms=ms, ss=ss)

    # ── 지상국 (GCS)
    kit.module(ax, gx0, top, gx1 - gx0, 182, '지상국 (GCS)', B, size=ts)
    step(ax, gx1 - 16, tyc, '2', '경로 계획', size=tg)
    ix, iw = gx0 + 18, gx1 - gx0 - 36
    mpy, mph = 60, 60
    kit.block(ax, ix, mpy, iw, mph, [('Mission Planner', 17, 700, INK), ('비행 경로 · 미션 설정', ms, 600, INK)], B)
    nby, nbh = 130, 50
    kit.block(ax, ix, nby, iw, nbh, rw('노트북', '현장에서 설정 확인'), B, solid=False)
    # RC 조종기(조종 장비)
    rcy, rch = 210, bot - 210
    kit.block(ax, gx0, rcy, gx1 - gx0, rch, rw('RC 조종기', '조종 장비'), N)

    # ── 비행제어기
    kit.module(ax, fx0, top, fx1 - fx0, bot - top, '비행제어기', Hn, size=ts)
    step(ax, fx1 - 16, tyc, '3', '제어 연계', size=tg)
    px, pw = fx0 + 18, fx1 - fx0 - 36
    py0, py1 = 60, bot - 16
    edge, bg, fill = TINT[Hn]
    kit.rbox(ax, px, py0, pw, py1 - py0, r=8, fc=fill, ec=edge, lw=1.3, z=3)
    pcx = px + pw / 2
    s0 = (py0 + py1) / 2 - 37                # 'Pixhawk' 아랫줄 — 글 묶음(약 110 px)을 상자 가운데에
    kit.text(ax, pcx, s0, 'Pixhawk', 24, 700, INK, ha='center')
    kit.text(ax, pcx, s0 + 28, '기체의 비행 제어', ms, 600, INK2, ha='center')
    ax.add_line(Line2D([px + 30, px + pw - 30], [s0 + 46, s0 + 46], color=edge, lw=.9 * kit.PT, alpha=.6, zorder=4))
    kit.text(ax, pcx, s0 + 70, '계획한 경로를', ss, 500, INK2, ha='center')
    kit.text(ax, pcx, s0 + 89, '비행 제어와 연결', ss, 500, INK2, ha='center')

    # 지상국 → Pixhawk(경로 · 미션), RC → Pixhawk(조종)
    yc = mpy + mph / 2
    kit.arrow(ax, [(ix + iw, yc), (px, yc)])
    label(ax, (gx1 + fx0) / 2, yc - 10, '경로 · 미션', al)
    yr = rcy + rch / 2
    kit.arrow(ax, [(gx1, yr), (px, yr)])
    label(ax, (gx1 + fx0) / 2, yr - 10, '조종', al)

    # ── 기체
    kit.module(ax, ax0, top, ax1 - ax0, bot - top, '기체', S, size=ts, sub='쿼드콥터 기반 멀티콥터')
    step(ax, ax1 - 16, tyc, '1', '기체 구성', size=tg)
    qx0, qx1, qy0, qy1 = ax0 + 18, ax1 - 18, 60, bot - 16
    kit.rbox(ax, qx0, qy0, qx1 - qx0, qy1 - qy0, r=8, fc=WHITE, ec=TINT[S][0], lw=1.3, z=2.5)
    qcx, qcy = 934, 180
    pts = quad(ax, qcx, qcy, L=100, R=28, k=.48)
    tx = qx0 + 18
    # GPS 모듈 — 마스트 위
    g = pts['gps']
    yg = g[1] - 2
    kit.text(ax, tx, yg + 5, 'GPS 모듈', ms, 700, INK)
    kit.text(ax, tx, yg + 25, '마스트 위 · 위치 정보', ss, 500, INK2)
    lead(ax, [(tx + kit.width('GPS 모듈', ms, 700) + 8, yg), (g[0] - 3, yg)], dot=False)
    # Pixhawk — 프레임 상판 위
    f = pts['fc_l']
    kit.text(ax, tx, f[1] + 5, 'Pixhawk', ms, 700, INK)
    kit.text(ax, tx, f[1] + 25, '프레임 상판 위', ss, 500, INK2)
    lead(ax, [(tx + kit.width('Pixhawk', ms, 700) + 8, f[1]), f])
    # 4개 암 프레임
    a_ = pts['arm_lf']
    ya = 227
    kit.text(ax, tx, ya + 5, '4개 암 프레임', ms, 700, INK)
    lead(ax, [(tx + kit.width('4개 암 프레임', ms, 700) + 8, ya), (a_[0], ya), a_])

    # Pixhawk ⇄ 기체: GPS 위치 정보 → Pixhawk, Pixhawk → 비행 제어
    fl = (fx1 + ax0) / 2
    kit.arrow(ax, [(qx0, yg), (px + pw, yg)])
    label(ax, fl, yg - 10, '위치 정보', al)
    kit.arrow(ax, [(px + pw, ya), (qx0, ya)])
    label(ax, fl, ya - 10, '비행 제어', al)

    # ── 대회 기록
    l0, l1 = 276, 447
    kit.module(ax, 14, l0, W - 28, l1 - l0, '대회 기록', P, size=ts, sub='로버와 드론의 Pixhawk · GPS 자율주행')
    r1y, r2y, rh = 321, 381, 52
    cx0, cw = 32, 262
    ca, caw = 318, 180                         # 열 A
    cb, cbw = 526, 206                         # 열 B
    cc, ccw = 820, 228                         # 열 C(결과) — 기체 칸 아래
    for y, d, name in ((r1y, '2023.12.20 · 우수상', 'ROS를 이용한 자율주행 자동차 경진대회'),
                       (r2y, '2023.12.22 · 우수상', 'Adventure Design 경진대회')):
        kit.block(ax, cx0, y, cw, rh, [(d, ss, 600, TINT[P][0]), (name, ms, 700, INK)], P, solid=False)
    kit.block(ax, ca, r1y, caw, rh, rw('Pixhawk 기반 로버', '자율주행 로버 설계 · 제작'), P)
    kit.block(ax, cb, r1y, cbw, rh, rw('ROS 환경', '센서 데이터 처리 · 주행 알고리즘'), P)
    kit.block(ax, cc, r1y, ccw, rh, rw('실제 환경 적용', '위치 추정 · 경로 추종'), P)
    kit.block(ax, ca, r2y, caw, rh, rw('Pixhawk 기반', '제어 시스템'), P)
    kit.block(ax, cb, r2y, cbw, rh, rw('GPS 데이터'), P)
    kit.block(ax, cc, r2y, ccw, rh, rw('이동체 위치 인식 · 경로 계획', '알고리즘 설계'), P)
    for y in (r1y, r2y):
        plus(ax, (ca + caw + cb) / 2, y + rh / 2)
        kit.arrow(ax, [(cb + cbw, y + rh / 2), (cc, y + rh / 2)])
    # 드론(윗줄) → 실제 환경 적용
    dx = cc + ccw / 2
    kit.arrow(ax, [(dx, qy1), (dx, r1y)])
    kit.text(ax, dx - 10, l0 + 14 + ts, '경로를 따라 자율 비행', al, 600, INK2, ha='right')

    # ── 바탕: 야외 현장 운용
    edge, bg, fill = TINT[N]
    by0, bh = 461, 40
    kit.rbox(ax, 14, by0, W - 28, bh, r=10, fc=bg, ec=edge, lw=1.3, z=1)
    sw = step(ax, 32, by0 + bh / 2, '4', '현장 점검 · 운용', size=tg, ha='left')
    kit.say(ax, 32 + sw + 14, by0 + bh / 2 + 5.4, [('야외', ms, 700, INK), ('  인조잔디 필드 · 포장 바닥 구역', ms, 500, INK2)])
    kit.say(ax, W - 32, by0 + bh / 2 + 5, [('노트북 설정 확인 · 기체와 조종 장비 점검 · 팀 단위 운용 준비', ss, 500, INK2)], ha='right')
    return fig


# ── 1-sm. 시스템 구조(휴대폰 세로) ────────────────────────────────────────────────────────
def arch_phone():
    ms, ss, ts = 14, 12.5, 16.5               # ts 16.5 — 모듈 옆 작은 글(ts × .78)도 12.5 px 이상
    W, L, R = 360, 12, 348
    lx = 26                                   # 모듈 안 왼쪽 끝
    rx = 334                                  # 모듈 안 오른쪽 끝

    # 세로 자리(위 → 아래)
    g0, g1 = 6, 106                           # 지상국 + RC 조종기 줄
    by, bh = 48, 50                           # 지상국 안 상자
    f0, f1 = g1 + 30, g1 + 30 + 70            # 비행제어기
    a0 = f1 + 30                              # 기체
    qcy = a0 + 108                            # 기체 그림 가운데
    a1 = a0 + 150
    l0 = a1 + 30                              # 대회 기록
    n0 = l0 + 218                             # 현장 운용 띠
    H = n0 + 38 + 6
    fig, ax = kit.canvas(W, H)

    # ── 지상국 (GCS) + RC 조종기
    gr = 256
    kit.module(ax, L, g0, gr - L, g1 - g0, '지상국 (GCS)', B, size=ts)
    step(ax, gr - 14, g0 + 24, '2', '경로 계획', size=ss)
    kit.block(ax, lx, by, 80, bh, rows('노트북', '설정 확인', ms=ms, ss=ss), B, solid=False)
    mpx, mpw = lx + 88, gr - 14 - (lx + 88)
    kit.block(ax, mpx, by, mpw, bh, rows('Mission Planner', '비행 경로 · 미션 설정', ms=ms, ss=ss), B)
    rcx = gr + 12
    kit.block(ax, rcx, by, R - rcx, bh, rows('RC 조종기', '조종 장비', ms=ms, ss=ss), N)

    # ── 비행제어기
    kit.module(ax, L, f0, R - L, f1 - f0, '', Hn)
    kit.text(ax, lx + 4, f0 + 30, '비행제어기', ts, 700, INK)
    step(ax, lx + 4, f0 + 51, '3', '제어 연계', size=ss, ha='left')
    pxx, pyy, pww, phh = 168, f0 + 9, rx - 168, f1 - f0 - 18
    kit.block(ax, pxx, pyy, pww, phh, [('Pixhawk', 19, 700, INK), ('기체의 비행 제어', ss, 500, INK2)], Hn)
    # 지상국 → Pixhawk(경로 · 미션), RC → Pixhawk(조종)
    xm = 210
    kit.arrow(ax, [(xm, by + bh), (xm, pyy)], head=7)
    yl = (g1 + f0) / 2 + 4.5
    kit.text(ax, xm - 8, yl, '경로 · 미션', ss, 600, INK2, ha='right')
    xr = rcx + (R - rcx) / 2
    kit.arrow(ax, [(xr, by + bh), (xr, pyy)], head=7)
    kit.text(ax, xr - 8, yl, '조종', ss, 600, INK2, ha='right')

    # ── 기체
    kit.module(ax, L, a0, R - L, a1 - a0, '', S)
    tw = kit.text(ax, lx + 4, a0 + 30, '기체', ts, 700, INK)
    sw = step(ax, lx + 4 + tw + 10, a0 + 24, '1', '기체 구성', size=ss, ha='left')
    kit.text(ax, lx + 4 + tw + 10 + sw + 10, a0 + 29, '쿼드콥터 · 4개 암 프레임', ss, 500, MUTE)
    qcx = 250
    pts = quad(ax, qcx, qcy, L=84, R=23, k=.48, mast=(20, -17), mast_h=44, half=22, box=(13, 9, 8), puck=14, sc=.75)
    g = pts['gps']
    yg = g[1] - 1
    kit.say(ax, lx + 4, yg + 5, [('GPS 모듈', ms, 700, INK), (' · 마스트 위', ss, 500, INK2)])
    lead(ax, [(lx + 4 + kit.width('GPS 모듈', ms, 700) + kit.width(' · 마스트 위', ss, 500) + 8, yg), (g[0] - 3, yg)], dot=False)
    f = pts['fc_l']
    kit.say(ax, lx + 4, f[1] + 5, [('Pixhawk', ms, 700, INK), (' · 상판 위', ss, 500, INK2)])
    lead(ax, [(lx + 4 + kit.width('Pixhawk', ms, 700) + kit.width(' · 상판 위', ss, 500) + 8, f[1]), f])
    # Pixhawk ⇄ 기체
    xd, xu = 200, g[0] + 14
    kit.arrow(ax, [(xd, pyy + phh), (xd, a0)], head=7)
    kit.arrow(ax, [(xu, a0), (xu, pyy + phh)], head=7)
    yl2 = (f1 + a0) / 2 + 4.5
    kit.text(ax, xd - 8, yl2, '비행 제어', ss, 600, INK2, ha='right')
    kit.text(ax, xu + 8, yl2, '위치 정보', ss, 600, INK2)

    # ── 대회 기록
    kit.module(ax, L, l0, R - L, n0 - 10 - l0, '대회 기록', P, size=ts, sub='2023 · 우수상')
    ca_w, cc_x = 152, 204
    bh2 = 50
    h1 = l0 + 54
    b1 = h1 + 11
    h2 = b1 + bh2 + 24
    b2 = h2 + 11
    hx = []
    for hy, d, name in ((h1, '12.20', 'ROS를 이용한 자율주행 자동차 경진대회'), (h2, '12.22', 'Adventure Design 경진대회')):
        dw = kit.text(ax, lx, hy, d, ss, 700, TINT[P][0])
        hx.append(lx + dw + 7 + kit.text(ax, lx + dw + 7, hy, name, ms, 700, INK))
    kit.block(ax, lx, b1, ca_w, bh2, rows('Pixhawk 로버 + ROS', '센서 처리 · 주행 알고리즘', ms=ms, ss=ss), P)
    kit.block(ax, cc_x, b1, rx - cc_x, bh2, rows('실제 환경 적용', '위치 추정 · 경로 추종', ms=ms, ss=ss), P)
    kit.block(ax, lx, b2, ca_w, bh2, rows('Pixhawk 제어 시스템', '+ GPS 데이터', ms=ms, ss=ss), P)
    kit.block(ax, cc_x, b2, rx - cc_x, bh2, rows('위치 인식 · 경로 계획', '알고리즘 설계', ms=ms, ss=ss), P)
    for y in (b1, b2):
        kit.arrow(ax, [(lx + ca_w, y + bh2 / 2), (cc_x, y + bh2 / 2)], head=7)
    # 드론 → 실제 환경 적용
    xa = max(314, hx[0] + 16)
    kit.arrow(ax, [(xa, a1), (xa, b1)], head=7)
    kit.text(ax, xa - 8, (a1 + l0) / 2 + 4.5, '경로를 따라 자율 비행', ss, 600, INK2, ha='right')

    # ── 현장 운용
    edge, bg, fill = TINT[N]
    kit.rbox(ax, L, n0, R - L, 38, r=10, fc=bg, ec=edge, lw=1.3, z=1)
    sw = step(ax, lx, n0 + 19, '4', '현장 점검 · 운용', size=ss, ha='left')
    kit.say(ax, lx + sw + 10, n0 + 24, [('야외', ms, 700, INK), ('  인조잔디 필드 · 포장 바닥 구역', 13, 500, INK2)])
    return fig


def build():
    kit.save(arch_wide(), 'pixhawk-drone-arch.svg')
    kit.save(arch_phone(), 'pixhawk-drone-arch-sm.svg')
