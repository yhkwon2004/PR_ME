"""Fact Maze — AI 딥페이크 탐지(ai-detector) 탐지 흐름도.

  ai-detector-arch.svg / -arch-sm.svg  입력(업로드 · 메타데이터 추출 · 512×512 리사이즈) → 물리적 특성 추출(Sobel · ELA · DCT ·
                                       PRNU · GAN · 확산 흔적 · EXIF, 블록마다 만드는 특성 점수 x₁~x₉) → 판정(9개 점수 [0, 1]
                                       정규화 → logit = Σ wᵢxᵢ + bias → P(AI) = σ(logit) → LIKELY_REAL · UNCERTAIN ·
                                       LIKELY_AI/CONFIRMED_AI) → 외부 교차 검증(크로스 검증 엔진 · 4개 외부 소스 · 결과 통합과 신뢰도 계산)
                                       → 결과(AI 확정(메타데이터) · 상세 보고서 · 외부 검증 링크), 그리고 따로 선 온라인 학습 파이프라인.

사실의 근거: public/media/projects/ai-detector/01~06.webp(서비스 화면 · v6 구성도 · 데이터 처리 상세도 · 판정 도식 · 교차 검증 도식 ·
온라인 학습 도식)와 briefs/projects.json ai-detector. 단계 수(7 · 10 · 12단계)는 자료끼리 달라 그리지 않는다.
가중치 · bias 값과 UNCERTAIN · LIKELY_AI 사이 경계는 기록이 없어 기호식과 0~35%(LIKELY_REAL)만 쓴다.
온라인 학습(SGDClassifier)이 판정 가중치와 어떻게 이어지는지는 기록이 없어 둘 사이에 화살표를 긋지 않는다.
점수 꼬리표(x₁~x₉)는 판정 도식의 점수 이름(traceScore · anisoScore · gradStdScore · elaScore · dctHighScore ·
prnu_kurtScore · ganArtifactScore · diffusionScore · metadataScore)을 그 점수를 만드는 분석에 붙인 것이다.
"""
import math
from matplotlib.patches import Ellipse, Rectangle, Arc
from matplotlib.lines import Line2D
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
import kit
from kit import INK, INK2, MUTE, TINT

WHITE = '#FFFDF9'
DASH = (0, (5, 3))
LANE = ('#8C7B6E', '#F8F4EE', '#E4DBCF')            # 온라인 학습 — 흐름 밖의 보조 줄(옅은 바탕)
REAL = ('#4C8744', '#E4EDDC')                       # 판정 칩 — 실제 · 불확실 · AI
UNSURE = ('#AD6229', '#F6E6D3')
FAKE = ('#B5472C', '#F6DAD0')
S1, S2 = 15, 13.5                                    # 넓은 그림: 주 글 · 보조 글
P1, P2 = 14, 12.5                                    # 휴대폰 그림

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


def cylinder(ax, x, y, w, h, rows, tint='sage', ry=8, gap=6.5):
    """외부 소스 — 원통(위 뚜껑 타원 + 몸통 + 아래 반원 선) 안에 글"""
    edge, bg, fill = TINT[tint]
    lw = 1.3 * kit.PT
    ax.add_patch(Rectangle((x, y + ry), w, h - 2 * ry, fc=fill, ec='none', zorder=3))
    ax.add_patch(Ellipse((x + w / 2, y + h - ry), w, 2 * ry, fc=fill, ec='none', zorder=3))
    ax.add_patch(Arc((x + w / 2, y + h - ry), w, 2 * ry, theta1=0, theta2=180, ec=edge, lw=lw, zorder=3.2))
    ax.add_line(Line2D([x, x], [y + ry, y + h - ry], color=edge, lw=lw, zorder=3.2))
    ax.add_line(Line2D([x + w, x + w], [y + ry, y + h - ry], color=edge, lw=lw, zorder=3.2))
    ax.add_patch(Ellipse((x + w / 2, y + ry), w, 2 * ry, fc=bg, ec=edge, lw=lw, zorder=3.3))
    stack(ax, x + w / 2, y + 2 * ry + (h - 2 * ry) / 2, rows, gap=gap)


