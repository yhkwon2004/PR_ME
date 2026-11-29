"""발효 백출 식혜(baekchul-sikhye) — 식품 실험 → 측정 데이터 → 데이터 분석 5단계 → 최적 배합 흐름도.

  baekchul-sikhye-arch.svg / -arch-sm.svg
      식품 실험(식품영양공학 2명): 백출 + 식혜 원료 → 배합 조건 설정(실험군) → 식혜 제조 → 품질 데이터 측정
      측정 데이터: 당도(°Bx) · 배합 비율 · 제조 조건 · 기타 측정값
      데이터 분석(컴퓨터소프트웨어공학 1명 · 본인 담당): ① 전처리 ② 기술통계 ③ 상관관계 ④ 실험군 비교 ⑤ 최적 조건 추론
      결과: 최적 배합 조건 → 발효 백출 식혜 → 2024학년도 LINC 3.0 창의대첩 대상(2024.06.25)

사실의 근거: Notion 프로젝트 페이지(팀 구성 · 실험 설계 · 데이터 분석 프로세스 · 프로젝트 데이터 흐름 · Food Science × Data Science),
2024 수상 정리(설탕 없이 자연 발효 · Brix), 발표 자료(media/projects/baekchul-sikhye/02 · 04), 상장(08), awards.json.
실험군 수 · 반복 횟수 · °Bx 값 · 배합비 · 발효 조건 · 분석 도구는 기록이 없어 그리지 않는다.
"""
import math
from matplotlib.patches import Circle, Polygon
import kit
from kit import INK, INK2, MUTE, LINE, TINT

WHITE = '#FFFDF9'
HONEY, STONE, BLUE, SAGE = (TINT[k] for k in ('honey', 'stone', 'blue', 'sage'))


# ── 조각 ────────────────────────────────────────────────────────────────────────────────
def mod(ax, x, y, w, h, title, tint, sub=None, size=17, ssize=13.5):
    kit.module(ax, x, y, w, h, title, tint, size=size)
    if sub:
        kit.text(ax, x + 18 + kit.width(title, size, 700) + 10, y + 14 + size, sub, ssize, 500, MUTE)


def box(ax, x, y, w, h, main, subs=(), tint='sage', solid=True, ms=15, ss=13.5):
    rows = [(main, ms, 700, INK)] + [(s, ss, 500, INK2) for s in subs]
    kit.block(ax, x, y, w, h, rows, tint, solid=solid)
    return (x, y, w, h)


def badge(ax, cx, cy, n, color, r=12, size=14):
    ax.add_patch(Circle((cx, cy), r, fc=color, ec='none', zorder=7))
    kit.text(ax, cx, cy + size * .36, str(n), size, 700, WHITE, ha='center', z=8)


def step(ax, x, y, w, h, n, title, sub, tint, ms=15, ss=13.5, r=12):
    edge, bg, fill = tint
    kit.rbox(ax, x, y, w, h, r=8, fc=WHITE, ec=edge, lw=1.3, z=3)
    cy = y + h / 2
    badge(ax, x + 10 + r, cy, n, edge, r=r, size=ms - 1)
    tx = x + 20 + 2 * r
    if sub:
        kit.text(ax, tx, cy - ss * .34, title, ms, 700, INK)
        kit.text(ax, tx, cy + ms * 1.12, sub, ss, 500, INK2)
    else:
        kit.text(ax, tx, cy + ms * .36, title, ms, 700, INK)


def medal(ax, cx, cy, r, color, fill):
    """상 — 리본 두 갈래 + 원"""
    for s in (-1, 1):
        ax.add_patch(Polygon([(cx + s * r * .15, cy), (cx + s * r * .95, cy), (cx + s * r * .75, cy + r * 2.0),
                              (cx + s * r * .45, cy + r * 1.6), (cx + s * r * .15, cy + r * 2.0)],
                             closed=True, fc=color, ec='none', zorder=6))
    ax.add_patch(Circle((cx, cy), r, fc=fill, ec=color, lw=1.6 * kit.PT, zorder=6.5))
    ax.add_patch(Circle((cx, cy), r * .55, fc='none', ec=color, lw=1.1 * kit.PT, zorder=6.6))


def pill_outline(ax, x, cy, s, size=15, color=INK2, pad=14, h=36):
    tw = kit.width(s, size, 600)
    kit.rbox(ax, x, cy - h / 2, tw + 2 * pad, h, r=h / 2, fc=WHITE, ec=LINE, lw=1.2, z=3)
    kit.text(ax, x + pad, cy + size * .36, s, size, 600, color)
    return tw + 2 * pad


