"""폐플라스틱 필라멘트 · 기빙플러스 입점(givingplus-filament) — 소재 전환 흐름도.

  givingplus-filament-arch.svg / -arch-sm.svg
      원료: 전북 자동차 공장 · 산업단지의 불량 부품 → 폐플라스틱 수거
      소재 가공: 분쇄(파쇄기) → 건조 → PLA 펠릿 혼합 → 3D 프린터용 필라멘트
      제품 설계(본인 담당 · 클리커 CAD 도면): 1차 빙하 & 펭귄 클리커 → 2차 기빙플러스 굿즈 디자인 → 3D 모델 · 2D 도면 2매(2025.12.01)
      사업화: 필라멘트 + 설계 → 업사이클 굿즈 제작 → 기빙플러스 입점
      수상: 제2회 전북권 지역문제 해결 아이디어 경진대회 대상(2025.12.02) · 전북특별자치도지사상 · 재단법인 기빙플러스 상장

사실의 근거: Notion 프로젝트 페이지(소재 전환 과정 · 프로젝트 배경), 2025 수상 정리(전북권 항목), 아이디어 슬라이드(media/projects/givingplus-filament/06),
도면 슬라이드(07, 표제란), 상장 · 보드(04 · 05 · 02), awards.json.
혼합비 · 압출 온도 · 생산량 · 입점 날짜 · 판매 수량 · 판매 매장은 기록이 없어 그리지 않는다. 아이콘(톱니 · 열 · 알갱이 · 실타래 · 종이)은 기호일 뿐이다.
"""
import math
from matplotlib.patches import Circle, Polygon, Rectangle
from matplotlib.lines import Line2D
import kit
from kit import INK, INK2, MUTE, LINE, TINT

WHITE = '#FFFDF9'
HONEY, STONE, BLUE, SAGE, PLUM = (TINT[k] for k in ('honey', 'stone', 'blue', 'sage', 'plum'))


# ── 조각 ────────────────────────────────────────────────────────────────────────────────
def seg(ax, pts, color=INK2, lw=1.5, ls='-', z=4):
    xs, ys = zip(*pts)
    ax.add_line(Line2D(xs, ys, color=color, lw=lw * kit.PT, ls=ls, zorder=z, solid_capstyle='round', dash_capstyle='butt'))


def mod(ax, x, y, w, h, title, tint, sub=None, size=17, ssize=13.5):
    kit.module(ax, x, y, w, h, title, tint, size=size)
    if sub:
        kit.text(ax, x + 18 + kit.width(title, size, 700) + 10, y + 14 + size, sub, ssize, 500, MUTE)


def box(ax, x, y, w, h, mains, subs=(), tint='sage', solid=True, ms=15, ss=13.5):
    mains = mains if isinstance(mains, list) else [mains]
    rows = [(m, ms, 700, INK) for m in mains] + [(s, ss, 500, INK2) for s in subs]
    kit.block(ax, x, y, w, h, rows, tint, solid=solid)
    return (x, y, w, h)


def tagb(ax, x, cy, s, size=13.5, fc=INK, color=WHITE, weight=600):
    tw = kit.width(s, size, weight)
    h = size + 18
    kit.rbox(ax, x, cy - h / 2, tw + 24, h, r=h / 2, fc=fc, ec='none', lw=0, z=7)
    kit.text(ax, x + 12, cy + size * .36, s, size, weight, color, z=8)
    return tw + 24


def medal(ax, cx, cy, r, color, fill):
    for s in (-1, 1):
        ax.add_patch(Polygon([(cx + s * r * .15, cy), (cx + s * r * .95, cy), (cx + s * r * .75, cy + r * 2.0),
                              (cx + s * r * .45, cy + r * 1.6), (cx + s * r * .15, cy + r * 2.0)],
                             closed=True, fc=color, ec='none', zorder=6))
    ax.add_patch(Circle((cx, cy), r, fc=fill, ec=color, lw=1.6 * kit.PT, zorder=6.5))
    ax.add_patch(Circle((cx, cy), r * .55, fc='none', ec=color, lw=1.1 * kit.PT, zorder=6.6))


