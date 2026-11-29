"""AWS 클라우드 활용 퍼스널컬러 챗봇(personal-color-bot) — 서비스 흐름 구조도.

  personal-color-bot-arch.svg / -arch-sm.svg  Notion '서비스 흐름' 1–4(Slack 챗봇과 대화 → 배경색 · 피부색 정보 입력 →
                                              색상 정보 조합 → 퍼스널 컬러 추천)를 AWS 클라우드 서버 위 챗봇 서비스로,
                                              그리고 '필요기능' 슬라이드의 두 기능(LAB 색 모델의 명도 · a · b 축,
                                              MTCNN 얼굴영역 추출 — Resize → 이미지 피라미드 → P-Net · R-Net · O-Net,
                                              단계마다 NMS · 박스 회귀)을 아래 모듈로.

사실의 근거: Notion 'AWS 클라우드 활용 퍼스널컬러 쳇봇 제작'(Description · 서비스 흐름 · 기술적 구성), 대학 재학 프로젝트 목록
('이미지의 색을 추출하여 데이터화, 검출된 데이터를 기반으로 추천 비교, AWS 클라우드 서버 이용'),
public/media/projects/personal-color-bot/01.webp(필요기능 슬라이드).
AWS 세부 서비스 · 판정 규칙(계절 톤 · 임계값) · LAB/MTCNN 구현 여부는 기록이 없어 그리지 않는다 — 두 기능은 '필요 기능'으로만 둔다.
LAB 그림의 축 끝 색 점은 축 방향(초록 · 마젠타 · 파랑 · 노랑)을 보여 주는 기호다.
"""
from matplotlib.patches import Circle, Polygon, Ellipse
from matplotlib.lines import Line2D
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
import math
import kit
from kit import INK, INK2, MUTE, LINE, TINT

WHITE = '#FFFDF9'
BL, HO, SA, PL, ST = 'blue', 'honey', 'sage', 'plum', 'stone'
# 축 끝 색(기호)
C_GREEN, C_MAGENTA, C_BLUE, C_YELLOW, C_BLACK = '#5E9E4F', '#B8457E', '#3F6E8C', '#D9A52A', '#2A1F18'


# ── 조각 ─────────────────────────────────────────────────────────────────────────────
def _ext(runs):
    asc = desc = 0
    for t, sz, wt, _ in runs:
        e = TextPath((0, 0), t, size=sz, prop=FontProperties(family='Pretendard', weight=kit.ic.WEIGHT[wt])).get_extents()
        asc, desc = max(asc, e.y1), max(desc, -e.y0)
    return asc, desc


def base(runs, cy):
    """글 잉크의 위아래 가운데가 cy에 오도록 하는 아랫줄(baseline) y"""
    asc, desc = _ext(runs)
    return cy + (asc - desc) / 2


def say(ax, x, cy, runs, ha='left', z=6):
    return kit.say(ax, x, base(runs, cy), runs, ha=ha, z=z)


def seg(ax, pts, color=INK2, lw=1.6, ls='-', z=4):
    xs, ys = zip(*pts)
    ax.add_line(Line2D(xs, ys, color=color, lw=lw * kit.PT, ls=ls, zorder=z, solid_capstyle='butt', dash_capstyle='butt'))



def box(ax, x, y, w, h, main, sub=None, tint=BL, solid=True, ms=15, ss=13.5, gap=6, mw=600):
    """둥근 상자 + 가운데 글(이름 · 아래 작은 설명) — 잉크 기준으로 가운데"""
    edge, bg, fill = TINT[tint]
    kit.rbox(ax, x, y, w, h, r=8, fc=fill if solid else WHITE, ec=edge, lw=1.3, z=3)
    cx = x + w / 2
    if not sub:
        say(ax, cx, y + h / 2, [(main, ms, mw, INK)], ha='center')
        return
    a1, d1 = _ext([(main, ms, mw, None)])
    a2, d2 = _ext([(sub, ss, 500, None)])
    tot = a1 + d1 + gap + a2 + d2
    top = y + (h - tot) / 2
    kit.text(ax, cx, top + a1, main, ms, mw, INK, ha='center')
    kit.text(ax, cx, top + a1 + d1 + gap + a2, sub, ss, 500, INK2, ha='center')


def frame(ax, x, y, w, h, title, tint, size=17, sub=None, sub_size=13.5):
    kit.module(ax, x, y, w, h, title, tint, size=size)
    if sub:
        kit.text(ax, x + 18 + kit.width(title, size, 700) + 10, y + 14 + size, sub, sub_size, 500, MUTE)