def tagb(ax, cx, cy, s, size=13.5, fc=INK, color=WHITE, weight=600):
    """꼬리표 — 글과 테두리 사이 8 px 이상"""
    tw = kit.width(s, size, weight)
    h = size + 18
    kit.rbox(ax, cx - tw / 2 - 12, cy - h / 2, tw + 24, h, r=h / 2, fc=fc, ec='none', lw=0, z=7)
    kit.text(ax, cx, cy + size * .36, s, size, weight, color, ha='center', z=8)
    return tw + 24


# ── 넓은 그림 ───────────────────────────────────────────────────────────────────────────
def arch():
    W, H = 1100, 536
    fig, ax = kit.canvas(W, H)
    ms, ss = 15, 13.5
    top, bot = 14, 468
    A, B, C, D = (12, 214), (280, 160), (494, 344), (892, 196)
    mod(ax, A[0], top, A[1], bot - top, '식품 실험', 'honey', sub='식품영양공학 2명')
    mod(ax, B[0], top, B[1], bot - top, '측정 데이터', 'stone')
    mod(ax, C[0], top, C[1], bot - top, '데이터 분석', 'blue', sub='컴퓨터소프트웨어공학 1명')
    mod(ax, D[0], top, D[1], bot - top, '결과', 'sage')
    # 본인 담당 꼬리표 — 데이터 분석 이름 줄 끝
    tw = kit.width('본인 담당', ss, 600)
    tagb(ax, C[0] + C[1] - 16 - tw / 2 - 12, top + 26, '본인 담당', ss, fc=BLUE[0])

    # A 식품 실험 — 위에서 아래로
    ax0, aw = A[0] + 14, A[1] - 28
    acx = A[0] + A[1] / 2
    ya = [62, 166, 270, 374]
    ah = 76
    a = [box(ax, ax0, ya[0], aw, ah, '백출 + 식혜 원료', ['발효 백출 · 익산쌀'], 'honey', solid=False),
         box(ax, ax0, ya[1], aw, ah, '배합 조건 설정', ['배합 비율 · 제조 조건별 실험군'], 'honey'),
         box(ax, ax0, ya[2], aw, ah, '식혜 제조', ['설탕 없이 자연 발효로 단맛'], 'honey'),
         box(ax, ax0, ya[3], aw, ah, '품질 데이터 측정', ['실험군마다 같은 기준으로'], 'honey')]
    for b0, b1 in zip(a, a[1:]):
        kit.arrow(ax, [(acx, b0[1] + b0[3]), (acx, b1[1])])

    # B 측정 데이터 — 표(실험군별 기록)
    tb = (B[0] + 14, 62, B[1] - 28, 388)
    kit.rbox(ax, *tb, r=8, fc=WHITE, ec=STONE[0], lw=1.3, z=3)
    bcx = tb[0] + tb[2] / 2
    kit.text(ax, bcx, tb[1] + 30, '실험군별 기록', ss, 600, INK2, ha='center')
    rx, rw = tb[0] + 12, tb[2] - 24
    kit.block(ax, rx, tb[1] + 50, rw, 76, [('당도 (°Bx)', ms, 700, INK), ('핵심 지표', ss, 500, INK2)], 'stone')
    for i, s in enumerate(['배합 비율', '제조 조건', '기타 측정값']):
        kit.block(ax, rx, tb[1] + 138 + i * 60, rw, 48, [(s, ms, 600, INK)], 'stone', solid=False)
    kit.lines(ax, bcx, tb[1] + 348, [('조건별로', ss, 500, MUTE), ('비교할 수 있게 정리', ss, 500, MUTE)])

    # C 데이터 분석 — ① ~ ⑤ 위에서 아래로
    cx0, cw = C[0] + 14, C[1] - 28
    ccx = C[0] + C[1] / 2
    steps = [('데이터 전처리', '단위 · 데이터 형식 통일'),
             ('기술통계', '평균 · 분산 · 표준편차'),
             ('상관관계 분석', '배합 조건 · 제조 변수 ↔ 당도'),
             ('실험군 비교', '배합 조건별 독립 실험군'),
             ('최적 조건 추론', '목표 품질을 가장 안정적으로')]
    sh, sg = 62, 19
    yc = [62 + i * (sh + sg) for i in range(5)]
    for i, ((t, s), y) in enumerate(zip(steps, yc)):
        step(ax, cx0, y, cw, sh, i + 1, t, s, BLUE)
    for y in yc[:-1]:
        kit.arrow(ax, [(ccx, y + sh), (ccx, y + sh + sg)], head=7)

    # D 결과 — 아래에서 위로
    dx0, dw = D[0] + 14, D[1] - 28
    dcx = D[0] + D[1] / 2
    d1 = box(ax, dx0, yc[4], dw, sh, '최적 배합 조건', [], 'sage')
    d2 = box(ax, dx0, 268, dw, 76, '발효 백출 식혜', ['병에 담은 완성품'], 'sage', solid=False)
    kit.arrow(ax, [(dcx, d1[1]), (dcx, d2[1] + d2[3])])
    aw_ = (dx0, 62, dw, 150)
    kit.rbox(ax, *aw_, r=8, fc=WHITE, ec=HONEY[0], lw=1.5, z=3)
    medal(ax, dcx, 92, 13, HONEY[0], HONEY[2])
    kit.lines(ax, dcx, 160, [('2024학년도', ss, 500, INK2), ('LINC 3.0 창의대첩', ms, 700, INK), ('대상', 17, 800, HONEY[0])], lh=1.32)
    kit.text(ax, dcx, 202, '2024.06.25', ss, 500, MUTE, ha='center')
    kit.arrow(ax, [(dcx, d2[1]), (dcx, aw_[1] + aw_[3])])

    # 모듈 사이 흐름 — 아래(A→B) · 위(B→C) · 아래(C→D)
    y_ab = a[3][1] + a[3][3] / 2
    kit.arrow(ax, [(ax0 + aw, y_ab), (tb[0], y_ab)])
    kit.text(ax, (A[0] + A[1] + B[0]) / 2, y_ab - 10, '측정값', ss, 600, INK2, ha='center')
    y_bc = yc[0] + sh / 2
    kit.arrow(ax, [(tb[0] + tb[2], y_bc), (cx0, y_bc)])
    kit.text(ax, (B[0] + B[1] + C[0]) / 2, y_bc - 10, '구조화', ss, 600, INK2, ha='center')
    y_cd = yc[4] + sh / 2
    kit.arrow(ax, [(cx0 + cw, y_cd), (dx0, y_cd)])
    kit.text(ax, (C[0] + C[1] + D[0]) / 2, y_cd - 10, '추론', ss, 600, INK2, ha='center')

    # 아래 띠 — Food Science → Experiment → Data → Analysis → Optimization
    words = ['Food Science', 'Experiment', 'Data', 'Analysis', 'Optimization']
    gap = 40
    ws = [kit.width(s, ms, 600) + 28 for s in words]
    x = W / 2 - (sum(ws) + gap * (len(ws) - 1)) / 2
    cy = 506
    for i, (s, w) in enumerate(zip(words, ws)):
        pill_outline(ax, x, cy, s, ms)
        if i < len(words) - 1:
            kit.arrow(ax, [(x + w, cy), (x + w + gap, cy)], color=MUTE, head=7)
        x += w + gap
    return fig