# 아이콘(기호) — 분쇄 · 건조 · 펠릿 · 필라멘트
def ic_shred(ax, cx, cy, s, c):
    """톱니 두 개가 맞물린 파쇄"""
    for k in (-1, 1):
        ox = cx + k * s * .32
        n = 8
        pts = []
        for i in range(2 * n):
            a = i * math.pi / n
            rr = s * (.34 if i % 2 == 0 else .25)
            pts.append((ox + rr * math.cos(a), cy + rr * math.sin(a)))
        ax.add_patch(Polygon(pts, closed=True, fc=TINT['blue'][2], ec=c, lw=1.2 * kit.PT, zorder=5))
        ax.add_patch(Circle((ox, cy), s * .08, fc=c, ec='none', zorder=5.1))


def ic_heat(ax, cx, cy, s, c):
    for k in (-1, 0, 1):
        x0 = cx + k * s * .3
        pts = [(x0 + math.sin(i / 12 * 2 * math.pi * 1.5) * s * .08, cy + s * .36 - i / 12 * s * .72) for i in range(13)]
        seg(ax, pts, c, 1.7, z=5)


def ic_pellets(ax, cx, cy, s, c):
    pos = [(-.3, .12), (-.08, .2), (.16, .14), (.34, .2), (-.2, -.08), (.04, -.04), (.26, -.08), (-.04, -.28), (.18, -.3)]
    for i, (dx, dy) in enumerate(pos):
        fc = TINT['blue'][2] if i % 3 else WHITE
        ax.add_patch(Circle((cx + dx * s, cy + dy * s), s * .1, fc=fc, ec=c, lw=1.1 * kit.PT, zorder=5))


def ic_spool(ax, cx, cy, s, c):
    ax.add_patch(Circle((cx, cy), s * .38, fc=TINT['blue'][2], ec=c, lw=1.3 * kit.PT, zorder=5))
    for rr in (.3, .22):
        ax.add_patch(Circle((cx, cy), s * rr, fc='none', ec=c, lw=.9 * kit.PT, zorder=5.1))
    ax.add_patch(Circle((cx, cy), s * .1, fc=WHITE, ec=c, lw=1.1 * kit.PT, zorder=5.2))
    seg(ax, [(cx + s * .38, cy), (cx + s * .5, cy + s * .1), (cx + s * .62, cy + s * .06)], c, 1.3, z=5)


def sheets(ax, x, y, w, h, c):
    """도면 두 장 — 1/2 · 2/2"""
    for k, lab in enumerate(('1/2', '2/2')):
        ox, oy = x + k * (w + 8), y
        kit.rbox(ax, ox, oy, w, h, r=3, fc=WHITE, ec=c, lw=1.2, z=5)
        kit.rbox(ax, ox + 6, oy + 6, w - 12, h - 34, r=1.5, fc='none', ec=c, lw=.8, z=5.1)
        seg(ax, [(ox + 12, oy + 6 + (h - 34) * .4), (ox + w - 12, oy + 6 + (h - 34) * .4)], c, .8, z=5.2)
        kit.text(ax, ox + w / 2, oy + h - 11, lab, 13.5, 700, c, ha='center')