def sigmoid(ax, x, y, w, h, color):
    """작은 S자 곡선 — σ(logit)"""
    ax.add_line(Line2D([x, x + w], [y + h, y + h], color=color, lw=1.0 * kit.PT, alpha=.55, zorder=5))
    ax.add_line(Line2D([x + w / 2, x + w / 2], [y, y + h], color=color, lw=1.0 * kit.PT, alpha=.55, zorder=5, ls=(0, (2, 2))))
    xs = [x + w * i / 40 for i in range(41)]
    ys = [y + h - h * (1 / (1 + math.exp(-(-6 + 12 * i / 40)))) for i in range(41)]
    ax.add_line(Line2D(xs, ys, color=color, lw=2.0 * kit.PT, zorder=5.1, solid_capstyle='round'))


def analyzer(ax, x, y, w, h, name, sub, tag, tint='blue', size=S1, sub_size=S2, tag_size=S1, padx=8):
    """특성 분석 한 칸 — 왼쪽 이름 · 설명, 오른쪽 가운데 점수 꼬리표(xᵢ)"""
    edge, bg, fill = TINT[tint]
    kit.rbox(ax, x, y, w, h, r=8, fc=fill, ec=edge, lw=1.3, z=3)
    stack(ax, x + 12, y + h / 2, [(name, size, 600, INK), (sub, sub_size, 500, INK2)], ha='left')
    if tag:
        pill(ax, x + w - 10, y + h / 2, tag, tag_size, fc=edge, ha='right', padx=padx)


def chip(ax, x, y, w, h, runs, col, right=None, size=S1):
    """판정 칩 — 색 바탕 + 왼쪽 글(굵게), right는 오른쪽 끝 보조 글"""
    edge, fill = col
    kit.rbox(ax, x, y, w, h, r=8, fc=fill, ec=edge, lw=1.3, z=5)
    kit.say(ax, x + 12, base(runs, y + h / 2), runs, z=6)
    if right:
        kit.say(ax, x + w - 12, base(right, y + h / 2), right, ha='right', z=6)


# ── 넓은 그림 ────────────────────────────────────────────────────────────────────────────
ROWS = [('Sobel 그라디언트', '공분산 · Trace(C) · 이방성', 'x₁–x₃'),
        ('ELA 압축 분석', 'JPEG 재압축 픽셀 차이', 'x₄'),
        ('DCT 주파수', 'low · mid · high 에너지 비율', 'x₅'),
        ('PRNU 센서 노이즈', '중앙값 필터 · 첨도 · 분산', 'x₆'),
        ('GAN · 확산 모델 흔적', '체커보드 · 고주파 감쇠 등', 'x₇ x₈'),
        ('EXIF 분석', '메타데이터 · 소프트웨어', 'x₉')]
SRC = [('GDELT', '뉴스 역방향 검색'), ('Reuters API', '팩트체크 쿼리'),
       ('HuggingFace', 'AI 탐지 모델'), ('MIT Media Lab', '딥페이크 테스트')]


