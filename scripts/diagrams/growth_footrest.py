"""성장기 아동 발 받침대 Smar.F(growth-footrest) — 문제 → 설계 → 제작 → 후속 과제 흐름도.

  growth-footrest-arch.svg / -arch-sm.svg
      문제: 학생 평균 앉아서 보내는 시간 164분 · 책상 · 의자 높이가 체형과 맞지 않아 발이 바닥에 안정적으로 닿지 않음
      설계: 성장에 따라 발 지지 높이를 바꾸는 조절형 구조 → 실제 누르는 힘 기준 특정 각도의 하중 측정 · 분석 → 인체공학적 구조
      제작: 외관(레이저 커터) · 하드웨어(3D 프린터 출력 부품 · 회로 구성) → 컨셉 · 외형 · 하드웨어 완성
      후속 과제(점선): 압력 센서 적용 검토 · 선형회귀 기반 압력 분석 SW(캠프 시간 안에 미구현) · 검증 과제 4가지
      아래 띠: 2024 호남제주권 일반대 · 전문대 제품 제작 역량강화 캠프 우수상(2024.09.06) · SMARF 5명 · 4개 대학

사실의 근거: Notion 2024 수상 정리(호남제주권 캠프 항목), 프로젝트 페이지(설계 방향 · 의의와 후속 검증), 발표 자료(media/projects/growth-footrest/01 · 03),
상장(media/awards/award-2024-09-06), awards.json · briefs.json.
측정 각도 · 하중 수치 · 높이 조절 범위 · 조절 방식 · 회로 부품 · 본인 담당은 기록이 없어 그리지 않는다.
"""
from matplotlib.patches import Circle, Polygon
from matplotlib.lines import Line2D
import kit
from kit import INK, INK2, MUTE, LINE, TINT

WHITE = '#FFFDF9'
HONEY, STONE, BLUE, SAGE, PLUM = (TINT[k] for k in ('honey', 'stone', 'blue', 'sage', 'plum'))
DASH = (0, (4, 3))
CHECKS = ['구조 안전성', '하중 지지', '조절부 내구성', '체형별 사용성']


# ── 조각 ────────────────────────────────────────────────────────────────────────────────
def mod(ax, x, y, w, h, title, tint, sub=None, size=17, ssize=13.5):
    kit.module(ax, x, y, w, h, title, tint, size=size)
    if sub:
        kit.text(ax, x + 18 + kit.width(title, size, 700) + 10, y + 14 + size, sub, ssize, 500, MUTE)


def box(ax, x, y, w, h, mains, subs=(), tint='sage', solid=True, ms=15, ss=13.5, dashed=False):
    mains = mains if isinstance(mains, list) else [mains]
    rows = [(m, ms, 700, INK) for m in mains] + [(s, ss, 500, INK2) for s in subs]
    if dashed:
        edge, bg, fill = TINT[tint]
        kit.rbox(ax, x, y, w, h, r=8, fc=WHITE, ec=edge, lw=1.3, ls=DASH, z=3)
        kit.lines(ax, x + w / 2, y + h / 2, rows)
    else:
        kit.block(ax, x, y, w, h, rows, tint, solid=solid)
    return (x, y, w, h)


def chip(ax, x, y, s, tint, size=13.5, h=32, pad=12):
    edge, bg, fill = TINT[tint]
    w = kit.width(s, size, 600) + 2 * pad
    kit.rbox(ax, x, y, w, h, r=h / 2, fc=WHITE, ec=edge, lw=1.1, z=4)
    kit.text(ax, x + pad, y + h / 2 + size * .36, s, size, 600, INK, z=6)
    return w


def badge(ax, cx, cy, n, color, r=11, size=13.5):
    ax.add_patch(Circle((cx, cy), r, fc=color, ec='none', zorder=7))
    kit.text(ax, cx, cy + size * .36, str(n), size, 700, WHITE, ha='center', z=8)


def medal(ax, cx, cy, r, color, fill):
    for s in (-1, 1):
        ax.add_patch(Polygon([(cx + s * r * .15, cy), (cx + s * r * .95, cy), (cx + s * r * .75, cy + r * 2.0),
                              (cx + s * r * .45, cy + r * 1.6), (cx + s * r * .15, cy + r * 2.0)],
                             closed=True, fc=color, ec='none', zorder=6))
    ax.add_patch(Circle((cx, cy), r, fc=fill, ec=color, lw=1.6 * kit.PT, zorder=6.5))
    ax.add_patch(Circle((cx, cy), r * .55, fc='none', ec=color, lw=1.1 * kit.PT, zorder=6.6))