# ── 넓은 그림 ───────────────────────────────────────────────────────────────────────────
def arch():
    W, H = 1100, 524
    fig, ax = kit.canvas(W, H)
    ms, ss = 15, 13.5
    r1, r1b = 14, 254          # 위 줄(원료 · 소재 가공)
    r2, r2b = 270, 508         # 아래 줄(제품 설계)
    LX, RX = 12, 852           # 왼쪽 영역
    CX0 = 900                  # 오른쪽 열(수상 · 사업화)
    CW = 1088 - CX0

    # 원료
    M1 = (LX, 212)
    mod(ax, M1[0], r1, M1[1], r1b - r1, '원료', 'stone')
    bx, bw = M1[0] + 14, M1[1] - 28
    a1 = box(ax, bx, 62, bw, 80, ['자동차 공장 · 산업단지'], ['전북 · 불량 부품 폐기 문제'], 'stone', solid=False)
    yf = 196                                            # 위 줄 흐름 높이
    a2 = box(ax, bx, yf - 28, bw, 56, '폐플라스틱 수거', [], 'stone')
    kit.arrow(ax, [(bx + bw / 2, a1[1] + a1[3]), (bx + bw / 2, a2[1])], head=7)

    # 소재 가공
    M2x = M1[0] + M1[1] + 48
    mod(ax, M2x, r1, RX - M2x, r1b - r1, '소재 가공', 'blue')
    inner0, inner1 = M2x + 16, RX - 16
    items = [(['분쇄'], ['파쇄기'], ic_shred), (['건조'], [], ic_heat), (['PLA 펠릿', '혼합'], [], ic_pellets),
             (['3D 프린터용', '필라멘트'], [], ic_spool)]
    n = len(items)
    ag = 34
    bwid = (inner1 - inner0 - ag * (n - 1)) / n
    bh = 64
    bs = []
    for i, (mains, subs, icon) in enumerate(items):
        x = inner0 + i * (bwid + ag)
        b = box(ax, x, yf - bh / 2, bwid, bh, mains, subs, 'blue', solid=(i == n - 1))
        icon(ax, x + bwid / 2, 104, 46, BLUE[0])
        bs.append(b)
    for b0, b1 in zip(bs, bs[1:]):
        kit.arrow(ax, [(b0[0] + b0[2], yf), (b1[0], yf)], head=7)
    kit.arrow(ax, [(a2[0] + a2[2], yf), (bs[0][0], yf)])
    kit.text(ax, M1[0] + M1[1] + 24, yf - 10, '수거', ss, 700, INK2, ha='center')

    # 제품 설계 — 본인 담당
    mod(ax, LX, r2, RX - LX, r2b - r2, '제품 설계', 'sage')
    tagb(ax, LX + 18 + kit.width('제품 설계', 17, 700) + 12, r2 + 26, '본인 담당 · 클리커 CAD 도면', ss, fc=SAGE[0])
    yd = r2 + 118
    dh = 112
    c1 = box(ax, LX + 16, yd - dh / 2, 206, dh, '1차 디자인', ['빙하 & 펭귄 클리커'], 'sage', solid=False)
    c2x = c1[0] + c1[2] + 52
    c2 = box(ax, c2x, yd - dh / 2, 232, dh, '2차 · 기빙플러스 굿즈', ['3040세대가 만져도', '이질감이 적은 디자인'], 'sage', solid=False)
    c3x = c2x + 232 + 52
    c3 = (c3x, yd - dh / 2, RX - 16 - c3x, dh)
    kit.rbox(ax, *c3, r=8, fc=SAGE[2], ec=SAGE[0], lw=1.3, z=3)
    sheets(ax, c3x + 16, yd - 38, 50, 76, SAGE[0])
    tx = c3x + 16 + 50 * 2 + 8 + 18
    kit.text(ax, tx, yd - 14, '3D 모델', ms, 700, INK)
    kit.text(ax, tx, yd + 8, '2D 도면 2매', ms, 700, INK)
    kit.text(ax, tx, yd + 32, '2025.12.01 작성', ss, 500, INK2)
    kit.arrow(ax, [(c1[0] + c1[2], yd), (c2[0], yd)], head=8)
    kit.text(ax, c1[0] + c1[2] + 26, yd - 10, '개편', ss, 700, INK2, ha='center')
    kit.arrow(ax, [(c2[0] + c2[2], yd), (c3[0], yd)], head=8)
    kit.text(ax, c2[0] + c2[2] + 26, yd - 10, 'CAD', ss, 700, INK2, ha='center')
    kit.text(ax, (LX + RX) / 2, r2b - 22, '폐플라스틱 필라멘트로 만들 클리커를 디자인하고 3D 모델 · 2D 도면으로 구체화', ss, 500, MUTE, ha='center')

    # 수상 카드
    aw = (CX0, r1, CW, 186)
    kit.rbox(ax, *aw, r=16, fc=WHITE, ec=HONEY[0], lw=1.5, z=1)
    ax_ = CX0 + 18
    medal(ax, ax_ + 12, r1 + 32, 11, HONEY[0], HONEY[2])
    kit.text(ax, ax_ + 34, r1 + 38, '대상', 18, 800, HONEY[0])
    kit.text(ax, CX0 + CW - 18, r1 + 37, '2025.12.02', ss, 600, MUTE, ha='right')
    kit.text(ax, ax_, r1 + 84, '제2회 전북권 지역문제 해결', ss, 600, INK)
    kit.text(ax, ax_, r1 + 104, '아이디어 경진대회', ss, 600, INK)
    seg(ax, [(ax_, r1 + 124), (CX0 + CW - 18, r1 + 124)], LINE, 1.0)
    kit.text(ax, ax_, r1 + 150, '전북특별자치도지사상', ss, 500, INK2)
    kit.text(ax, ax_, r1 + 172, '재단법인 기빙플러스 상장', ss, 500, INK2)

    # 사업화
    m4 = (CX0, r1 + 186 + 16, CW, r2b - (r1 + 186 + 16))
    mod(ax, *m4, '사업화', 'honey')
    gx, gw = CX0 + 14, CW - 28
    g1 = box(ax, gx, m4[1] + 50, gw, 82, ['업사이클', '굿즈 제작'], ['필라멘트 + 도면'], 'honey', solid=False)
    g2 = box(ax, gx, m4[1] + 176, gw, 72, '기빙플러스 입점', ['판매 채널 연결'], 'honey')
    kit.arrow(ax, [(gx + gw / 2, g1[1] + g1[3]), (gx + gw / 2, g2[1])], head=8)

    # 소재 · 설계 → 굿즈 제작
    xg = (RX + CX0) / 2
    yin1, yin2 = g1[1] + 26, g1[1] + 56
    f = bs[-1]
    kit.arrow(ax, [(f[0] + f[2], yf), (xg, yf), (xg, yin1), (gx, yin1)], color=BLUE[0], lw=1.8)
    kit.arrow(ax, [(c3[0] + c3[2], yd), (xg, yd), (xg, yin2), (gx, yin2)], color=SAGE[0], lw=1.8)
    return fig