def arch():
    W, H = 1100, 560
    fig, ax = kit.canvas(W, H)
    top, bot = 16, 408                    # 위 줄 모듈
    lo0, lo1 = 432, 548                   # 아래 줄
    A = (12, 156); B = (192, 268); C = (484, 258); D = (772, 316)
    frame(ax, A[0], top, A[1], bot - top, '입력', 'stone')
    frame(ax, B[0], top, B[1], bot - top, '물리적 특성 추출', 'blue', sub='BT.709 휘도 기반')
    frame(ax, C[0], top, C[1], bot - top, '판정', 'plum')
    frame(ax, D[0], top, D[1], bot - top, '외부 교차 검증', 'sage')

    # A 입력 — 업로드 → 메타데이터 추출 → 512×512 리사이즈
    ax0, aw = A[0] + 14, A[1] - 28
    acx = ax0 + aw / 2
    box(ax, ax0, 72, aw, 68, ['사용자 업로드', ('JPG · PNG · WebP', S2, 500, INK2), ('최대 30MB', S2, 500, INK2)], 'stone')
    box(ax, ax0, 186, aw, 52, ['메타데이터 추출', ('EXIF · 소프트웨어', S2, 500, INK2)], 'stone')
    box(ax, ax0, 290, aw, 52, ['픽셀 데이터', ('512×512 리사이즈', S2, 500, INK2)], 'stone')
    kit.arrow(ax, [(acx, 140), (acx, 186)])
    kit.arrow(ax, [(acx, 238), (acx, 290)])

    # B 물리적 특성 추출 — 분석마다 점수 꼬리표
    bx0, bw = B[0] + 14, B[1] - 28
    for i, (n, s_, t) in enumerate(ROWS):
        analyzer(ax, bx0, 68 + i * 55, bw, 51, n, s_, t)
    kit.arrow(ax, [(ax0 + aw, 316), (B[0], 316)])

    # C 판정 — 9개 점수 → logit → σ → 3갈래
    cx0, cw = C[0] + 14, C[1] - 28
    ccx = cx0 + cw / 2
    box(ax, cx0, 66, cw, 50, [('9개 특성 점수', S1, 700, INK), ('x₁ … x₉ · [0, 1] 정규화', S2, 500, INK2)], 'plum')
    kit.arrow(ax, [(ccx, 116), (ccx, 128)])
    box(ax, cx0, 128, cw, 50, [('logit = Σ wᵢxᵢ + bias', 16, 700, INK), ('선형 결합 · 가중치 w₁~w₉', S2, 500, INK2)], 'plum', solid=False)
    kit.arrow(ax, [(ccx, 178), (ccx, 190)])
    edge, bg, fill = TINT['plum']
    kit.rbox(ax, cx0, 190, cw, 50, r=8, fc=fill, ec=edge, lw=1.3, z=3)
    sigmoid(ax, cx0 + 18, 199, 34, 32, edge)
    stack(ax, cx0 + 68, 215, [('P(AI) = σ(logit)', 16, 700, INK), ('시그모이드 활성화', S2, 500, INK2)], ha='left')
    kit.arrow(ax, [(ccx, 240), (ccx, 270)])
    kit.text(ax, ccx + 12, base([('최종 판정 규칙', S2, 600, None)], 255), '최종 판정 규칙', S2, 600, INK2)
    kit.rbox(ax, cx0, 270, cw, 124, r=10, fc=WHITE, ec=edge, lw=1.3, z=3)
    kx, kw = cx0 + 8, cw - 16
    chip(ax, kx, 278, kw, 32, [('LIKELY_REAL', S1, 700, INK)], REAL, right=[('P(AI) 0~35%', S2, 600, REAL[0])])
    chip(ax, kx, 316, kw, 32, [('UNCERTAIN', S1, 700, INK)], UNSURE)
    chip(ax, kx, 354, kw, 32, [('LIKELY_AI · CONFIRMED_AI', S1, 700, INK)], FAKE)
    kit.arrow(ax, [(B[0] + B[1], 91), (C[0], 91)])

    # D 외부 교차 검증 — 엔진 → 4개 외부 소스 → 통합 · 신뢰도
    dx0, dw = D[0] + 14, D[1] - 28
    dcx = dx0 + dw / 2
    box(ax, dx0, 66, dw, 50, ['크로스 검증 엔진', ('내부 분석 결과로 자동 검증 실행', S2, 500, INK2)], 'sage')
    kit.arrow(ax, [(dcx, 116), (dcx, 134)])
    sedge = TINT['sage'][0]
    kit.rbox(ax, dx0, 134, dw, 172, r=10, fc=WHITE, ec=sedge, lw=1.3, z=2)
    cwid = (dw - 20 - 12) / 2
    for i, (n, s_) in enumerate(SRC):
        r_, c_ = divmod(i, 2)
        cylinder(ax, dx0 + 10 + c_ * (cwid + 12), 144 + r_ * 82, cwid, 70, [(n, S1, 700, INK), (s_, S2, 500, INK2)])
    kit.arrow(ax, [(dcx, 306), (dcx, 324)])
    box(ax, dx0, 324, dw, 50, ['검증 결과 통합', ('신뢰도 계산', S2, 500, INK2)], 'sage')
    # 판정 → 교차 검증(모듈 사이 길로)
    gx = (C[0] + C[1] + D[0]) / 2
    kit.arrow(ax, [(C[0] + C[1], 332), (gx, 332), (gx, 91), (D[0], 91)])

    # 아래 오른쪽: 결과
    E = (732, 356)
    frame(ax, E[0], lo0, E[1], lo1 - lo0, '결과', 'honey')
    kit.arrow(ax, [(dcx, 374), (dcx, lo0)])
    kit.text(ax, dcx + 12, base([('사용자에게 결과 제공', S2, 600, None)], 391), '사용자에게 결과 제공', S2, 600, INK2)
    items = [['AI 확정', ('(메타데이터)', S2, 500, INK2)], ['상세 보고서'], ['외부 검증 링크', ('클릭해 재확인', S2, 500, INK2)]]
    ws = [max(rw(runs_of(r)) for r in it) + 24 for it in items]
    ex0, ew = E[0] + 14, E[1] - 28
    g = (ew - sum(ws)) / (len(ws) - 1)
    x = ex0
    for it, w in zip(items, ws):
        box(ax, x, 480, w, 52, it, 'honey', solid=False)
        x += w + g

    # 아래 왼쪽: 온라인 학습(따로 선 파이프라인)
    LW = 696
    lane(ax, 12, lo0, LW, lo1 - lo0, '온라인 학습', sub='빅데이터 파이프라인')
    L = [['빅데이터 수집', ('& 자동 라벨링', S2, 500, INK2)], ['SGDClassifier', ('온라인 학습', S2, 500, INK2)],
         ['수동 라벨링', ('+ 우선순위 학습', S2, 500, INK2)], ['현재 모델 상태', ('수동 라벨링 효과', S2, 500, INK2)]]
    lx0, lw_ = 26, LW - 28
    ag = 32
    bwid = (lw_ - ag * 3) / 4
    for i, it in enumerate(L):
        x = lx0 + i * (bwid + ag)
        box(ax, x, 480, bwid, 52, it, 'stone')
        if i:
            kit.arrow(ax, [(x - ag, 506), (x, 506)])
    return fig