def dashed_arrow(ax, pts, color=MUTE, lw=1.6, head=9):
    xs, ys = zip(*pts)
    ax.add_line(Line2D(xs[:-1] + (xs[-1] - head * .6,), ys, color=color, lw=lw * kit.PT, ls=DASH, zorder=4, dash_capstyle='butt'))
    kit.arrow(ax, [pts[-2], pts[-1]], color=color, lw=.01, head=head)


# ── 넓은 그림 ───────────────────────────────────────────────────────────────────────────
def arch():
    W, H = 1100, 540
    fig, ax = kit.canvas(W, H)
    ms, ss = 15, 13.5
    top, bot = 14, 438
    widths = [222, 262, 220, 240]
    gap = 44
    X = [12]
    for w in widths[:-1]:
        X.append(X[-1] + w + gap)
    M = list(zip(X, widths))
    yflow = 228

    # 1 문제
    x, w = M[0]
    mod(ax, x, top, w, bot - top, '문제', 'stone')
    cx = x + w / 2
    st = (x + 14, 62, w - 28, 160)
    kit.rbox(ax, *st, r=8, fc=WHITE, ec=STONE[0], lw=1.3, z=3)
    kit.text(ax, cx, 92, '학생 평균 앉아서 보내는 시간', ss, 600, INK2, ha='center')
    kit.text(ax, cx, 144, '164분', 42, 800, INK, ha='center')
    kit.text(ax, cx, 178, '공부뿐 아니라 여가 대부분을', ss, 500, INK2, ha='center')
    kit.text(ax, cx, 198, '의자에 앉아서 보냄', ss, 500, INK2, ha='center')
    p1 = box(ax, x + 14, 266, w - 28, 112, '책상 · 의자 높이 ≠ 체형', ['발이 바닥에 안정적으로', '닿지 않음'], 'stone')
    kit.arrow(ax, [(cx, st[1] + st[3]), (cx, p1[1])], head=8)

    # 2 설계
    x, w = M[1]
    mod(ax, x, top, w, bot - top, '설계', 'sage')
    bx, bw = x + 14, w - 28
    cx = x + w / 2
    s1 = box(ax, bx, 62, bw, 76, '조절형 구조', ['성장에 따라 발 지지 높이 조절'], 'sage', solid=False)
    s2 = box(ax, bx, 168, bw, 104, '하중 측정 · 분석', ['실제 누르는 힘 기준', '특정 각도에서 생기는 하중'], 'sage', solid=False)
    s3 = box(ax, bx, 302, bw, 58, '인체공학적 구조 도출', [], 'sage')
    for a, b in ((s1, s2), (s2, s3)):
        kit.arrow(ax, [(cx, a[1] + a[3]), (cx, b[1])], head=8)
    kit.lines(ax, cx, 398, [('구조 안정성 · 조절 편의성', ss, 500, MUTE), ('아동 사용성 고려', ss, 500, MUTE)])

    # 3 제작
    x, w = M[2]
    mod(ax, x, top, w, bot - top, '제작', 'blue', sub='시제품')
    bx, bw = x + 14, w - 28
    cx = x + w / 2
    f1 = box(ax, bx, 62, bw, 64, '외관', ['레이저 커터 가공'], 'blue', solid=False)
    kit.text(ax, cx, 152, '+', 20, 700, BLUE[0], ha='center')
    f2 = box(ax, bx, 170, bw, 84, '하드웨어', ['3D 프린터 출력 부품', '회로 구성'], 'blue', solid=False)
    f3 = box(ax, bx, 290, bw, 98, ['컨셉 · 외형 ·', '하드웨어 완성'], ['Smar.F 시제품'], 'blue')
    kit.arrow(ax, [(cx, f2[1] + f2[3]), (cx, f3[1])], head=8)

    # 4 후속 과제 — 점선
    x, w = M[3]
    kit.rbox(ax, x, top, w, bot - top, r=16, fc=WHITE, ec=MUTE, lw=1.5, ls=DASH, z=1)
    kit.text(ax, x + 18, top + 31, '후속 과제', 17, 700, INK)
    bx, bw = x + 14, w - 28
    cx = x + w / 2
    n1 = box(ax, bx, 62, bw, 64, '압력 센서 적용', ['가능성 검토'], 'plum', dashed=True)
    n2 = box(ax, bx, 138, bw, 64, '선형회귀 압력 분석 SW', ['캠프 시간 안에 미구현'], 'plum', dashed=True)
    # 검증 과제
    vb = (bx, 216, bw, 136)
    kit.rbox(ax, *vb, r=8, fc=TINT['plum'][1], ec=PLUM[0], lw=1.2, z=3)
    kit.text(ax, bx + 12, 216 + 26, '효과를 말하기 전 검증', ss, 700, PLUM[0])
    cw = (bw - 24 - 8) / 2
    for i, s in enumerate(CHECKS):
        r, c = divmod(i, 2)
        cxx = bx + 12 + c * (cw + 8)
        yy = 216 + 40 + r * 42
        kit.rbox(ax, cxx, yy, cw, 34, r=17, fc=WHITE, ec=PLUM[0], lw=1.1, z=4)
        kit.text(ax, cxx + cw / 2, yy + 17 + ss * .36, s, ss, 600, INK, ha='center', z=6)
    kit.lines(ax, cx, 394, [('센서 데이터는 진단이 아닌', ss, 500, MUTE), ('참고 정보로 다룸', ss, 500, MUTE)])

    # 모듈 사이
    for i in range(3):
        x0 = M[i][0] + M[i][1]
        x1 = M[i + 1][0]
        if i < 2:
            kit.arrow(ax, [(x0, yflow), (x1, yflow)], lw=1.8)
        else:
            dashed_arrow(ax, [(x0, yflow), (x1, yflow)])
    for i, lab in enumerate(['구조', '시제품', '다음']):
        x0 = M[i][0] + M[i][1]
        kit.text(ax, x0 + gap / 2, yflow - 12, lab, ss, 700, INK2 if i < 2 else MUTE, ha='center')

    # 아래 띠 — 수상 · 팀
    by = bot + 18
    band = (12, by, 1076, H - 12 - by)
    kit.rbox(ax, *band, r=14, fc=WHITE, ec=HONEY[0], lw=1.4, z=1)
    medal(ax, 46, by + band[3] / 2 - 6, 12, HONEY[0], HONEY[2])
    w1 = kit.text(ax, 74, by + 30, '우수상', 17, 800, HONEY[0])
    kit.text(ax, 74 + w1 + 12, by + 30, '2024 호남제주권 일반대 · 전문대 제품 제작 역량강화 캠프', ms, 700, INK)
    kit.text(ax, 74, by + 54, '2024.09.06 · 전남대학교 산학협력단장', ss, 500, INK2)
    kit.text(ax, band[0] + band[2] - 20, by + 30, 'SMARF 5명 · 4개 대학 연합', ms, 700, INK, ha='right')
    kit.text(ax, band[0] + band[2] - 20, by + 54, '전남대 · 국립목포대 · 원광대 · 조선이공대', ss, 500, INK2, ha='right')
    return fig


