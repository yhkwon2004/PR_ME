"""GFOOD · 결식카드 가맹점 · 착한식당 지도 웹 서비스(meal-reservation-app) — 데이터 흐름도.

  meal-reservation-app-arch.svg / -arch-sm.svg  클라이언트(start.html → index.html 지도 · 결식카드 · 착한식당 · 편의점 탭 →
                                                reservation_go.html 예약하기 · 하단 메뉴 search · reservation · profile) ⇄
                                                서버(FastAPI REST: api · crud · db · models · schemas) → MariaDB(stores · menus ·
                                                users · reservations), 그리고 아래 띠의 데이터 적재(공공데이터 CSV → 주소 → 위경도(Kakao API)
                                                → pymysql 적재 → stores). 번호는 Notion '데이터 흐름' 다섯 단계(① 지도 로드 ② 가게 리스트
                                                ③ 마커 표시 ④ 마커 클릭 → store_id ⑤ 상세 정보 → 모달).

사실의 근거: Notion 프로젝트 페이지(개요 · 기술 스택 · 시스템 아키텍처 · 데이터 흐름 · 핵심 기능 구현 · 백엔드/프론트엔드 구조 ·
개발 진행 과정 · 향후 개선 방향)와 media/projects/meal-reservation-app/01(화면 흐름) · 02(ERD) · 03(3계층 구조).
가게 목록 API의 경로, 예약의 서버 저장 여부, 결제 · 자동 추천은 자료에 없어 그리지 않는다(예약 · 결제 연동은 '다음 과제'로만).
지도 그림과 핀은 화면을 나타내는 기호다.
글자: 넓은 그림 1120 px 폭에 보조 글 13.5 px 이상, 휴대폰 그림 360 px 폭에 12.5 px 이상.
"""
from matplotlib.patches import Circle, Polygon
from matplotlib.lines import Line2D
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
import kit
from kit import INK, INK2, MUTE, LINE, TINT

WHITE = '#FFFDF9'
SAGE, HONEY, BLUE, PLUM, STONE = (TINT[k] for k in ('sage', 'honey', 'blue', 'plum', 'stone'))
DASH = (0, (5, 3))
# 지도 탭 · 핀 색 — 결식카드 · 착한식당 · 편의점
CAT = [('결식카드', HONEY[0]), ('착한식당', SAGE[0]), ('편의점', BLUE[0])]
_E = {}


# ── 조각 ────────────────────────────────────────────────────────────────────────────────
def _ext(runs):
    asc = desc = 0
    for r in runs:
        t, sz, wt = r[0], r[1], r[2]
        k = (t, sz, wt)
        if k not in _E:
            e = TextPath((0, 0), t, size=sz, prop=FontProperties(family='Pretendard', weight=kit.ic.WEIGHT[wt])).get_extents()
            _E[k] = (e.y1, -e.y0)
        a, d = _E[k]
        asc, desc = max(asc, a), max(desc, d)
    return asc, desc


def base(runs, cy):
    a, d = _ext(runs)
    return cy + (a - d) / 2


def say_c(ax, x, cy, s, size=15, weight=600, color=INK, ha='center', z=6):
    return kit.text(ax, x, base([(s, size, weight)], cy), s, size, weight, color, ha=ha, z=z)


def runs_c(ax, x, cy, runs, ha='center', z=6):
    return kit.say(ax, x, base(runs, cy), runs, ha=ha, z=z)


def seg(ax, pts, color=INK2, lw=1.6, ls='-', z=4):
    xs, ys = zip(*pts)
    ax.add_line(Line2D(xs, ys, color=color, lw=lw * kit.PT, ls=ls, zorder=z, solid_capstyle='butt', dash_capstyle='butt'))


def box(ax, x, y, w, h, lines, tint, solid=True, dashed=False, gap=6, r=8, z=3):
    """둥근 상자 + 가운데 줄들(잉크 기준). lines: 줄마다 runs"""
    edge, bg, fill = tint
    kit.rbox(ax, x, y, w, h, r=r, fc=fill if solid else WHITE, ec=edge, lw=1.3, ls=DASH if dashed else '-', z=z)
    exts = [_ext(l) for l in lines]
    tot = sum(a + d for a, d in exts) + gap * (len(lines) - 1)
    yy = y + (h - tot) / 2
    for l, (a, d) in zip(lines, exts):
        kit.say(ax, x + w / 2, yy + a, l, ha='center', z=z + 3)
        yy += a + d + gap


