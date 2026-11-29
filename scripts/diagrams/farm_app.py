"""AI 재배력 캘린더 앱(farm-app) — 개발 흐름도.

  farm-app-arch.svg / -arch-sm.svg  문제 정의(익산 · 고창 · 논산 농가 · 청년농 인터뷰 → 자료 추가 조사: 농가 수 138만 → 103만 호,
                                    40세 미만 청년 농가 1.2%) → AI 학습(농림축산식품 공공데이터 → RandomForest 결정 트리 1 … N →
                                    다수결 · 평균) → 안드로이드 앱(입력: 작물 · 지역 · 시작일 → AI 재배력 생성 → 캘린더 날짜별 작업),
                                    그리고 공공데이터로 학습한 AI의 수확량 예측 비교(샘플 50개 · 860개).

사실의 근거: Notion 프로젝트 페이지(설명 · 본문), 공부 목록 항목, media/projects/farm-app/01(재배력 캘린더 화면 · RandomForest 카드) ·
02(문제 인식 슬라이드) · 03 · 04(수확량 예측 그래프). 수확량 예측 모델의 종류는 자료에 없어 RandomForest 상자와 잇지 않고
공공데이터에서 바로 잇는다. 트리 그림은 RandomForest를 나타내는 기호, 달력 칸은 화면 모양을 옮긴 예시다.
글자: 넓은 그림 1100 px 폭에 보조 글 13.5 px 이상, 휴대폰 그림 360 px 폭에 12.5 px 이상.
"""
from matplotlib.patches import Circle
from matplotlib.lines import Line2D
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
import kit
from kit import INK, INK2, MUTE, LINE, TINT

WHITE = '#FFFDF9'
SAGE, HONEY, BLUE, PLUM, STONE = (TINT[k] for k in ('sage', 'honey', 'blue', 'plum', 'stone'))
DASH = (0, (5, 3))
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


def mod(ax, x, y, w, h, title, tint, sub=None, size=18, sub_size=13.5, below=False):
    kit.module(ax, x, y, w, h, title, tint, size=size)
    if sub:
        if below:
            kit.text(ax, x + 18, y + 14 + size + sub_size + 8, sub, sub_size, 500, MUTE)
        else:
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


def pill(ax, cx, cy, s, size=13.5, fc=INK, color=WHITE, weight=600, pad=10):
    tw = kit.width(s, size, weight)
    a, d = _ext([(s, size, weight)])
    h = a + d + 17
    kit.rbox(ax, cx - tw / 2 - pad, cy - h / 2, tw + 2 * pad, h, r=h / 2, fc=fc, ec='none', lw=0, z=7)
    kit.text(ax, cx, base([(s, size, weight)], cy), s, size, weight, color, ha='center', z=8)
    return tw + 2 * pad


def chip(ax, x, y, w, h, runs, tint, solid=True, r=7, ha='center', pad=12, z=5):
    edge, bg, fill = tint
    kit.rbox(ax, x, y, w, h, r=r, fc=fill if solid else WHITE, ec=edge, lw=1.0, z=z)
    if ha == 'center':
        runs_c(ax, x + w / 2, y + h / 2, runs, z=z + 1)
    else:
        runs_c(ax, x + pad, y + h / 2, runs, ha='left', z=z + 1)


def tree(ax, cx, y0, w, h, rr=5.0, lw=1.1):
    """결정 트리 기호 — 뿌리 1 · 가지 2 · 잎 4(01 슬라이드의 RandomForest 그림처럼 초록 · 파랑 마디)"""
    lv = [[cx], [cx - w / 4, cx + w / 4], [cx - w * 3 / 8, cx - w / 8, cx + w / 8, cx + w * 3 / 8]]
    ys = [y0, y0 + h / 2, y0 + h]
    cols = [[SAGE[0]], [BLUE[0], SAGE[0]], [BLUE[0], BLUE[0], SAGE[0], BLUE[0]]]
    for i in range(2):
        for j, x in enumerate(lv[i]):
            for x2 in lv[i + 1][2 * j:2 * j + 2]:
                seg(ax, [(x, ys[i]), (x2, ys[i + 1])], color=INK2, lw=lw, z=4)
    for i in range(3):
        for x, c in zip(lv[i], cols[i]):
            ax.add_patch(Circle((x, ys[i]), rr, fc=c, ec=WHITE, lw=.8 * kit.PT, zorder=5))