# ── 휴대폰 세로 ─────────────────────────────────────────────────────────────────────────
def arch_sm():
    W, H = 360, 674
    fig, ax = kit.canvas(W, H)
    ms, ss, ts = 14, 12.5, 16
    L, R = 12, 348
    IL, IR = L + 12, R - 12
    IW = IR - IL
    cx = (L + R) / 2
    G = 18

    def gap_arrow(y0, y1, label, dashed=False):
        if dashed:
            dashed_arrow(ax, [(cx, y0), (cx, y1)], head=7, lw=1.4)
        else:
            kit.arrow(ax, [(cx, y0), (cx, y1)], head=7)
        kit.text(ax, cx + 10, (y0 + y1) / 2 + ss * .36, label, ss, 700, MUTE if dashed else INK2)

    # 1 문제
    y = 8
    h1 = 94
    mod(ax, L, y, R - L, h1, '문제', 'stone')
    kit.text(ax, IL, y + 66, '164분', 30, 800, INK)
    kit.text(ax, IL, y + 84, '학생 평균 앉아서 보내는 시간', ss, 500, INK2)
    pb = (IL + 190, y + 14, IW - 190, 68)
    kit.block(ax, *pb, [('책상 · 의자', ms, 700, INK), ('높이 ≠ 체형', ms, 700, INK), ('발이 불안정', ss, 500, INK2)], 'stone')
    b1 = y + h1

    # 2 설계
    y2 = b1 + G
    gap_arrow(b1, y2, '조절형 구조로')
    rh, rg = 29, 5
    h2 = 40 + 3 * rh + 2 * rg + 12
    mod(ax, L, y2, R - L, h2, '설계', 'sage')
    rows = [('조절형 구조', '성장에 따라 높이 조절', False), ('하중 측정', '실제 누르는 힘 · 특정 각도', False),
            ('구조 도출', '인체공학적 구조', True)]
    for k, (t, sb, solid) in enumerate(rows):
        yy = y2 + 40 + k * (rh + rg)
        kit.rbox(ax, IL, yy, IW, rh, r=8, fc=SAGE[2] if solid else WHITE, ec=SAGE[0], lw=1.2, z=3)
        kit.text(ax, IL + 12, yy + rh / 2 + ms * .36, t, ms, 700, INK)
        kit.text(ax, IL + 104, yy + rh / 2 + ss * .36, sb, ss, 500, INK2)
    b2 = y2 + h2

    # 3 제작
    y3 = b2 + G
    gap_arrow(b2, y3, '시제품')
    bh = 48
    h3 = 40 + bh + 12
    mod(ax, L, y3, R - L, h3, '제작', 'blue', sub='Smar.F 시제품', size=ts, ssize=ss)
    bw = (IW - 8) / 2
    box(ax, IL, y3 + 40, bw, bh, '외관', ['레이저 커터'], 'blue', ms=ms, ss=ss)
    box(ax, IL + bw + 8, y3 + 40, bw, bh, '하드웨어', ['3D 프린터 · 회로'], 'blue', ms=ms, ss=ss)
    b3 = y3 + h3

    # 4 후속 과제
    y4 = b3 + G
    gap_arrow(b3, y4, '다음 단계', dashed=True)
    h4 = 40 + 2 * 30 + 6 + 10 + 2 * 28 + 5 + 12
    kit.rbox(ax, L, y4, R - L, h4, r=14, fc=WHITE, ec=MUTE, lw=1.4, ls=DASH, z=1)
    kit.text(ax, L + 18, y4 + 30, '후속 과제', ts, 700, INK)
    kit.text(ax, L + 18 + kit.width('후속 과제', ts, 700) + 10, y4 + 30, '효과 검증 4가지 포함', ss, 500, MUTE)
    for k, (t, sb) in enumerate([('압력 센서', '적용 가능성 검토'), ('선형회귀 SW', '압력 분석 · 캠프 내 미구현')]):
        yy = y4 + 40 + k * 36
        kit.rbox(ax, IL, yy, IW, 30, r=8, fc=WHITE, ec=PLUM[0], lw=1.2, ls=DASH, z=3)
        kit.text(ax, IL + 12, yy + 15 + ms * .36, t, ms, 700, INK)
        kit.text(ax, IL + 104, yy + 15 + ss * .36, sb, ss, 500, INK2)
    cy0 = y4 + 40 + 72 + 10
    cw = (IW - 6) / 2
    for i, s in enumerate(CHECKS):
        r, c = divmod(i, 2)
        xx = IL + c * (cw + 6)
        yy = cy0 + r * 33
        kit.rbox(ax, xx, yy, cw, 28, r=14, fc=TINT['plum'][1], ec=PLUM[0], lw=1.1, z=3)
        kit.text(ax, xx + cw / 2, yy + 14 + ss * .36, s, ss, 600, INK, ha='center')
    b4 = y4 + h4

    # 수상
    ya = b4 + 12
    hA = H - 6 - ya
    kit.rbox(ax, L, ya, R - L, hA, r=14, fc=WHITE, ec=HONEY[0], lw=1.4, z=1)
    medal(ax, IL + 10, ya + 21, 9, HONEY[0], HONEY[2])
    w1 = kit.text(ax, IL + 28, ya + 28, '우수상', 16, 800, HONEY[0])
    kit.text(ax, IL + 28 + w1 + 10, ya + 28, '호남제주권 제품 제작 역량강화 캠프', ss, 600, INK)
    kit.text(ax, IL + 28, ya + 50, '2024.09.06 · SMARF 5명 · 4개 대학 연합', ss, 500, INK2)
    print('phone award', ya, ya + hA)
    return fig


def build():
    kit.save(arch(), 'growth-footrest-arch.svg')
    kit.save(arch_sm(), 'growth-footrest-arch-sm.svg')


if __name__ == '__main__':
    kit.start()
    build()