# ── 휴대폰 세로 ─────────────────────────────────────────────────────────────────────────
def arch_sm():
    W, H = 360, 678
    fig, ax = kit.canvas(W, H)
    ms, ss, ts = 14, 12.5, 16
    L, R = 12, 348
    IL, IR = L + 12, R - 12
    IW = IR - IL
    cx = (L + R) / 2
    G = 20

    def gap_arrow(x, y0, y1, label):
        kit.arrow(ax, [(x, y0), (x, y1)], head=7)
        kit.text(ax, x + 10, (y0 + y1) / 2 + ss * .36, label, ss, 600, INK2)

    # A 식품 실험 — 2 × 2, ㄷ자 흐름(→ ↓ ←)
    y = 8
    bw, bh, bg = (IW - 26) / 2, 50, 16
    hA = 40 + bh + bg + bh + 12
    mod(ax, L, y, R - L, hA, '식품 실험', 'honey', sub='식품영양공학 2명', size=ts, ssize=ss)
    r1, r2 = y + 40, y + 40 + bh + bg
    a1 = box(ax, IL, r1, bw, bh, '백출 + 식혜 원료', ['발효 백출 · 익산쌀'], 'honey', solid=False, ms=ms, ss=ss)
    a2 = box(ax, IL + bw + 26, r1, bw, bh, '배합 조건 설정', ['조건별 실험군'], 'honey', ms=ms, ss=ss)
    a3 = box(ax, IL + bw + 26, r2, bw, bh, '식혜 제조', ['설탕 없이 자연 발효'], 'honey', ms=ms, ss=ss)
    a4 = box(ax, IL, r2, bw, bh, '품질 데이터 측정', ['같은 기준으로'], 'honey', ms=ms, ss=ss)
    kit.arrow(ax, [(a1[0] + bw, r1 + bh / 2), (a2[0], r1 + bh / 2)], head=7)
    kit.arrow(ax, [(a2[0] + bw / 2, r1 + bh), (a3[0] + bw / 2, r2)], head=7)
    kit.arrow(ax, [(a3[0], r2 + bh / 2), (a4[0] + bw, r2 + bh / 2)], head=7)
    bA = y + hA

    # B 측정 데이터
    yB = bA + G
    xa = a4[0] + bw / 2
    kit.arrow(ax, [(xa, a4[1] + bh), (xa, yB)], head=7)
    kit.text(ax, xa + 10, bA + G / 2 + ss * .36, '측정값', ss, 600, INK2)
    chip_h = 32
    hB = 40 + chip_h + 12
    mod(ax, L, yB, R - L, hB, '측정 데이터', 'stone', sub='실험군별 기록', size=ts, ssize=ss)
    items = [('당도 °Bx', True), ('배합 비율', False), ('제조 조건', False), ('기타', False)]
    ws = [kit.width(s, ms, 700 if k else 600) + 18 for s, k in items]
    g = (IW - sum(ws)) / 3
    x = IL
    for (s, k), w in zip(items, ws):
        kit.block(ax, x, yB + 40, w, chip_h, [(s, ms, 700 if k else 600, INK)], 'stone', solid=k)
        x += w + g
    bB = yB + hB

    # C 데이터 분석
    yC = bB + G
    gap_arrow(cx, bB, yC, '구조화')
    sh, sg = 30, 6
    hC = 40 + 5 * sh + 4 * sg + 12
    mod(ax, L, yC, R - L, hC, '데이터 분석', 'blue', sub='컴퓨터소프트웨어공학 1명', size=ts, ssize=ss)
    tw = kit.width('본인 담당', ss, 600)
    tagb(ax, R - 12 - tw / 2 - 12, yC + 25, '본인 담당', ss, fc=BLUE[0])
    steps = [('데이터 전처리', '단위 · 형식 통일'), ('기술통계', '평균 · 분산 · 표준편차'),
             ('상관관계 분석', '배합 · 제조 변수 ↔ 당도'), ('실험군 비교', '배합 조건별'),
             ('최적 조건 추론', '가장 안정적인 배합')]
    for i, (t, sb) in enumerate(steps):
        yy = yC + 40 + i * (sh + sg)
        edge = BLUE[0]
        kit.rbox(ax, IL, yy, IW, sh, r=8, fc=WHITE, ec=edge, lw=1.2, z=3)
        badge(ax, IL + 18, yy + sh / 2, i + 1, edge, r=10, size=12.5)
        tw = kit.text(ax, IL + 36, yy + sh / 2 + ms * .36, t, ms, 700, INK)
        kit.text(ax, IL + 36 + max(tw, 92) + 10, yy + sh / 2 + ss * .36, sb, ss, 500, INK2)
    bC = yC + hC

    # D 결과
    yD = bC + G
    gap_arrow(cx, bC, yD, '추론')
    hD = H - 8 - yD
    mod(ax, L, yD, R - L, hD, '결과', 'sage', size=ts)
    dw = (IW - 26) / 2
    d1 = box(ax, IL, yD + 40, dw, 50, '최적 배합 조건', [], 'sage', ms=ms, ss=ss)
    d2 = box(ax, IL + dw + 26, yD + 40, dw, 50, '발효 백출 식혜', ['병에 담은 완성품'], 'sage', solid=False, ms=ms, ss=ss)
    kit.arrow(ax, [(d1[0] + dw, yD + 65), (d2[0], yD + 65)], head=7)
    ty = yD + hD - 16
    medal(ax, IL + 10, ty - 9, 8, HONEY[0], HONEY[2])
    w1 = kit.text(ax, IL + 28, ty, 'LINC 3.0 창의대첩 대상', ms, 700, INK)
    kit.text(ax, IL + 28 + w1 + 10, ty, '2024.06.25', ss, 500, MUTE)
    print('phone bottom', yD + hD, 'award base', ty)
    return fig


def build():
    kit.save(arch(), 'baekchul-sikhye-arch.svg')
    kit.save(arch_sm(), 'baekchul-sikhye-arch-sm.svg')


if __name__ == '__main__':
    kit.start()
    build()