def badge(ax, cx, cy, n, r=12, size=14, fc=INK):
    ax.add_patch(Circle((cx, cy), r, fc=fc, ec=WHITE, lw=1.6 * kit.PT, zorder=8))
    say(ax, cx, cy, [(str(n), size, 700, WHITE)], ha='center', z=9)


def chip(ax, x, y, w, h, s, tint=HO, size=15, weight=600, ls='-'):
    edge = TINT[tint][0]
    kit.rbox(ax, x, y, w, h, r=7, fc=WHITE, ec=edge, lw=1.1, ls=ls, z=4)
    say(ax, x + w / 2, y + h / 2, [(s, size, weight, INK)], ha='center')


def step_col(ax, x, y, w, h, n, title, items, ms=15, ss=15, chip_h=32, gap=6, pad=16, title_dy=26):
    """한 단계 칸 — 꿀색 상자, 왼쪽 위 번호, 굵은 이름, 아래 흰 칩들"""
    edge, bg, fill = TINT[HO]
    kit.rbox(ax, x, y, w, h, r=10, fc=fill, ec=edge, lw=1.3, z=3)
    badge(ax, x + 26, y + title_dy, n)
    say(ax, x + w / 2, y + title_dy, [(title, ms, 700, INK)], ha='center')
    cy = y + h - pad - len(items) * chip_h - (len(items) - 1) * gap
    for s in items:
        chip(ax, x + pad, cy, w - 2 * pad, chip_h, s, size=ss)
        cy += chip_h + gap


def lab_axes(ax, cx, cy, rx, ry, L, dot=6, lw=1.4):
    """LAB 색 모델 기호 — 납작한 원판(a · b 평면) + 세로 명도축(L). 축 끝 점은 방향을 나타내는 색"""
    edge, bg, fill = TINT[ST]
    ax.add_patch(Ellipse((cx, cy), 2 * rx, 2 * ry, fc=fill, ec=edge, lw=1.0 * kit.PT, zorder=3))
    seg(ax, [(cx - rx, cy), (cx + rx, cy)], color=INK2, lw=lw, z=4)                      # a
    bx, by = rx * .55, ry * .95
    seg(ax, [(cx - bx, cy + by), (cx + bx, cy - by)], color=INK2, lw=lw, z=4)            # b
    seg(ax, [(cx, cy - L), (cx, cy + L)], color=INK2, lw=lw, z=4.5)                     # L
    for (x, y, c) in ((cx - rx, cy, C_GREEN), (cx + rx, cy, C_MAGENTA), (cx - bx, cy + by, C_BLUE), (cx + bx, cy - by, C_YELLOW)):
        ax.add_patch(Circle((x, y), dot, fc=c, ec=WHITE, lw=1.2 * kit.PT, zorder=5))
    ax.add_patch(Circle((cx, cy - L), dot + 1, fc=WHITE, ec=INK2, lw=1.2 * kit.PT, zorder=5))
    ax.add_patch(Circle((cx, cy + L), dot + 1, fc=C_BLACK, ec=WHITE, lw=1.2 * kit.PT, zorder=5))