def mod(ax, x, y, w, h, title, tint, sub=None, size=18, sub_size=13.5):
    kit.module(ax, x, y, w, h, title, tint, size=size)
    if sub:
        kit.text(ax, x + 18 + kit.width(title, size, 700) + 10, y + 14 + size, sub, sub_size, 500, MUTE)


def badge(ax, cx, cy, n, size=13.5, fc=INK):
    ax.add_patch(Circle((cx, cy), size * .82, fc=fc, ec='none', zorder=8))
    say_c(ax, cx, cy, str(n), size, 700, WHITE, z=9)


def blabel(ax, x, cy, n, s, size=13.5, ha='center', color=INK2, weight=600):
    r = size * .82
    tw = kit.width(s, size, weight)
    w = 2 * r + 6 + tw
    x0 = x - w / 2 if ha == 'center' else x - w if ha == 'right' else x
    badge(ax, x0 + r, cy, n, size)
    say_c(ax, x0 + 2 * r + 6, cy, s, size, weight, color, ha='left')
    return w


def chip(ax, x, y, w, h, runs, tint, solid=True, dashed=False, r=7, ha='center', pad=12, z=5):
    edge, bg, fill = tint
    kit.rbox(ax, x, y, w, h, r=r, fc=fill if solid else WHITE, ec=edge, lw=1.0, ls=(0, (3, 2)) if dashed else '-', z=z)
    if ha == 'center':
        runs_c(ax, x + w / 2, y + h / 2, runs, z=z + 1)
    else:
        runs_c(ax, x + pad, y + h / 2, runs, ha='left', z=z + 1)


def pin(ax, x, y, color, s=9):
    """지도 핀 기호 — 끝(x, y)이 아래 꼭짓점"""
    cy = y - s * 1.55
    ax.add_patch(Polygon([(x, y), (x - s * .62, cy + s * .45), (x + s * .62, cy + s * .45)], closed=True, fc=color, ec='none', zorder=6))
    ax.add_patch(Circle((x, cy), s * .72, fc=color, ec='none', zorder=6))
    ax.add_patch(Circle((x, cy), s * .28, fc=WHITE, ec='none', zorder=6.1))


def mapglyph(ax, x, y, w, h, pins, s=9):
    """지도 기호 — 옅은 바탕 + 길 두 줄 + 유형별 핀"""
    kit.rbox(ax, x, y, w, h, r=6, fc='#EEF2EA', ec=LINE, lw=1.0, z=4)
    seg(ax, [(x + 4, y + h * .62), (x + w - 4, y + h * .38)], color='#FFFFFF', lw=4.2, z=4.2)
    seg(ax, [(x + w * .34, y + 4), (x + w * .46, y + h - 4)], color='#FFFFFF', lw=3.4, z=4.2)
    for fx, fy, k in pins:
        pin(ax, x + fx * w, y + fy * h, CAT[k][1], s)