def month(ax, x, y, cell, gap, hl=27, first=0, days=30, rows=5, tint=BLUE):
    """한 달 칸(7열) — 숫자 없이 모양만. hl 날짜 칸만 진하게. 폭 · 높이를 돌려준다"""
    edge, bg, fill = tint
    for d in range(1, days + 1):
        k = first + d - 1
        rr, cc = divmod(k, 7)
        on = d == hl
        kit.rbox(ax, x + cc * (cell + gap), y + rr * (cell * .8 + gap), cell, cell * .8, r=2,
                 fc=SAGE[0] if on else WHITE, ec=SAGE[0] if on else edge, lw=.8, z=5)
    return 7 * cell + 6 * gap, rows * cell * .8 + (rows - 1) * gap


def marker(ax, x, cy, kind, s=5, color=INK):
    """그래프 범례 기호 — x(실제 수확량) · 점(예측값)"""
    if kind == 'x':
        seg(ax, [(x - s, cy - s), (x + s, cy + s)], color=color, lw=1.6, z=7)
        seg(ax, [(x - s, cy + s), (x + s, cy - s)], color=color, lw=1.6, z=7)
    else:
        ax.add_patch(Circle((x, cy), s * .9, fc=color, ec='none', zorder=7))


# ── 1. 개발 흐름(넓은 그림) ───────────────────────────────────────────────────────────────
def arch():
    W, H = 1100, 560
    fig, ax = kit.canvas(W, H)
    ms, ss = 15, 13.5
    top, bot = 16, 544

    # ── M1 문제 정의
    X1, W1 = 16, 240
    mod(ax, X1, top, W1, bot - top, '문제 정의', 'honey')
    ix, iw = X1 + 18, W1 - 36
    a1 = (ix, 62, iw, 84)
    kit.rbox(ax, *a1, r=8, fc=HONEY[2], ec=HONEY[0], lw=1.3, z=3)
    tw = kit.width('현장 인터뷰', ms, 700)
    bx0 = ix + (iw - (22 + 6 + tw)) / 2
    badge(ax, bx0 + 11, 84, 1)
    say_c(ax, bx0 + 28, 84, '현장 인터뷰', ms, 700, INK, ha='left')
    say_c(ax, ix + iw / 2, 108, '익산 · 고창 · 논산', ss, 500, INK2)
    say_c(ax, ix + iw / 2, 128, '농가 · 청년농', ss, 500, INK2)
    ar_x = ix + 30
    p0 = 190
    kit.arrow(ax, [(ar_x, a1[1] + a1[3]), (ar_x, p0)])
    say_c(ax, ar_x + 12, (a1[1] + a1[3] + p0) / 2, '답변을 토대로', ss, 600, INK2, ha='left')
    p1 = 398
    kit.rbox(ax, ix, p0, iw, p1 - p0, r=8, fc=WHITE, ec=HONEY[0], lw=1.3, z=3)
    say_c(ax, ix + iw / 2, p0 + 22, '자료 추가 조사', ms, 700, INK)
    sx, sw = ix + 12, iw - 24
    box(ax, sx, p0 + 42, sw, 72, [[('농가 수 · 2000 → 2020', ss, 500, INK2)], [('138만 → 103만 호', 17, 700, INK)]], HONEY, gap=9)
    box(ax, sx, p0 + 124, sw, 72, [[('40세 미만 청년 농가', ss, 500, INK2)], [('1.2%', 20, 700, INK)]], HONEY, gap=8)
    g = (ix, 420, iw, 72)
    box(ax, *g, [[('초보 농부를 위한', ms, 700, INK)], [('재배 가이드', ms, 700, INK)]], HONEY, solid=False, dashed=True)
    kit.arrow(ax, [(ar_x, p1), (ar_x, g[1])])

    # ── M2 AI 학습
    X2, W2 = 272, 520
    mod(ax, X2, top, W2, 300 - top, 'AI 학습', 'sage', sub='RandomForest')
    c2 = 580                                           # 데이터 · 다수결 · 재배력 생성이 같은 세로줄
    b1 = (c2 - 105, 54, 210, 40)
    box(ax, *b1, [[('농림축산식품 공공데이터', ms, 700, INK)]], SAGE)
    fp = (X2 + 20, 120, W2 - 40, 104)                  # 숲(결정 트리 여러 개)
    kit.rbox(ax, *fp, r=8, fc=WHITE, ec=SAGE[0], lw=1.3, z=3)
    kit.arrow(ax, [(c2, b1[1] + b1[3]), (c2, fp[1])])
    blabel(ax, c2 - 12, (b1[1] + b1[3] + fp[1]) / 2, 2, '학습', ha='right')
    tx = [fp[0] + 92, fp[0] + 212, fp[0] + 400]
    for i, (x, t) in enumerate(zip(tx, ['결정 트리 1', '결정 트리 2', '결정 트리 N'])):
        tree(ax, x, fp[1] + 18, 84, 40)
        say_c(ax, x, fp[1] + 86, t, ss, 600, INK2)
    say_c(ax, (tx[1] + tx[2]) / 2, fp[1] + 40, '…', 20, 700, INK2)
    b3 = (c2 - 120, 244, 240, 40)
    kit.arrow(ax, [(c2, fp[1] + fp[3]), (c2, b3[1])])
    box(ax, *b3, [[('다수결 · 평균', ms, 700, INK), (' → 최종 결과', ss, 500, INK2)]], SAGE)

    # ── M4 수확량 예측 비교
    X4 = X2 + W2 + 16
    W4 = W - 16 - X4
    mod(ax, X4, top, W4, 300 - top, '', 'stone')
    blabel(ax, X4 + 18, top + 25, 5, '수확량 예측 비교', size=17, ha='left', color=INK, weight=700)
    dx, dw = X4 + 18, W4 - 36
    d1 = (dx, 60, dw, 96)
    kit.rbox(ax, *d1, r=8, fc=STONE[2], ec=STONE[0], lw=1.3, z=3)
    say_c(ax, dx + dw / 2, d1[1] + 22, '샘플 50개', ms, 700, INK)
    lw1 = kit.width('실제 수확량', ss, 600)
    lw2 = kit.width('예측값', ss, 600)
    tot = 14 + 6 + lw1 + 18 + 14 + 6 + lw2
    lx = dx + (dw - tot) / 2
    marker(ax, lx + 7, d1[1] + 48, 'x')
    say_c(ax, lx + 20, d1[1] + 48, '실제 수확량', ss, 600, INK, ha='left')
    lx2 = lx + 20 + lw1 + 18
    marker(ax, lx2 + 7, d1[1] + 48, 'o', color=BLUE[0])
    say_c(ax, lx2 + 20, d1[1] + 48, '예측값', ss, 600, INK, ha='left')
    say_c(ax, dx + dw / 2, d1[1] + 74, '같은 그래프에 겹쳐 비교', ss, 500, INK2)
    d2 = (dx, 186, dw, 98)
    kit.arrow(ax, [(dx + dw / 2, d1[1] + d1[3]), (dx + dw / 2, d2[1])])
    box(ax, *d2, [[('샘플 860개', ms, 700, INK)], [('샘플마다 예측 차이', ss, 500, INK2)], [('차이 = 실제 − 예측', ss, 600, INK)]],
        STONE, solid=False, gap=8)
    ay = b1[1] + b1[3] / 2
    kit.arrow(ax, [(b1[0] + b1[2], ay), (dx, ay)])
    say_c(ax, (b1[0] + b1[2] + X2 + W2) / 2, ay + 18, 'AI 수확량 예측', ss, 600, INK2)

    # ── M3 안드로이드 앱
    X3, Y3 = X2, 316
    mod(ax, X3, Y3, W - 16 - X3, bot - Y3, '안드로이드 앱', 'blue', sub='재배력 캘린더', below=True)
    cy3 = 456
    c1 = (350, cy3 - 36, 140, 72)
    box(ax, *c1, [[('입력', ms, 700, INK)], [('작물 · 지역 · 시작일', ss, 500, INK2)]], BLUE, solid=False)
    kit.arrow(ax, [(c1[0] + c1[2] / 2, c1[1]), (c1[0] + c1[2] / 2, fp[1] + fp[3])])
    say_c(ax, c1[0] + c1[2] / 2 + 12, (300 + Y3) / 2 + 34, '생성 요청', ss, 600, INK2, ha='left')
    cc = (c2 - 82, cy3 - 36, 164, 72)
    kit.rbox(ax, *cc, r=8, fc=BLUE[2], ec=BLUE[0], lw=1.3, z=3)
    tw = kit.width('AI 재배력 생성', ms, 700)
    bx0 = cc[0] + (cc[2] - (22 + 6 + tw)) / 2
    badge(ax, bx0 + 11, cy3 - 12, 3)
    say_c(ax, bx0 + 28, cy3 - 12, 'AI 재배력 생성', ms, 700, INK, ha='left')
    say_c(ax, c2, cy3 + 14, '맞춤형 재배 일정 자동화', ss, 500, INK2)
    kit.arrow(ax, [(c2, b3[1] + b3[3]), (c2, cc[1])])
    say_c(ax, c2 + 12, (300 + Y3) / 2 + 34, '재배 일정', ss, 600, INK2, ha='left')
    kit.arrow(ax, [(g[0] + g[2], cy3), (c1[0], cy3)])
    # 캘린더
    k0 = (770, 344, W - 16 - 18 - 770, 184)
    kit.rbox(ax, *k0, r=8, fc=WHITE, ec=BLUE[0], lw=1.3, z=3)
    kit.arrow(ax, [(cc[0] + cc[2], cy3), (k0[0], cy3)])
    blabel(ax, (cc[0] + cc[2] + k0[0]) / 2, cy3 - 16, 4, '연동')
    kx = k0[0] + 16
    say_c(ax, kx, k0[1] + 22, '재배력 캘린더 · 2025년 6월', ms, 700, INK, ha='left')
    gw, gh = month(ax, kx, k0[1] + 46, 17, 3)
    tx0 = kx + gw + 18
    say_c(ax, tx0, k0[1] + 56, '6월 27일 금요일', ss, 600, INK2, ha='left')
    cw_ = k0[0] + k0[2] - 16 - tx0
    chip(ax, tx0, k0[1] + 72, cw_, 30, [('밑거름', ms, 600, INK)], BLUE, ha='left', pad=10)
    chip(ax, tx0, k0[1] + 108, cw_, 30, [('제초제살포', ms, 600, INK)], BLUE, ha='left', pad=10)
    pill(ax, k0[0] + k0[2] - 16 - (kit.width('예시', ss, 600) + 20) / 2, k0[1] + 22, '예시', ss)
    say_c(ax, kx, k0[1] + k0[3] - 20, '생성된 재배력 확인 · 관리', ss, 500, INK2, ha='left')
    return fig