# ── 넓은 그림 ──────────────────────────────────────────────────────────────────────────
def wide():
    W, H = 1100, 570
    fig, ax = kit.canvas(W, H)
    ms, ss = 15, 13.5
    r1t, r1b = 16, 248
    r2t, r2b = 280, 554

    # A Slack
    Ax, Aw = 16, 220
    frame(ax, Ax, r1t, Aw, r1b - r1t, 'Slack', BL)
    sx, sw = Ax + 18, Aw - 36
    box(ax, sx, 62, sw, 88, 'Slack 챗봇', '대화형 추천', BL, mw=700)
    badge(ax, sx + 26, 88, 1)
    box(ax, sx, 186, sw, 44, '사용자', None, BL, solid=False)
    ucx = sx + sw / 2
    kit.arrow(ax, [(ucx, 151), (ucx, 185)], head=7, both=True)
    say(ax, ucx + 12, 168, [('대화', ss, 600, INK2)])

    # B 챗봇 서비스 · AWS 클라우드 서버
    Bx, Bw = 276, 808
    frame(ax, Bx, r1t, Bw, r1b - r1t, '챗봇 서비스', HO, sub='AWS 클라우드 서버')
    cw, cg, cy0, ch = 228, 44, 96, 134
    cols = [Bx + 18 + i * (cw + cg) for i in range(3)]
    step_col(ax, cols[0], cy0, cw, ch, 2, '정보 입력', ['배경색 · 피부색', '이미지 색 추출 · 데이터화'])
    step_col(ax, cols[1], cy0, cw, ch, 3, '색상 정보 조합', ['배경색 + 얼굴 피부색', '조합 결과치 도출'])
    step_col(ax, cols[2], cy0, cw, ch, 4, '퍼스널 컬러 추천', ['검출 데이터 기반', '추천 결과 비교'])
    mid = cy0 + ch / 2
    for x in cols[:2]:
        kit.arrow(ax, [(x + cw, mid), (x + cw + cg, mid)])
    # 1 → 2 : 대화로 받은 정보
    kit.arrow(ax, [(sx + sw, 128), (cols[0], 128)])
    # 4 → 1 : 추천 결과를 챗봇으로
    ry = 76
    lab = '추천 결과'
    lw_ = kit.width(lab, ss, 600)
    rx4 = cols[2] + cw / 2
    lcx = (cols[1] + cols[1] + cw) / 2
    seg(ax, [(rx4, cy0), (rx4, ry), (lcx + lw_ / 2 + 10, ry)], color=TINT[HO][0])
    kit.arrow(ax, [(lcx - lw_ / 2 - 10, ry), (sx + sw, ry)], color=TINT[HO][0])
    say(ax, lcx, ry, [(lab, ss, 600, TINT[HO][0])], ha='center')

    # C 필요 기능
    Cx, Cw = 16, 1068
    frame(ax, Cx, r2t, Cw, r2b - r2t, '필요 기능', ST)
    edge = TINT[ST][0]
    # 필요 기능 → 이미지 색 추출 (점선)
    ex = cols[0] + cw / 2
    kit.arrow(ax, [(ex, r2t), (ex, cy0 + ch)], color=edge, ls=(0, (4, 3)))

    # LAB 패널
    px, py, pw, ph = Cx + 18, 322, 426, 216
    kit.rbox(ax, px, py, pw, ph, r=10, fc=WHITE, ec=edge, lw=1.3, z=2)
    say(ax, px + 18, py + 24, [('LAB 색 모델', ms, 700, INK), ('  명도 · 두 색축', ss, 500, MUTE)])
    lcx_, lcy_, lrx, lry, LL = px + 116, py + 128, 80, 24, 70
    lab_axes(ax, lcx_, lcy_, lrx, lry, LL)
    say(ax, lcx_ + 16, lcy_ - LL, [('L', ms, 800, INK)])
    say(ax, lcx_ + lrx + 12, lcy_ + 2, [('a', ms, 800, INK)])
    say(ax, lcx_ + lrx * .55 + 12, lcy_ - lry * .95 - 6, [('b', ms, 800, INK)])
    gx = px + 238
    rows = [(WHITE, C_BLACK, 'L · 명도', '흰색 100% ↔ 검정 0%'),
            (C_GREEN, C_MAGENTA, 'a 축', '초록(−) ↔ 마젠타(+)'),
            (C_BLUE, C_YELLOW, 'b 축', '파랑(−) ↔ 노랑(+)')]
    for i, (c0, c1, k, v) in enumerate(rows):
        cy = py + 70 + i * 54
        for j, c in enumerate((c0, c1)):
            ax.add_patch(Circle((gx + 6 + j * 16, cy), 6, fc=c, ec=INK2 if c == WHITE else WHITE, lw=1.1 * kit.PT, zorder=5))
        say(ax, gx + 34, cy, [(k, ms, 700, INK)])
        say(ax, gx + 34, cy + 20, [(v, ss, 500, INK2)])

    # MTCNN 패널
    mx, mw = px + pw + 20, Cx + Cw - 18 - (px + pw + 20)
    kit.rbox(ax, mx, py, mw, ph, r=10, fc=WHITE, ec=edge, lw=1.3, z=2)
    say(ax, mx + 18, py + 24, [('MTCNN 얼굴영역 추출', ms, 700, INK)])
    ix, iw = mx + 18, 104
    chip(ax, ix, py + 44, iw, 32, '입력 이미지', ST)
    kit.arrow(ax, [(ix + iw / 2, py + 76), (ix + iw / 2, py + 112)], head=8)
    say(ax, ix + iw / 2 + 12, py + 94, [('Resize', ss, 600, INK2)])
    ry0, rh = py + 112, 56
    kit.block(ax, ix, ry0, iw, rh, [('이미지', ms, 600, INK), ('피라미드', ms, 600, INK)], ST)
    fw = 96
    fx = mx + mw - 18 - fw
    n0, n1 = ix + iw + 28, fx - 28
    nw = (n1 - n0 - 2 * 28) / 3
    nets = [('P-Net', '1단계'), ('R-Net', '2단계'), ('O-Net', '3단계')]
    prev = ix + iw
    for i, (k, v) in enumerate(nets):
        x = n0 + i * (nw + 28)
        box(ax, x, ry0, nw, rh, k, v, ST, mw=700)
        kit.arrow(ax, [(prev, ry0 + rh / 2), (x, ry0 + rh / 2)], head=8)
        prev = x + nw
    kit.rbox(ax, fx, ry0 + 6, fw, rh - 12, r=4, fc=WHITE, ec=INK2, lw=1.3, ls=(0, (4, 2.5)), z=3)
    say(ax, fx + fw / 2, ry0 + rh / 2, [('얼굴 영역', ms, 600, INK)], ha='center')
    kit.arrow(ax, [(prev, ry0 + rh / 2), (fx, ry0 + rh / 2)], head=8)
    by = ry0 + rh + 10
    seg(ax, [(n0, by - 5), (n0, by), (n1, by), (n1, by - 5)], color=MUTE, lw=1.2)
    say(ax, (n0 + n1) / 2, by + 16, [('단계마다 NMS · 박스 회귀', ss, 500, INK2)], ha='center')
    return fig