# ── 휴대폰 세로 ─────────────────────────────────────────────────────────────────────────
def arch_sm():
    W, H = 360, 680
    fig, ax = kit.canvas(W, H)
    ms, ss, ts = 14, 12.5, 16
    L, R = 26, 348            # 왼쪽 12는 필라멘트 → 사업화 길
    IL, IR = L + 12, R - 12
    IW = IR - IL
    cx = (L + R) / 2
    G = 18
    lane = 12

    def gap_arrow(y0, y1, label):
        kit.arrow(ax, [(cx, y0), (cx, y1)], head=7)
        kit.text(ax, cx + 10, (y0 + y1) / 2 + ss * .36, label, ss, 700, INK2)

    bw = (IW - 26) / 2
    # 원료
    y = 8
    h1 = 40 + 48 + 12
    mod(ax, L, y, R - L, h1, '원료', 'stone')
    a1 = box(ax, IL, y + 40, bw, 48, '자동차 공장', ['전북 · 산업단지'], 'stone', solid=False, ms=ms, ss=ss)
    a2 = box(ax, IL + bw + 26, y + 40, bw, 48, '폐플라스틱', ['불량 부품 수거'], 'stone', ms=ms, ss=ss)
    kit.arrow(ax, [(a1[0] + bw, y + 64), (a2[0], y + 64)], head=7)
    b1 = y + h1

    # 소재 가공 — 2 × 2 ㄷ자
    y2 = b1 + G
    gap_arrow(b1, y2, '수거')
    bh, bg = 48, 14
    h2 = 40 + bh + bg + bh + 12
    mod(ax, L, y2, R - L, h2, '소재 가공', 'blue')
    q1 = box(ax, IL, y2 + 40, bw, bh, '분쇄', ['파쇄기'], 'blue', solid=False, ms=ms, ss=ss)
    q2 = box(ax, IL + bw + 26, y2 + 40, bw, bh, '건조', [], 'blue', solid=False, ms=ms, ss=ss)
    q3 = box(ax, IL + bw + 26, y2 + 40 + bh + bg, bw, bh, 'PLA 펠릿 혼합', [], 'blue', solid=False, ms=ms, ss=ss)
    q4 = box(ax, IL, y2 + 40 + bh + bg, bw, bh, '필라멘트', ['3D 프린터용'], 'blue', ms=ms, ss=ss)
    kit.arrow(ax, [(q1[0] + bw, q1[1] + bh / 2), (q2[0], q2[1] + bh / 2)], head=7)
    kit.arrow(ax, [(q2[0] + bw / 2, q2[1] + bh), (q3[0] + bw / 2, q3[1])], head=7)
    kit.arrow(ax, [(q3[0], q3[1] + bh / 2), (q4[0] + bw, q4[1] + bh / 2)], head=7)
    b2 = y2 + h2

    # 제품 설계
    y3 = b2 + G
    rh, rg = 30, 5
    h3 = 40 + 3 * rh + 2 * rg + 12
    mod(ax, L, y3, R - L, h3, '제품 설계', 'sage')
    tw = kit.width('본인 담당', ss, 600)
    tagb(ax, R - 14 - tw - 24, y3 + 25, '본인 담당', ss, fc=SAGE[0])
    rows = [('1차 디자인', '빙하 & 펭귄 클리커', False), ('2차 개편', '3040세대 · 이질감 최소', False),
            ('CAD 도면', '3D 모델 · 2D 도면 2매', True)]
    for k, (t, sb, solid) in enumerate(rows):
        yy = y3 + 40 + k * (rh + rg)
        kit.rbox(ax, IL, yy, IW, rh, r=8, fc=SAGE[2] if solid else WHITE, ec=SAGE[0], lw=1.2, z=3)
        kit.text(ax, IL + 12, yy + rh / 2 + ms * .36, t, ms, 700, INK)
        kit.text(ax, IL + 12 + 80, yy + rh / 2 + ss * .36, sb, ss, 500, INK2)
    b3 = y3 + h3

    # 사업화
    y4 = b3 + G
    gap_arrow(b3, y4, '설계')
    h4 = 40 + 48 + 12
    mod(ax, L, y4, R - L, h4, '사업화', 'honey')
    g1 = box(ax, IL, y4 + 40, bw, 48, '업사이클', ['굿즈 제작'], 'honey', solid=False, ms=ms, ss=ss)
    g2 = box(ax, IL + bw + 26, y4 + 40, bw, 48, '기빙플러스', ['입점'], 'honey', ms=ms, ss=ss)
    kit.arrow(ax, [(g1[0] + bw, y4 + 64), (g2[0], y4 + 64)], head=7)
    b4 = y4 + h4

    # 필라멘트 → 굿즈 제작(왼쪽 길)
    ys = q4[1] + bh / 2
    kit.arrow(ax, [(IL, ys), (lane, ys), (lane, y4 + 64), (IL, y4 + 64)], color=BLUE[0], lw=1.6, head=7)

    # 수상
    ya = b4 + 12
    hA = H - 6 - ya
    kit.rbox(ax, L, ya, R - L, hA, r=14, fc=WHITE, ec=HONEY[0], lw=1.4, z=1)
    medal(ax, IL + 10, ya + 22, 9, HONEY[0], HONEY[2])
    w1 = kit.text(ax, IL + 28, ya + 29, '대상', 16, 800, HONEY[0])
    kit.text(ax, IL + 28 + w1 + 10, ya + 29, '2025.12.02', ss, 600, MUTE)
    kit.text(ax, IL, ya + 53, '제2회 전북권 지역문제 해결 아이디어 경진대회', ss, 600, INK)
    kit.text(ax, IL, ya + 73, '전북특별자치도지사상 · 기빙플러스 상장', ss, 500, INK2)
    print('phone award box', ya, ya + hA)
    return fig


def build():
    kit.save(arch(), 'givingplus-filament-arch.svg')
    kit.save(arch_sm(), 'givingplus-filament-arch-sm.svg')


if __name__ == '__main__':
    kit.start()
    build()