# ── 1. 데이터 흐름(넓은 그림) ─────────────────────────────────────────────────────────────
def arch():
    W, H = 1120, 580
    fig, ax = kit.canvas(W, H)
    ms, ss = 15, 13.5
    top, bot = 16, 410

    # ── 클라이언트
    CX0, CW0 = 16, 474
    mod(ax, CX0, top, CW0, bot - top, '클라이언트', 'blue', sub='웹 · HTML / CSS / JS · Kakao Map API')
    LX, LW = 34, 162                                   # 왼쪽 줄
    RX, RW = 280, 192                                  # 오른쪽 줄(index.html)
    c1 = (LX, 64, LW, 50)
    box(ax, *c1, [[('start.html', ms, 700, INK)], [('로그인 화면', ss, 500, INK2)]], BLUE, solid=False)
    c2 = (RX, 128, RW, 210)
    kit.rbox(ax, *c2, r=8, fc=BLUE[2], ec=BLUE[0], lw=1.3, z=3)
    runs_c(ax, RX + 14, c2[1] + 22, [('index.html', ms, 700, INK), (' · 지도', ss, 500, INK2)], ha='left')
    tabs = []
    for i, (t, col) in enumerate(CAT):
        if i:
            tabs.append((' · ', ss, 600, MUTE))
        tabs.append((t, ss, 700, col))
    runs_c(ax, RX + 14, c2[1] + 46, tabs, ha='left')
    mp = (RX + 12, c2[1] + 62, RW - 24, 88)
    mapglyph(ax, *mp, [(.12, .42, 0), (.3, .78, 1), (.52, .3, 2), (.22, .2, 1), (.68, .55, 0), (.86, .28, 1)])
    md = (RX + RW - 12 - 86, mp[1] + 44, 86, 36)       # 상세 모달(지도 위에 뜨는 창)
    kit.rbox(ax, *md, r=6, fc=WHITE, ec=INK2, lw=1.2, z=6.5)
    say_c(ax, md[0] + md[2] / 2, md[1] + md[3] / 2, '상세 모달', ss, 700, INK, z=7)
    blabel(ax, RX + 14, c2[1] + 170, 1, '지도 로드', ha='left')
    blabel(ax, RX + 14, c2[1] + 192, 3, '위경도로 마커 표시', ha='left')
    # start → index
    ex = RX + 40
    kit.arrow(ax, [(c1[0] + c1[2], c1[1] + c1[3] / 2), (ex, c1[1] + c1[3] / 2), (ex, c2[1])])
    say_c(ax, (LX + LW + RX) / 2, c1[1] + c1[3] / 2 - 15, '유저 로그인', ss, 600, INK2)
    # index ⇄ reservation_go
    c4 = (LX, 184, LW, 64)
    box(ax, *c4, [[('reservation_go.html', ms, 700, INK)], [('예약하기', ss, 500, INK2)]], BLUE, solid=False)
    ya, yb = c4[1] + 18, c4[1] + c4[3] - 18
    gx = (LX + LW + RX) / 2
    kit.arrow(ax, [(RX, ya), (LX + LW, ya)])
    say_c(ax, gx, ya - 15, '라벨 클릭 시', ss, 600, INK2)
    kit.arrow(ax, [(LX + LW, yb), (RX, yb)])
    say_c(ax, gx, yb + 15, '취소 클릭 시', ss, 600, INK2)
    nx = (LX, 270, LW, 68)
    box(ax, *nx, [[('다음 과제', ss, 700, INK2)], [('카카오 로그인', ss, 500, INK2)], [('예약 · 결제 연동', ss, 500, INK2)]],
        STONE, solid=False, dashed=True, gap=5)
    kit.arrow(ax, [(LX + 40, c4[1] + c4[3]), (LX + 40, nx[1])], ls=(0, (3, 2.5)), color=MUTE, head=8)
    # 하단 메뉴
    c5 = (LX, 352, CX0 + CW0 - 18 - LX, 46)
    kit.rbox(ax, *c5, r=8, fc=WHITE, ec=BLUE[0], lw=1.3, z=3)
    x = LX + 14 + say_c(ax, LX + 14, c5[1] + 23, '하단 메뉴', ss, 700, INK, ha='left') + 12
    for t in ('search.html', 'reservation.html', 'profile.html'):
        w = kit.width(t, ss, 600) + 24
        chip(ax, x, c5[1] + 8, w, 30, [(t, ss, 600, INK)], BLUE)
        x += w + 8
    kit.arrow(ax, [(c2[0] + c2[2] - 40, c2[1] + c2[3]), (c2[0] + c2[2] - 40, c5[1])], head=8)

    # ── 서버
    SX0, SW0 = 590, 180
    mod(ax, SX0, top, SW0, bot - top, '서버', 'sage', sub='FastAPI · REST')
    SX, SW = SX0 + 18, SW0 - 36
    box(ax, SX, 64, SW, 50, [[('models · schemas', ms, 600, INK)], [('DB 모델 · 응답 구조', ss, 500, INK2)]], SAGE, solid=False)
    api = (SX, 140, SW, 138)
    kit.rbox(ax, *api, r=8, fc=SAGE[2], ec=SAGE[0], lw=1.3, z=3)
    runs_c(ax, SX + SW / 2, api[1] + 24, [('api', ms, 700, INK), (' · 라우팅', ss, 500, INK2)])
    ep = (SX + 8, api[1] + 66, SW - 16, 56)
    kit.rbox(ax, *ep, r=6, fc=WHITE, ec=SAGE[0], lw=1.0, z=5)
    say_c(ax, SX + SW / 2, ep[1] + 18, 'GET', ss, 700, SAGE[0])
    say_c(ax, SX + SW / 2, ep[1] + 38, '/stores/{store_id}', ss, 600, INK)
    crud = (SX, 300, SW, 38)
    box(ax, *crud, [[('crud', ms, 700, INK), (' · DB 처리', ss, 500, INK2)]], SAGE)
    dbb = (SX, 358, SW, 38)
    box(ax, *dbb, [[('db', ms, 700, INK), (' · DB 연결', ss, 500, INK2)]], SAGE)
    kit.arrow(ax, [(SX + SW / 2, api[1] + api[3]), (SX + SW / 2, crud[1])])
    kit.arrow(ax, [(SX + SW / 2, crud[1] + crud[3]), (SX + SW / 2, dbb[1])])

    # ── 클라이언트 ⇄ 서버(데이터 흐름 ②④⑤)
    gx0, gx1 = RX + RW, SX
    mx = (CX0 + CW0 + SX0) / 2
    y2, y4, y5 = c2[1] + 34, c2[1] + 92, md[1] + md[3] / 2
    kit.arrow(ax, [(gx0, y2), (gx1, y2)], both=True)
    blabel(ax, mx, y2 - 15, 2, '가게 리스트')
    kit.arrow(ax, [(gx0, y4), (gx1, y4)])
    blabel(ax, mx, y4 - 15, 4, 'store_id')
    kit.arrow(ax, [(gx1, y5), (gx0, y5)])
    blabel(ax, mx, y5 + 16, 5, '상세 정보')

    # ── 데이터베이스
    DX0 = 826
    DW0 = W - 16 - DX0
    mod(ax, DX0, top, DW0, bot - top, '데이터베이스', 'honey', sub='MariaDB')
    DX, DW = DX0 + 18, DW0 - 36
    us = (DX, 66, DW, 54)
    box(ax, *us, [[('users', ms, 700, INK)], [('kakao_id · name · email', ss, 500, INK2)]], HONEY, solid=False)
    rs = (DX, 156, DW, 74)
    box(ax, *rs, [[('reservations', ms, 700, INK), ('  확장', ss, 600, MUTE)], [('user_idx · store_idx', ss, 500, INK2)],
                  [('reservation_at', ss, 500, INK2)]], HONEY, solid=False, dashed=True, gap=5)
    st = (DX, 270, 128, 126)
    box(ax, *st, [[('stores', ms, 700, INK)], [('name · location', ss, 500, INK2)], [('lat · lng', ss, 500, INK2)],
                  [('business_type', ss, 500, INK2)], [('food_type', ss, 500, INK2)]], HONEY, gap=6)
    mn = (DX + 128 + 20, 270, DW - 128 - 20, 84)
    box(ax, *mn, [[('menus', ms, 700, INK)], [('store_idx', ss, 500, INK2)], [('name · price', ss, 500, INK2)]], HONEY, gap=6)
    kit.arrow(ax, [(mn[0], mn[1] + 26), (st[0] + st[2], mn[1] + 26)], head=8)
    kit.arrow(ax, [(DX + 64, rs[1] + rs[3]), (DX + 64, st[1])], head=8)
    kit.arrow(ax, [(DX + DW - 50, rs[1]), (DX + DW - 50, us[1] + us[3])], head=8)
    say_c(ax, DX + 76, (rs[1] + rs[3] + st[1]) / 2, 'store_idx', ss, 600, MUTE, ha='left')
    say_c(ax, DX + DW - 62, (us[1] + us[3] + rs[1]) / 2, 'user_idx', ss, 600, MUTE, ha='right')
    # 서버 db → stores
    yc = dbb[1] + dbb[3] / 2
    kit.arrow(ax, [(SX + SW, yc), (st[0], yc)])
    say_c(ax, (SX0 + SW0 + DX0) / 2, yc - 15, 'CRUD', ss, 600, INK2)

    # ── 아래 띠: 데이터 적재
    ly0, ly1 = bot + 16, H - 16
    mod(ax, 16, ly0, W - 32, ly1 - ly0, '데이터 적재', 'stone', size=17)
    kit.text(ax, 34, ly0 + 31 + 26, '공공데이터 → DB', ss, 500, MUTE)
    lcy = (ly0 + ly1) / 2 + 6
    lh = 62
    L1 = (210, lcy - lh / 2, 210, lh)
    L2 = (500, lcy - lh / 2, 210, lh)
    L3 = (DX, lcy - lh / 2, DW, lh)
    box(ax, *L1, [[('공공데이터 CSV', ms, 700, INK)], [('결식카드 · 착한식당 · 편의점', ss, 500, INK2)]], STONE)
    box(ax, *L2, [[('주소 → 위경도 좌표', ms, 700, INK)], [('Kakao API', ss, 500, INK2)]], STONE)
    box(ax, *L3, [[('MariaDB 적재', ms, 700, INK)], [('Python · pymysql', ss, 500, INK2)]], STONE)
    kit.arrow(ax, [(L1[0] + L1[2], lcy), (L2[0], lcy)])
    kit.arrow(ax, [(L2[0] + L2[2], lcy), (L3[0], lcy)])
    kit.arrow(ax, [(DX + 64, L3[1]), (DX + 64, st[1] + st[3])])
    return fig