# ── 휴대폰 세로 그림 ────────────────────────────────────────────────────────────────────
def phone():
    W = 360
    ms, ss, ts = 14, 12.5, 16
    L, R = 14, 346
    IX, IW = L + 16, R - L - 32
    a0 = 4
    a1 = a0 + 58
    b0 = a1 + 22
    b1 = b0 + 238
    c0 = b1 + 22
    c1 = c0 + 316
    H = c1 + 4
    assert 520 <= H <= 680, H
    fig, ax = kit.canvas(W, H)

    # A Slack — 제목 줄에 사용자 ⇄ 챗봇
    frame(ax, L, a0, R - L, a1 - a0, 'Slack', BL, size=ts)
    uy, uh = a0 + 11, 36
    ux, uw = 96, 70
    box(ax, ux, uy, uw, uh, '사용자', None, BL, solid=False, ms=ms)
    kx = ux + uw + 40
    kw = IX + IW - kx
    edge, bg, fill = TINT[BL]
    kit.rbox(ax, kx, uy, kw, uh, r=8, fc=fill, ec=edge, lw=1.3, z=3)
    badge(ax, kx + 18, uy + uh / 2, 1, r=10, size=12.5)
    say(ax, kx + 36 + (kw - 36) / 2, uy + uh / 2, [('Slack 챗봇', ms, 700, INK)], ha='center')
    kit.arrow(ax, [(ux + uw, uy + uh / 2), (kx, uy + uh / 2)], head=7, both=True)

    # B 챗봇 서비스 — 2 · 3 · 4 단계
    frame(ax, L, b0, R - L, b1 - b0, '챗봇 서비스', HO, size=ts, sub='AWS 클라우드 서버', sub_size=ss)
    steps = [(2, '정보 입력', '배경색 · 피부색 · 이미지 색 추출 · 데이터화'),
             (3, '색상 정보 조합', '배경색 + 얼굴 피부색 → 조합 결과치 도출'),
             (4, '퍼스널 컬러 추천', '검출 데이터 기반 추천 결과 비교')]
    sh, sg = 52, 14
    edge, bg, fill = TINT[HO]
    ys = []
    for i, (n, t, d) in enumerate(steps):
        y = b0 + 42 + i * (sh + sg)
        ys.append(y)
        kit.rbox(ax, IX, y, IW, sh, r=9, fc=fill, ec=edge, lw=1.3, z=3)
        badge(ax, IX + 20, y + 17, n, r=10, size=12.5)
        say(ax, IX + 38, y + 17, [(t, ms, 700, INK)])
        say(ax, IX + 38, y + 37, [(d, ss, 500, INK2)])
        if i:
            kit.arrow(ax, [(IX + 20, y - sg), (IX + 20, y)], head=6)
    # 1 → 2
    fx = kx + kw / 2
    kit.arrow(ax, [(fx, uy + uh), (fx, ys[0])], head=7)
    # 4 → 1 (오른쪽 길)
    lane = 353
    kit.arrow(ax, [(IX + IW, ys[2] + sh / 2), (lane, ys[2] + sh / 2), (lane, uy + uh / 2), (kx + kw, uy + uh / 2)],
              color=TINT[HO][0], head=7)
    say(ax, lane - 10, (a1 + b0) / 2, [('추천 결과', ss, 600, TINT[HO][0])], ha='right')

    # C 필요 기능 — 점선은 2단계(이미지 색 추출)로
    frame(ax, L, c0, R - L, c1 - c0, '필요 기능', ST, size=ts)
    jy = (b1 + c0) / 2
    kit.arrow(ax, [(150, c0), (150, jy), (7, jy), (7, ys[0] + sh / 2), (IX, ys[0] + sh / 2)],
              color=TINT[ST][0], ls=(0, (4, 3)), head=7)
    say(ax, IX, c0 + 58, [('LAB 색 모델', ms, 700, INK), ('  명도 · 두 색축', ss, 500, MUTE)])
    lcx, lcy, lrx, lry, LL = IX + 58, c0 + 128, 52, 15, 42
    lab_axes(ax, lcx, lcy, lrx, lry, LL, dot=5.5, lw=1.3)
    say(ax, lcx + 13, lcy - LL, [('L', ms, 800, INK)])
    say(ax, lcx + lrx * .55 + 10, lcy - lry * .95 - 6, [('b', ms, 800, INK)])
    say(ax, lcx + lrx + 10, lcy + 1, [('a', ms, 800, INK)])
    gx = IX + 138
    rows = [(WHITE, C_BLACK, 'L · 명도', '흰색 100% ↔ 검정 0%'),
            (C_GREEN, C_MAGENTA, 'a 축', '초록(−) ↔ 마젠타(+)'),
            (C_BLUE, C_YELLOW, 'b 축', '파랑(−) ↔ 노랑(+)')]
    for i, (q0, q1, k, v) in enumerate(rows):
        cy = c0 + 92 + i * 36
        for j, c in enumerate((q0, q1)):
            ax.add_patch(Circle((gx + 5 + j * 13, cy - 8), 5, fc=c, ec=INK2 if c == WHITE else WHITE, lw=1.0 * kit.PT, zorder=5))
        say(ax, gx + 28, cy - 8, [(k, ms, 700, INK)])
        say(ax, gx + 28, cy + 10, [(v, ss, 500, INK2)])

    say(ax, IX, c0 + 202, [('MTCNN 얼굴영역 추출', ms, 700, INK)])
    ry0, rh = c0 + 216, 44
    pw = 72
    kit.rbox(ax, IX, ry0, pw, rh, r=8, fc=TINT[ST][2], ec=TINT[ST][0], lw=1.3, z=3)
    box(ax, IX, ry0, pw, rh, '피라미드', 'Resize', ST, ms=ms, ss=ss, gap=4)
    nw, ng = 58, (IW - pw - 3 * 58) / 3
    prev = IX + pw
    nets = [('P-Net', '1단계'), ('R-Net', '2단계'), ('O-Net', '3단계')]
    for i, (k, v) in enumerate(nets):
        x = IX + pw + ng + i * (nw + ng)
        box(ax, x, ry0, nw, rh, k, v, ST, ms=ms, ss=ss, gap=4, mw=700)
        kit.arrow(ax, [(prev, ry0 + rh / 2), (x, ry0 + rh / 2)], head=6)
        prev = x + nw
    fw, fh = 84, 30
    ox = prev - nw / 2
    fy = ry0 + rh + 14
    kit.rbox(ax, IX + IW - fw, fy, fw, fh, r=4, fc=WHITE, ec=INK2, lw=1.2, ls=(0, (4, 2.5)), z=3)
    say(ax, IX + IW - fw / 2, fy + fh / 2, [('얼굴 영역', ms, 600, INK)], ha='center')
    kit.arrow(ax, [(ox, ry0 + rh), (ox, fy)], head=6)
    say(ax, IX, fy + fh / 2, [('단계마다 NMS · 박스 회귀', ss, 500, INK2)])
    return fig


def build():
    kit.save(wide(), 'personal-color-bot-arch.svg')
    kit.save(phone(), 'personal-color-bot-arch-sm.svg')


if __name__ == '__main__':
    kit.start()
    build()