# ── 휴대폰 세로 그림 ──────────────────────────────────────────────────────────────────────
def arch_sm():
    W, H = 360, 680
    fig, ax = kit.canvas(W, H)
    MX, MW = 12, 336
    IX, IW = MX + 12, MW - 24
    cx = MX + MW / 2
    T = 16                                         # 모듈 이름
    edgeB = TINT['blue'][0]

    def mod(y, h, title, tint, sub=None):
        frame(ax, MX, y, MW, h, title, tint, size=T, sub=sub, sub_size=P2)
        return y + h

    def link(y0, y1):
        kit.arrow(ax, [(cx, y0), (cx, y1)], head=8)

    def row(x, y, h, items, tint, gap, solid=True):
        """한 줄 칩 — items: (글, 폭)"""
        for i, (t, w) in enumerate(items):
            box(ax, x, y, w, h, [(t, P1, 600, INK)], tint, solid=solid)
            if i:
                kit.arrow(ax, [(x - gap, y + h / 2), (x, y + h / 2)], head=7)
            x += w + gap

    # 1 입력
    y = 2
    b = mod(y, 78, '입력', 'stone', sub='JPG · PNG · WebP · 최대 30MB')
    it = ['업로드', '메타데이터 추출', '512×512 리사이즈']
    ws = [kit.width(t, P1, 600) + 17 for t in it]
    g = (IW - sum(ws)) / 2
    row(IX, y + 42, 30, list(zip(it, ws)), 'stone', g)

    # 2 물리적 특성 추출 — 2열 × 3줄, 오른쪽에 점수(xᵢ)
    y = b + 12
    link(b, y)
    b = mod(y, 146, '물리적 특성 추출', 'blue', sub='BT.709 휘도 기반')
    PH = [('Sobel', '공분산', 'x₁–x₃'), ('ELA', '재압축', 'x₄'), ('DCT', '주파수', 'x₅'),
          ('PRNU', '센서 노이즈', 'x₆'), ('GAN · 확산', '흔적', 'x₇ x₈'), ('EXIF', '메타데이터', 'x₉')]
    cw2 = (IW - 6) / 2
    for i, (n, s_, t) in enumerate(PH):
        r_, c_ = divmod(i, 2)
        x0, y0 = IX + c_ * (cw2 + 6), y + 40 + r_ * 34
        edge, bg, fill = TINT['blue']
        kit.rbox(ax, x0, y0, cw2, 29, r=7, fc=fill, ec=edge, lw=1.2, z=3)
        rr = [(n, P1, 600, INK), ('  ' + s_, P2, 500, INK2)]
        kit.say(ax, x0 + 10, base(rr, y0 + 14.5), rr, z=6)
        tr = [(t, P1, 700, edge)]
        kit.say(ax, x0 + cw2 - 10, base(tr, y0 + 14.5), tr, ha='right', z=6)

    # 3 판정
    y = b + 12
    link(b, y)
    b = mod(y, 140, '판정', 'plum', sub='9개 특성 점수 · [0, 1] 정규화')
    pe = TINT['plum'][0]
    f1 = [('logit = Σ wᵢxᵢ + bias', P1, 700, INK)]
    f2 = [('P(AI) = σ(logit)', P1, 700, INK)]
    w1 = rw(f1) + 22
    w2 = IW - w1 - 18
    fy = y + 40
    box(ax, IX, fy, w1, 32, [f1], 'plum', solid=False)
    kit.arrow(ax, [(IX + w1, fy + 16), (IX + w1 + 18, fy + 16)], head=7)
    edge, bg, fill = TINT['plum']
    kit.rbox(ax, IX + w1 + 18, fy, w2, 32, r=8, fc=fill, ec=edge, lw=1.3, z=3)
    sigmoid(ax, IX + w1 + 28, fy + 7, 20, 18, edge)
    kit.say(ax, IX + w1 + 56, base(f2, fy + 16), f2, z=6)
    ky = fy + 49
    K = [([('LIKELY_REAL', P1, 600, INK)], [('0~35%', P2, 600, REAL[0])], REAL),
         ([('UNCERTAIN', P1, 600, INK)], None, UNSURE),
         ([('LIKELY_AI', P1, 600, INK)], [('CONFIRMED_AI', P2, 500, INK)], FAKE)]
    kws = [max(rw(a), rw(c) if c else 0) + 16.5 for a, c, _ in K]
    kg = (IW + 4 - sum(kws)) / 2
    x = IX - 2
    fx = IX + w1 + 18 + w2 / 2                       # σ 상자 → 세 갈래
    kcs = [IX - 2 + sum(kws[:i]) + kg * i + kws[i] / 2 for i in range(3)]
    seg(ax, [(fx, fy + 32), (fx, fy + 39)])
    seg(ax, [(kcs[0], fy + 39), (kcs[2], fy + 39)])
    for kc in kcs:
        kit.arrow(ax, [(kc, fy + 39), (kc, ky)], head=6)
    for (a, c, col), w in zip(K, kws):
        kit.rbox(ax, x, ky, w, 44, r=8, fc=col[1], ec=col[0], lw=1.2, z=5)
        stack(ax, x + w / 2, ky + 22, [a, c] if c else [a], gap=4.5)
        x += w + kg

    # 4 외부 교차 검증 + 결과
    y = b + 12
    link(b, y)
    b = mod(y, 192, '외부 교차 검증', 'sage', sub='크로스 검증 엔진')
    cw2 = (IW - 8) / 2
    for i, (n, s_) in enumerate(SRC):
        r_, c_ = divmod(i, 2)
        cylinder(ax, IX + c_ * (cw2 + 8), y + 40 + r_ * 47, cw2, 43, [(n, P1, 700, INK)], ry=6)
    ay0, ay1 = y + 130, y + 156
    kit.arrow(ax, [(cx, ay0), (cx, ay1)], head=7)
    kit.text(ax, cx + 10, base([('결과 통합 · 신뢰도 계산', P2, 600, None)], (ay0 + ay1) / 2), '결과 통합 · 신뢰도 계산', P2, 600, INK2)
    he = TINT['honey'][0]
    lab = [('결과', P2, 700, he)]
    lw_ = rw(lab)
    rit = ['AI 확정', '상세 보고서', '외부 검증 링크']
    rws = [kit.width(t, P1, 600) + 18 for t in rit]
    rg = (IW - lw_ - 10 - sum(rws)) / 2
    kit.say(ax, IX, base(lab, ay1 + 15), lab, z=6)
    x = IX + lw_ + 10
    for t, w in zip(rit, rws):
        box(ax, x, ay1, w, 30, [(t, P1, 600, INK)], 'honey', solid=False)
        x += w + rg

    # 5 온라인 학습(따로 선 줄)
    y = b + 10
    lane(ax, MX, y, MW, H - 2 - y, '온라인 학습', size=T, sub='빅데이터 파이프라인', sub_size=P2)
    it = ['자동 라벨링', 'SGDClassifier', '우선순위 학습']
    ws = [kit.width(t, P1, 600) + 18 for t in it]
    g = (IW - sum(ws)) / 2
    x = IX
    for i, (t, w) in enumerate(zip(it, ws)):
        box(ax, x, y + 38, w, 30, [(t, P1, 600, INK)], 'stone')
        if i:
            kit.arrow(ax, [(x - g, y + 53), (x, y + 53)], head=7)
        x += w + g
    return fig


def build():
    kit.save(arch(), 'ai-detector-arch.svg')
    kit.save(arch_sm(), 'ai-detector-arch-sm.svg')


if __name__ == '__main__':
    kit.start()
    build()