# ── 1-sm. 데이터 흐름(휴대폰 세로) ────────────────────────────────────────────────────────
def arch_sm():
    W, H = 360, 674
    fig, ax = kit.canvas(W, H)
    ms, ss, ts = 14, 12.5, 16
    MX, MW = 10, 340
    IX, IW = MX + 14, MW - 28

    # 클라이언트 — 왼쪽 화면들, 오른쪽 index.html
    c0 = 6
    ch = 236
    mod(ax, MX, c0, MW, ch, '클라이언트', 'blue', sub='웹 · Kakao Map API', size=ts, sub_size=ss)
    lw = 120
    a = (IX, c0 + 40, lw, 30)
    chip(ax, *a, [('start.html', ms, 700, INK)], BLUE, solid=False)
    b = (IX, c0 + 90, lw, 46)
    box(ax, *b, [[('reservation_go', ms, 700, INK)], [('예약하기', ss, 500, INK2)]], BLUE, solid=False, gap=5)
    nb = (IX, c0 + 150, lw, 48)
    box(ax, *nb, [[('다음 과제', ss, 700, INK2)], [('예약 · 결제 연동', ss, 500, INK2)]], STONE, solid=False, dashed=True, gap=5)
    ix = (IX + lw + 28, c0 + 40, IW - lw - 28, 166)
    kit.rbox(ax, *ix, r=8, fc=BLUE[2], ec=BLUE[0], lw=1.2, z=3)
    say_c(ax, ix[0] + 10, ix[1] + 17, 'index.html · 지도', ms, 700, INK, ha='left')
    tabs = []
    for i, (t, col) in enumerate(CAT):
        if i:
            tabs.append((' · ', ss, 600, MUTE))
        tabs.append((t, ss, 700, col))
    runs_c(ax, ix[0] + 10, ix[1] + 37, tabs, ha='left')
    mp = (ix[0] + 10, ix[1] + 50, ix[2] - 20, 62)
    mapglyph(ax, *mp, [(.14, .45, 0), (.34, .84, 1), (.56, .34, 2), (.82, .5, 0), (.26, .24, 1)], s=7.5)
    md = (mp[0] + mp[2] - 70, mp[1] + 28, 70, 28)
    kit.rbox(ax, *md, r=5, fc=WHITE, ec=INK2, lw=1.1, z=6.5)
    say_c(ax, md[0] + md[2] / 2, md[1] + md[3] / 2, '상세 모달', ss, 700, INK, z=7)
    blabel(ax, ix[0] + 10, ix[1] + 128, 1, '지도 로드', ss, ha='left')
    blabel(ax, ix[0] + 10, ix[1] + 149, 3, '마커 표시', ss, ha='left')
    kit.arrow(ax, [(a[0] + a[2], a[1] + 15), (ix[0], a[1] + 15)], head=7)
    kit.arrow(ax, [(ix[0], b[1] + 14), (b[0] + b[2], b[1] + 14)], head=6)
    kit.arrow(ax, [(b[0] + b[2], b[1] + 32), (ix[0], b[1] + 32)], head=6)
    kit.arrow(ax, [(IX + 30, b[1] + b[3]), (IX + 30, nb[1])], ls=(0, (3, 2.5)), color=MUTE, head=6)
    kit.say(ax, IX, base([('하단', ss, 500)], c0 + ch - 16), [('하단 메뉴  ', ss, 700, INK), ('search · reservation · profile', ss, 500, INK2)])
    c1 = c0 + ch

    # 클라이언트 ⇄ 서버
    s0 = c1 + 32
    xs = [IX + 30, IX + 140, IX + 238]
    kit.arrow(ax, [(xs[0], c1), (xs[0], s0)], both=True, head=7)
    blabel(ax, xs[0] + 10, (c1 + s0) / 2, 2, '가게 리스트', ss, ha='left')
    kit.arrow(ax, [(xs[1], c1), (xs[1], s0)], head=7)
    blabel(ax, xs[1] + 10, (c1 + s0) / 2, 4, 'store_id', ss, ha='left')
    kit.arrow(ax, [(xs[2], s0), (xs[2], c1)], head=7)
    blabel(ax, xs[2] + 10, (c1 + s0) / 2, 5, '상세', ss, ha='left')

    # 서버
    sh = 120
    mod(ax, MX, s0, MW, sh, '서버', 'sage', sub='FastAPI · REST', size=ts, sub_size=ss)
    bw = (IW - 2 * 22) / 3
    sx = [IX + i * (bw + 22) for i in range(3)]
    sy, bh = s0 + 38, 46
    for x, t, d in zip(sx, ('api', 'crud', 'db'), ('라우팅', 'DB 처리', 'DB 연결')):
        box(ax, x, sy, bw, bh, [[(t, ms, 700, INK)], [(d, ss, 500, INK2)]], SAGE, gap=4)
    for i in range(2):
        kit.arrow(ax, [(sx[i] + bw, sy + bh / 2), (sx[i + 1], sy + bh / 2)], head=6)
    kit.say(ax, IX, base([('GET', ss, 700)], s0 + 102), [('GET ', ss, 700, SAGE[0]), ('/stores/{store_id}', ss, 600, INK),
                                                         ('  · models · schemas', ss, 500, MUTE)])
    s1 = s0 + sh

    # 서버 → DB
    d0 = s1 + 28
    kit.arrow(ax, [(sx[2] + bw / 2, s1), (sx[2] + bw / 2, d0)], head=7)
    say_c(ax, sx[2] + bw / 2 - 10, (s1 + d0) / 2, 'CRUD', ss, 600, INK2, ha='right')

    # 데이터베이스
    dh = 126
    mod(ax, MX, d0, MW, dh, '데이터베이스', 'honey', sub='MariaDB', size=ts, sub_size=ss)
    hw = (IW - 22) / 2
    rx = [IX, IX + hw + 22]
    r1 = d0 + 40
    r2 = d0 + 86
    chip(ax, rx[0], r1, hw, 30, [('reservations', ss, 700, INK)], HONEY, solid=False, dashed=True)
    chip(ax, rx[1], r1, hw, 30, [('users', ss, 700, INK)], HONEY, solid=False)
    chip(ax, rx[0], r2, hw, 30, [('stores', ss, 700, INK), (' · lat · lng', ss, 500, INK2)], HONEY)
    chip(ax, rx[1], r2, hw, 30, [('menus', ss, 700, INK)], HONEY)
    kit.arrow(ax, [(rx[0] + hw, r1 + 15), (rx[1], r1 + 15)], head=6)
    kit.arrow(ax, [(rx[1], r2 + 15), (rx[0] + hw, r2 + 15)], head=6)
    kit.arrow(ax, [(rx[0] + 30, r1 + 30), (rx[0] + 30, r2)], head=6)
    d1 = d0 + dh

    # 데이터 적재
    l0 = d1 + 28
    kit.arrow(ax, [(rx[0] + 30, l0), (rx[0] + 30, d1)], head=7)
    say_c(ax, rx[0] + 40, (d1 + l0) / 2, '적재', ss, 600, INK2, ha='left')
    l1 = H - 6
    mod(ax, MX, l0, MW, l1 - l0, '데이터 적재', 'stone', size=ts)
    ly = l0 + 38
    lw3 = (IW - 2 * 18) / 3
    lx = [IX + i * (lw3 + 18) for i in range(3)]
    for x, t, d in zip(lx, ('CSV', '위경도', 'pymysql'), ('공공데이터', 'Kakao API', 'DB 적재')):
        box(ax, x, ly, lw3, 44, [[(t, ms, 700, INK)], [(d, ss, 500, INK2)]], STONE, gap=4)
    for i in range(2):
        kit.arrow(ax, [(lx[i] + lw3, ly + 22), (lx[i + 1], ly + 22)], head=6)
    return fig


def build():
    kit.save(arch(), 'meal-reservation-app-arch.svg')
    kit.save(arch_sm(), 'meal-reservation-app-arch-sm.svg')


if __name__ == '__main__':
    kit.start()
    build()