# ── 1-sm. 개발 흐름(휴대폰 세로) ──────────────────────────────────────────────────────────
def arch_sm():
    W, H = 360, 674
    fig, ax = kit.canvas(W, H)
    ms, ss, ts = 14, 12.5, 16
    MX, MW = 10, 340
    IX, IW = MX + 14, MW - 28
    G = 28

    def link(y0, y1, s):
        kit.arrow(ax, [(IX + 30, y0), (IX + 30, y1)], head=7)
        say_c(ax, IX + 42, (y0 + y1) / 2, s, ss, 600, INK2, ha='left')

    # 문제 정의
    m0 = 6
    mh = 144
    mod(ax, MX, m0, MW, mh, '문제 정의', 'honey', size=ts)
    r1 = (IX, m0 + 40, IW, 32)
    kit.rbox(ax, *r1, r=7, fc=HONEY[2], ec=HONEY[0], lw=1.2, z=3)
    w = blabel(ax, IX + 10, r1[1] + 16, 1, '현장 인터뷰', ss, ha='left', color=INK, weight=700)
    say_c(ax, IX + 10 + w + 8, r1[1] + 16, '익산 · 고창 · 논산 농가 · 청년농', ss, 500, INK2, ha='left')
    hw = (IW - 8) / 2
    box(ax, IX, m0 + 82, hw, 50, [[('138만 → 103만 호', ms, 700, INK)], [('농가 수 2000 → 2020', ss, 500, INK2)]], HONEY, solid=False, gap=6)
    box(ax, IX + hw + 8, m0 + 82, hw, 50, [[('1.2%', ms, 700, INK)], [('40세 미만 청년 농가', ss, 500, INK2)]], HONEY, solid=False, gap=6)
    m1 = m0 + mh

    # AI 학습 — 공공데이터 → 결정 트리 여럿 → 다수결 · 평균
    a0 = m1 + G
    link(m1, a0, '초보 농부를 위한 재배 가이드')
    ah = 160
    mod(ax, MX, a0, MW, ah, 'AI 학습', 'sage', sub='RandomForest', size=ts, sub_size=ss)
    chip(ax, IX, a0 + 40, IW, 30, [('농림축산식품 공공데이터', ms, 700, INK)], SAGE)
    tx = [IX + 96, IX + 166, IX + 270]
    ty = a0 + 82
    for x in tx:
        tree(ax, x, ty, 56, 22, rr=4.2, lw=1.0)
    say_c(ax, (tx[1] + tx[2]) / 2, ty + 11, '…', 16, 700, INK2)
    blabel(ax, IX + 2, ty + 11, 2, '학습', ss, ha='left')
    chip(ax, IX, a0 + 118, IW, 30, [('다수결 · 평균', ms, 700, INK), (' → 최종 결과', ss, 500, INK2)], SAGE)
    a1 = a0 + ah

    # 안드로이드 앱
    p0 = a1 + G
    link(a1, p0, '재배 일정')
    ph = 210
    mod(ax, MX, p0, MW, ph, '안드로이드 앱', 'blue', sub='재배력 캘린더', size=ts, sub_size=ss)
    c1w = 124
    c1 = (IX, p0 + 40, c1w, 50)
    box(ax, *c1, [[('입력', ms, 700, INK)], [('작물 · 지역 · 시작일', ss, 500, INK2)]], BLUE, solid=False, gap=6)
    c2 = (IX + c1w + 22, p0 + 40, IW - c1w - 22, 50)
    kit.rbox(ax, *c2, r=8, fc=BLUE[2], ec=BLUE[0], lw=1.2, z=3)
    tw = kit.width('AI 재배력 생성', ms, 700)
    bx0 = c2[0] + (c2[2] - (21 + 5 + tw)) / 2
    badge(ax, bx0 + 10, c2[1] + 16, 3, ss)
    say_c(ax, bx0 + 26, c2[1] + 16, 'AI 재배력 생성', ms, 700, INK, ha='left')
    say_c(ax, c2[0] + c2[2] / 2, c2[1] + 35, '맞춤형 재배 일정', ss, 500, INK2)
    kit.arrow(ax, [(c1[0] + c1[2], c1[1] + 25), (c2[0], c1[1] + 25)], head=7)
    k0 = (IX, p0 + 118, IW, 84)
    kit.rbox(ax, *k0, r=8, fc=WHITE, ec=BLUE[0], lw=1.2, z=3)
    ax4 = c2[0] + 30
    kit.arrow(ax, [(ax4, c2[1] + c2[3]), (ax4, k0[1])], head=7)
    blabel(ax, ax4 + 10, (c2[1] + c2[3] + k0[1]) / 2, 4, '캘린더 연동', ss, ha='left')
    gw, gh = month(ax, IX + 12, k0[1] + (k0[3] - 61.6) / 2, 13, 2.4)
    tx0 = IX + 12 + gw + 14
    say_c(ax, tx0, k0[1] + 16, '6월 27일 · 예시', ss, 600, INK2, ha='left')
    w1 = kit.width('밑거름', ss, 600) + 18
    chip(ax, tx0, k0[1] + 28, w1, 28, [('밑거름', ss, 600, INK)], BLUE)
    chip(ax, tx0 + w1 + 6, k0[1] + 28, kit.width('제초제살포', ss, 600) + 18, 28, [('제초제살포', ss, 600, INK)], BLUE)
    say_c(ax, tx0, k0[1] + 70, '재배력 확인 · 관리', ss, 500, INK2, ha='left')
    p1 = p0 + ph

    # 수확량 예측 비교
    q0 = p1 + 10
    q1 = H - 6
    mod(ax, MX, q0, MW, q1 - q0, '', 'stone')
    blabel(ax, IX + 2, q0 + 22, 5, '수확량 예측 비교', ms, ha='left', color=INK, weight=700)
    say_c(ax, IX, q0 + 46, '샘플 50개 · 실제 수확량과 예측값 비교', ss, 500, INK2, ha='left')
    say_c(ax, IX, q0 + 67, '샘플 860개 · 차이 = 실제 − 예측', ss, 500, INK2, ha='left')
    return fig


def build():
    kit.save(arch(), 'farm-app-arch.svg')
    kit.save(arch_sm(), 'farm-app-arch-sm.svg')


if __name__ == '__main__':
    kit.start()
    build()
