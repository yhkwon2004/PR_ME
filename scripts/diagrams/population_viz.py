"""서울 생활인구 혼잡도 지도 앱 기획(population-viz) — 서비스 구조도.

  population-viz-arch.svg / -arch-sm.svg  데이터(서울 생활인구 · 지역 주요 이슈 · 과거 시간 패턴) → 분석 · 예측(지도 기반
                                          분포 시각화 · 이슈 연계 탐색 · 혼잡도 예측(구상)) → 앱 화면 탭(홈 · 지도 · 플래너 ·
                                          무장애 · 앱설치) → 사용자 기능(요약 카드 · 혼잡도 4단계 마커 · 엘리베이터 · 휠체어
                                          필터 · 스마트 알림과 대안 장소 추천 · AI 플래너 · 배리어프리 경로).

사실의 근거: Notion 기획 페이지(핵심 기획 · 프로젝트 개요 · 진행 및 의의)와 public/media/projects/population-viz/01 · 02.webp
(홈 · 지도 화면), briefs/projects.json population-viz. 서비스 기획 단계라 혼잡도 예측은 '구상'(점선 상자)으로만 그린다.
화면 속 앱 이름과 장소 개수는 시안 데이터라 쓰지 않는다. 알림 문구는 화면 예시(‘예시’ 표시)이고, 마커 색은 지도 화면 범례 순서
(여유 · 보통 · 혼잡 · 매우혼잡)를 따른다.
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
LANE = ('#8C7B6E', '#F8F4EE', '#E4DBCF')
LEVEL = [('여유', '#4C9A5B'), ('보통', '#D39A2C'), ('혼잡', '#C8473A'), ('매우혼잡', '#7650B0')]   # 지도 범례
S1, S2 = 15, 13.5
P1, P2 = 14, 12.5

# ── 글 조각 ────────────────────────────────────────────────────────────────────────────
_EXT = {}


def ext(s, size, weight):
    k = (s, size, weight)
    if k not in _EXT:
        e = TextPath((0, 0), s, size=size, prop=FontProperties(family='Pretendard', weight=kit.ic.WEIGHT[weight])).get_extents()
        _EXT[k] = (e.x0, e.y0, e.x1, e.y1)
    return _EXT[k]


def asc(size, weight=600):
    return ext('한', size, weight)[3]


def dsc(size, weight=600):
    return -ext('한', size, weight)[1]


def runs_of(row, size=S1, weight=600, color=INK):
    if isinstance(row, str):
        return [(row, size, weight, color)]
    if isinstance(row, tuple):
        return [row]
    return list(row)


def rw(runs):
    return sum(kit.width(s, sz, wt) for s, sz, wt, _ in runs)


def ink_ad(runs):
    """한 줄 runs의 실제 잉크 위(ascent) · 아래(descent) — px"""
    return (max(ext(r[0], r[1], r[2])[3] for r in runs if r[0].strip()),
            max(-ext(r[0], r[1], r[2])[1] for r in runs if r[0].strip()))


def stack(ax, x, cy, rows, ha='center', gap=6.5, z=6):
    """여러 줄 — 줄 간격은 한글 글자 높이 기준, 전체는 실제 잉크의 위아래 가운데가 cy. 잉크 높이를 돌려준다"""
    rows = [runs_of(r) for r in rows]
    ms = [(max(asc(r[1], r[2]) for r in rs), max(dsc(r[1], r[2]) for r in rs)) for rs in rows]
    bl = [0.0]
    for (a0, d0), (a1, d1) in zip(ms, ms[1:]):
        bl.append(bl[-1] + d0 + gap + a1)
    top = ink_ad(rows[0])[0]
    bottom = bl[-1] + ink_ad(rows[-1])[1]
    b0 = cy - (top + bottom) / 2 + top
    for rs, b in zip(rows, bl):
        kit.say(ax, x, b0 + b, rs, ha=ha, z=z)
    return top + bottom


def base(runs, cy):
    """한 줄의 글 아랫줄 — 실제 잉크의 위아래 가운데가 cy"""
    a, d = ink_ad(runs)
    return cy + (a - d) / 2


def box(ax, x, y, w, h, rows, tint, solid=True, ha='center', pad=12, r=8, lw=1.3, fc=None, ec=None, gap=6.5, z=3):
    edge, bg, fill = TINT[tint] if isinstance(tint, str) else tint
    kit.rbox(ax, x, y, w, h, r=r, fc=fc or (fill if solid else WHITE), ec=ec or edge, lw=lw, z=z)
    tx = x + w / 2 if ha == 'center' else x + pad if ha == 'left' else x + w - pad
    stack(ax, tx, y + h / 2, rows, ha=ha, gap=gap)
    return (x, y, w, h)


def pill(ax, cx, cy, s, size=S2, fc=INK, color=WHITE, weight=700, padx=9, ha='center'):
    """알약 꼬리표 — 글 위아래 8 px 이상. ha='right'면 cx가 오른쪽 끝"""
    tw = kit.width(s, size, weight)
    h = asc(size, weight) + dsc(size, weight) + 17
    w = tw + 2 * padx
    x0 = cx - w if ha == 'right' else cx - w / 2
    kit.rbox(ax, x0, cy - h / 2, w, h, r=h / 2, fc=fc, ec='none', lw=0, z=7)
    kit.text(ax, x0 + w / 2, base([(s, size, weight, None)], cy), s, size, weight, color, ha='center', z=8)
    return w


def seg(ax, pts, color=INK2, lw=1.6, ls='-', z=4):
    xs, ys = zip(*pts)
    ax.add_line(Line2D(xs, ys, color=color, lw=lw * kit.PT, ls=ls, zorder=z, solid_capstyle='butt', dash_capstyle='butt'))


def frame(ax, x, y, w, h, title, tint, size=17, sub=None, sub_size=S2):
    """kit.module + 이름 옆 작은 글(보조 글 크기 그대로)"""
    kit.module(ax, x, y, w, h, title, tint, size=size)
    if sub:
        kit.text(ax, x + 18 + kit.width(title, size, 700) + 10, y + 14 + size, sub, sub_size, 500, MUTE)


def lane(ax, x, y, w, h, title, size=17, sub=None, sub_size=S2):
    """보조 줄 — 점선 테두리 · 아주 옅은 바탕(판정 흐름과 이어지지 않음)"""
    edge, bg, _ = LANE
    kit.rbox(ax, x, y, w, h, r=16, fc=bg, ec=edge, lw=1.4, ls=(0, (2.5, 3)), z=1)
    kit.text(ax, x + 18, y + 14 + size, title, size, 700, INK)
    if sub:
        kit.text(ax, x + 18 + kit.width(title, size, 700) + 10, y + 14 + size, sub, sub_size, 500, MUTE)


def pin(ax, cx, cy, r, color):
    """지도 마커 — 동그라미 + 아래 뾰족 + 가운데 흰 점. (cx, cy)는 동그라미 가운데"""
    ax.add_patch(Polygon([(cx - r * .78, cy + r * .5), (cx + r * .78, cy + r * .5), (cx, cy + r * 1.95)], closed=True,
                         fc=color, ec='none', zorder=6))
    ax.add_patch(Circle((cx, cy), r, fc=color, ec='none', zorder=6.1))
    ax.add_patch(Circle((cx, cy), r * .42, fc=WHITE, ec='none', zorder=6.2))


def legend(ax, x, cy, size=S2, r=5.2, gap=12):
    """혼잡도 4단계 — 마커 + 이름을 한 줄로. 폭을 돌려준다"""
    x0 = x
    for name, col in LEVEL:
        pin(ax, x + r, cy - r * .45, r, col)
        rr = [(name, size, 600, INK)]
        w = kit.say(ax, x + 2 * r + 5, base(rr, cy), rr, z=6)
        x += 2 * r + 5 + w + gap
    return x - gap - x0


def dbox(ax, x, y, w, h, rows, tint, gap=6.5):
    """점선 테두리 상자 — 기획 단계의 구상"""
    edge, bg, fill = TINT[tint]
    kit.rbox(ax, x, y, w, h, r=8, fc=WHITE, ec=edge, lw=1.4, ls=(0, (4, 3)), z=3)
    stack(ax, x + w / 2, y + h / 2, rows, gap=gap)


DATA = [('서울 생활인구 데이터', '시간대 · 지역별 분포'), ('지역 주요 이슈', '지역 맥락'), ('과거 시간 패턴', '과거 데이터')]
ANAL = [('지도 기반 분포 시각화', '생활인구 분포 · 변화'), ('이슈 연계 탐색', '데이터 + 지역 이슈'), ('혼잡도 예측', '과거 시간 패턴으로 밀도 예측')]
TABS = ['홈', '지도', '플래너', '무장애']


# ── 넓은 그림 ────────────────────────────────────────────────────────────────────────────
def arch():
    W, H = 1100, 540
    fig, ax = kit.canvas(W, H)
    top, bot = 16, 524
    A = (12, 222); B = (266, 242); C = (542, 150); D = (726, 362)
    frame(ax, A[0], top, A[1], bot - top, '데이터', 'blue')
    frame(ax, B[0], top, B[1], bot - top, '분석 · 예측', 'sage')
    frame(ax, C[0], top, C[1], bot - top, '앱 화면', 'plum', sub='탭')
    frame(ax, D[0], top, D[1], bot - top, '사용자 기능', 'honey', sub='노약자 · 외국인 · 서울 시민')
    blu, sag, plu, hon = (TINT[k][0] for k in ('blue', 'sage', 'plum', 'honey'))

    # A · B — 세 줄, 줄마다 데이터 → 분석
    ax0, aw = A[0] + 14, A[1] - 28
    bx0, bw = B[0] + 14, B[1] - 28
    RY = [130, 250, 370]
    for i, ((n1, s1), (n2, s2), y) in enumerate(zip(DATA, ANAL, RY)):
        box(ax, ax0, y, aw, 60, [n1, (s1, S2, 500, INK2)], 'blue')
        rows = [n2, (s2, S2, 500, INK2)]
        if i == 2:
            dbox(ax, bx0, y, bw, 60, [[(n2, S1, 600, INK), ('  구상', S2, 700, sag)], (s2, S2, 500, INK2)], 'sage')
        else:
            box(ax, bx0, y, bw, 60, rows, 'sage')
        kit.arrow(ax, [(ax0 + aw, y + 30), (bx0, y + 30)])
    # B → 지도 탭: 오른쪽 묶음선
    busx = B[0] + B[1] - 7
    for y in RY:
        seg(ax, [(bx0 + bw, y + 30), (busx, y + 30)])
    seg(ax, [(busx, RY[0] + 30), (busx, RY[2] + 30)])

    # C 앱 화면 — 탭 · D 사용자 기능(줄 맞춤)
    cx0, cw = C[0] + 14, C[1] - 28
    dx0, dw = D[0] + 14, D[1] - 28
    ROWS = [(64, 52), (130, 196), (340, 52), (406, 52)]
    for t, (y, h) in zip(TABS, ROWS):
        box(ax, cx0, y + (h - 52) / 2 if h > 52 else y, cw, 52, [(t, S1 + 1, 700, INK)], 'plum')
        cy = y + h / 2
        kit.arrow(ax, [(cx0 + cw, cy), (dx0, cy)])
    box(ax, cx0, 472, cw, 36, [('앱설치', S2, 600, MUTE)], 'plum', solid=False, lw=1.0)
    # 홈
    box(ax, dx0, 64, dw, 52, ['요약 카드', ('여유 장소 · 모니터링 · 무장애', S2, 500, INK2)], 'honey')
    # 지도
    my0, my1 = 130, 326
    kit.rbox(ax, dx0, my0, dw, my1 - my0, r=10, fc=WHITE, ec=hon, lw=1.3, z=2)
    edge, bg, fill = TINT['honey']
    ix0, iw = dx0 + 8, dw - 16
    kit.rbox(ax, ix0, my0 + 8, iw, 62, r=8, fc=fill, ec=edge, lw=1.1, z=3)
    hr = [('혼잡도 4단계 마커', S1, 700, INK)]
    kit.say(ax, ix0 + 12, base(hr, my0 + 28), hr, z=6)
    legend(ax, ix0 + 12, my0 + 54)
    box(ax, ix0, my0 + 78, iw, 38, ['엘리베이터 · 휠체어 필터'], 'honey', lw=1.1)
    kit.rbox(ax, ix0, my0 + 124, iw, 64, r=8, fc=fill, ec=edge, lw=1.1, z=3)
    hr = [('스마트 알림 · 대안 장소 추천', S1, 700, INK)]
    kit.say(ax, ix0 + 12, base(hr, my0 + 143), hr, z=6)
    pill(ax, ix0 + iw - 10, my0 + 143, '예시', S2, fc=INK, ha='right', padx=9)
    q = [('“강남역 지금 매우 혼잡해요!” → 성수동 · 인사동', S2, 500, INK2)]
    kit.say(ax, ix0 + 12, base(q, my0 + 172), q, z=6)
    # 지도 줄의 분석 → 탭 화살표(묶음선에서)
    jy = ROWS[1][0] + ROWS[1][1] / 2
    kit.arrow(ax, [(busx, jy), (cx0, jy)])
    # 플래너 · 무장애
    box(ax, dx0, 340, dw, 52, ['AI 플래너', ('여행 일정 · 단체 조율', S2, 500, INK2)], 'honey')
    box(ax, dx0, 406, dw, 52, ['배리어프리 경로', ('무장애 · 배리어프리 장소', S2, 500, INK2)], 'honey')
    return fig


# ── 휴대폰 세로 그림 ──────────────────────────────────────────────────────────────────────
def arch_sm():
    W, H = 360, 644
    fig, ax = kit.canvas(W, H)
    MX, MW = 12, 336
    IX, IW = MX + 12, MW - 24
    T = 16
    blu, sag, plu, hon = (TINT[k][0] for k in ('blue', 'sage', 'plum', 'honey'))

    # 1 데이터 · 분석 — 나란히 두 모듈, 줄마다 →
    y = 2
    hw = 156
    Ax, Bx = MX, MX + MW - hw
    frame(ax, Ax, y, hw, 196, '데이터', 'blue', size=T)
    frame(ax, Bx, y, hw, 196, '분석 · 예측', 'sage', size=T)
    D2 = [('서울 생활인구', '시간대 · 지역별'), ('지역 주요 이슈', '지역 맥락'), ('과거 시간 패턴', '과거 데이터')]
    A2 = [('분포 시각화', '지도 기반'), ('이슈 연계 탐색', '데이터 + 이슈'), ('혼잡도 예측', '과거 패턴 · 구상')]
    iw2 = hw - 20
    for i, ((n1, s1), (n2, s2)) in enumerate(zip(D2, A2)):
        yy = y + 40 + i * 50
        box(ax, Ax + 10, yy, iw2, 44, [(n1, P1, 600, INK), (s1, P2, 500, INK2)], 'blue', gap=4.5)
        if i == 2:
            dbox(ax, Bx + 10, yy, iw2, 44, [(n2, P1, 600, INK), (s2, P2, 500, INK2)], 'sage', gap=4.5)
        else:
            box(ax, Bx + 10, yy, iw2, 44, [(n2, P1, 600, INK), (s2, P2, 500, INK2)], 'sage', gap=4.5)
        kit.arrow(ax, [(Ax + 10 + iw2, yy + 22), (Bx + 10, yy + 22)], head=6)
    b1 = y + 196

    # 2 앱 화면 — 탭 막대
    y2 = b1 + 14
    frame(ax, MX, y2, MW, 78, '앱 화면', 'plum', size=T, sub='탭', sub_size=P2)
    tabs = TABS + ['앱설치']
    tw = (IW - 4 * 5) / 5
    tcs = []
    for i, t in enumerate(tabs):
        tx = IX + i * (tw + 5)
        if t == '앱설치':
            box(ax, tx, y2 + 40, tw, 30, [(t, P2, 600, MUTE)], 'plum', solid=False, lw=1.0)
        else:
            box(ax, tx, y2 + 40, tw, 30, [(t, P1, 700, INK)], 'plum')
        tcs.append(tx + tw / 2)
    kit.arrow(ax, [(Bx + hw / 2, b1), (Bx + hw / 2, y2)], head=7)
    b2 = y2 + 78

    # 3 사용자 기능 — 줄 앞에 탭 이름
    y3 = b2 + 14
    kit.arrow(ax, [(MX + MW / 2, b2), (MX + MW / 2, y3)], head=7)
    frame(ax, MX, y3, MW, H - 2 - y3, '사용자 기능', 'honey', size=T, sub='노약자 · 외국인 · 서울 시민', sub_size=P2)
    tagw = 56
    fx, fw = IX + tagw + 6, IW - tagw - 6
    edge, bg, fill = TINT['honey']

    def tag(t, cy):
        pill(ax, IX + tagw / 2, cy, t, P2, fc=plu, padx=(tagw - kit.width(t, P2, 700)) / 2)

    yy = y3 + 40
    box(ax, fx, yy, fw, 30, [[('요약 카드', P1, 600, INK), ('  여유 장소 · 모니터링 · 무장애', P2, 500, INK2)]], 'honey')
    tag('홈', yy + 15)
    yy += 38
    g0 = yy
    kit.rbox(ax, fx, yy, fw, 53, r=8, fc=fill, ec=edge, lw=1.2, z=3)
    hr = [('혼잡도 4단계 마커', P1, 700, INK)]
    kit.say(ax, fx + 10, base(hr, yy + 16), hr, z=6)
    legend(ax, fx + 10, yy + 38, size=P2, r=4.6, gap=9)
    yy += 59
    box(ax, fx, yy, fw, 30, [('엘리베이터 · 휠체어 필터', P1, 600, INK)], 'honey')
    yy += 36
    kit.rbox(ax, fx, yy, fw, 52, r=8, fc=fill, ec=edge, lw=1.2, z=3)
    hr = [('스마트 알림 · 대안 장소 추천', P1, 700, INK)]
    kit.say(ax, fx + 10, base(hr, yy + 15), hr, z=6)
    pill(ax, fx + fw - 8, yy + 15, '예시', P2, fc=INK, ha='right', padx=8)
    q = [('“강남역 지금 매우 혼잡해요!” → 성수동', P2, 500, INK2)]
    kit.say(ax, fx + 10, base(q, yy + 38), q, z=6)
    yy += 52
    tag('지도', (g0 + yy) / 2)
    seg(ax, [(IX + tagw + 3, g0 + 6), (IX + tagw + 3, yy - 6)], color=plu, lw=1.2)
    yy += 8
    box(ax, fx, yy, fw, 30, [[('AI 플래너', P1, 600, INK), ('  여행 일정 · 단체 조율', P2, 500, INK2)]], 'honey')
    tag('플래너', yy + 15)
    yy += 38
    box(ax, fx, yy, fw, 30, [[('배리어프리 경로', P1, 600, INK), ('  배리어프리 장소', P2, 500, INK2)]], 'honey')
    tag('무장애', yy + 15)
    return fig


def build():
    kit.save(arch(), 'population-viz-arch.svg')
    kit.save(arch_sm(), 'population-viz-arch-sm.svg')


if __name__ == '__main__':
    kit.start()
    build()
