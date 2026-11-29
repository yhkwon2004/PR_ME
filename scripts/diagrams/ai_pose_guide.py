"""PicPose — AI 포즈 · 구도 추천(ai-pose-guide) 시스템 구조도.

  ai-pose-guide-arch.svg / -arch-sm.svg  4가지 입력(배경 이미지 · 촬영 모드와 분위기 · 인원수와 등록 인물 · 추천 강도)과
                                         학습 파이프라인(01 수집 → 02 분리: Instance Segmentation · Mask R-CNN · SAM →
                                         03 학습: 장소별 패턴 모델링)이 PicPose AI 엔진(배경 분석 · 구도 인식 4요소 →
                                         04 추천)에서 만나 3D 마네킹 가이드로 나가고, B2B 부스와 B2C 앱이 같은 엔진을 쓴다.

사실의 근거: public/media/projects/ai-pose-guide/s05 · s06 · s07 · s08 · s09.webp(질문 · 4가지 입력 · 구도 4요소 ·
How it works와 학습 파이프라인 · 두 인터페이스)와 briefs/projects.json ai-pose-guide.
피치덱 각주의 InstaPose 수치(참고 논문 값) · 기대 효과 수치 · 파트너사는 PicPose 자체 성과가 아니어서 그리지 않는다.
세그멘테이션 모델은 피치덱 기술 스택 표기(Mask R-CNN · SAM)만 쓴다. 구도 아이콘과 마네킹 그림은 개념을 나타낸 기호다.
"""
import math
from matplotlib.patches import Circle, Ellipse
from matplotlib.lines import Line2D
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
import kit
from kit import INK, INK2, MUTE, LINE, TINT

WHITE = '#FFFDF9'
DASH = (0, (5, 3))
LANE = ('#8C7B6E', '#F8F4EE', '#E4DBCF')
PINK = '#E7A6C4'                                     # 질문 상자 안 강조(피치덱 분홍을 옅게)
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


def comp_icon(ax, x, y, w, h, kind, color):
    """구도 4요소 기호 — 대칭선 · 황금분할(3분할) · 소실점 · 프레이밍"""
    lw = 1.3 * kit.PT
    kit.rbox(ax, x, y, w, h, r=4, fc=WHITE, ec=color, lw=1.2, z=5)

    def ln(xs, ys, ls='-', a=1, l=lw):
        ax.add_line(Line2D(xs, ys, color=color, lw=l, ls=ls, alpha=a, zorder=5.2, solid_capstyle='round'))
    if kind == 'sym':
        ln([x + w / 2, x + w / 2], [y + 4, y + h - 4], ls=(0, (2, 2)))
        for dx in (w * .22, w * .36):
            ln([x + w / 2 - dx, x + w / 2 - dx], [y + 8, y + h - 8], l=2.4 * kit.PT)
            ln([x + w / 2 + dx, x + w / 2 + dx], [y + 8, y + h - 8], l=2.4 * kit.PT)
    elif kind == 'third':
        for k in (1, 2):
            ln([x + w * k / 3, x + w * k / 3], [y + 3, y + h - 3], a=.7)
            ln([x + 3, x + w - 3], [y + h * k / 3, y + h * k / 3], a=.7)
        ax.add_patch(Circle((x + w * 2 / 3, y + h / 3), 3.6, fc=color, ec='none', zorder=5.4))
    elif kind == 'vanish':
        vx, vy = x + w / 2, y + h * .48
        for px, py in ((x + 3, y + 3), (x + w - 3, y + 3), (x + 3, y + h - 3), (x + w - 3, y + h - 3)):
            ln([px, vx], [py, vy], a=.85)
        ax.add_patch(Circle((vx, vy), 3.4, fc=color, ec='none', zorder=5.4))
    elif kind == 'frame':
        kit.rbox(ax, x + w * .2, y + h * .2, w * .6, h * .6, r=3, fc='none', ec=color, lw=2.2, z=5.3)
        ax.add_patch(Circle((x + w / 2, y + h / 2), 3.4, fc=color, ec='none', zorder=5.4))


def mannequin(ax, cx, top, s, color, body='#CBB2D5'):
    """마네킹 기호(그림 문자) — 머리 · 몸통 · 팔 · 다리를 한 색으로, 발밑에 설 자리(점선 타원)"""
    def limb(x0, y0, x1, y1, t):
        ax.add_line(Line2D([cx + x0 * s, cx + x1 * s], [top + y0 * s, top + y1 * s], color=body, lw=t * s * kit.PT,
                           solid_capstyle='round', zorder=5.1))
    ax.add_patch(Ellipse((cx, top + 101 * s), 62 * s, 14 * s, fc='none', ec=color, lw=1.4 * kit.PT, ls=(0, (3, 2.5)), zorder=5))
    for sg in (-1, 1):
        limb(sg * 7, 54, sg * 9, 96, 10)                # 다리 — 굵기 px
        limb(sg * 15, 27, sg * 21, 58, 8)               # 팔
    kit.rbox(ax, cx - 15 * s, top + 22 * s, 30 * s, 38 * s, r=9 * s, fc=body, ec='none', lw=0, z=5.2)
    ax.add_patch(Circle((cx, top + 10 * s), 10 * s, fc=body, ec='none', zorder=5.3))


INPUTS = [('INPUT 01', '배경 이미지', '부스 카메라 · 앱 갤러리'),
          ('INPUT 02', '촬영 모드 · 분위기', '인생네컷 · OOTD · 여행 …'),
          ('INPUT 03', '인원수 · 등록 인물', '1–6명 · 얼굴 · 체형 등록'),
          ('INPUT 04', '추천 강도', '3장(소극) ~ 12장(적극)')]
COMP = [('sym', '대칭선', '가로수길 · 복도'), ('third', '황금분할', '3분할 교차점'),
        ('vanish', '소실점', '원근감 · 깊이감'), ('frame', '프레이밍', '문틀 · 창틀')]
REC = ['유행 반영 포즈', '구도선 · 설 자리', '인원수만큼 마네킹', '추천 포즈 카드 3~12장']


# ── 넓은 그림 ────────────────────────────────────────────────────────────────────────────
def arch():
    W, H = 1100, 560
    fig, ax = kit.canvas(W, H)
    top, bot = 16, 548
    A = (12, 214); E = (870, 218)
    P0, P1_ = 262, 842                                # 학습 파이프라인 · 엔진 가로 범위
    hon, sto, plu, sag, blu = (TINT[k][0] for k in ('honey', 'stone', 'plum', 'sage', 'blue'))

    # A 4가지 입력
    frame(ax, A[0], top, A[1], bot - top, '4가지 입력', 'honey')
    ax0, aw = A[0] + 14, A[1] - 28
    bh, gp = 78, 38
    y0 = 64 + (bot - 14 - 64 - (4 * bh + 3 * gp)) / 2
    for i, (k, n, s_) in enumerate(INPUTS):
        y = y0 + i * (bh + gp)
        box(ax, ax0, y, aw, bh, [(k, S2, 700, hon), (n, S1, 700, INK), (s_, S2, 500, INK2)], 'honey', solid=(i == 0))
        if i:
            kit.text(ax, ax0 + aw / 2, base([('+', 17, 700, None)], y - gp / 2), '+', 17, 700, MUTE, ha='center')

    # B 학습 파이프라인(위 띠)
    bt, bb = 16, 142
    frame(ax, P0, bt, P1_ - P0, bb - bt, '학습 파이프라인', 'stone', sub='Instagram Graph API · OpenStreetMap POI')
    bx0, bw = P0 + 14, P1_ - P0 - 28
    PW = [158, 212, 158]
    g = (bw - sum(PW)) / 2
    PL = [[[('01 ', S2, 700, sto), ('수집', S1, 700, INK)], ('인스타 · 외부 사진', S2, 500, INK2), ('위치 · 해시태그 기반', S2, 500, INK2)],
          [[('02 ', S2, 700, sto), ('분리', S1, 700, INK)], ('Instance Segmentation', S2, 600, INK), ('Mask R-CNN · SAM', S2, 500, INK2)],
          [[('03 ', S2, 700, sto), ('학습', S1, 700, INK)], ('장소별 패턴 모델링', S2, 500, INK2), ('배치 · 포즈 · 구도 유형', S2, 500, INK2)]]
    xs = []
    x = bx0
    for i, (w, rows) in enumerate(zip(PW, PL)):
        box(ax, x, 60, w, 70, rows, 'stone')
        if i:
            kit.arrow(ax, [(x - g, 95), (x, 95)])
        xs.append((x, w))
        x += w + g

    # C PicPose AI 엔진
    ct = 182
    frame(ax, P0, ct, P1_ - P0, bot - ct, 'PicPose AI 엔진', 'plum')
    cx0 = P0 + 14
    LW_ = 262
    # 배경 분석 · 구도 인식
    edge, bg, fill = TINT['plum']
    ly0, ly1 = 232, 532
    kit.rbox(ax, cx0, ly0, LW_, ly1 - ly0, r=8, fc=fill, ec=edge, lw=1.3, z=3)
    stack(ax, cx0 + LW_ / 2, ly0 + 26, [('배경 분석 · 구도 인식', S1, 700, INK), ('사진작가의 구도 기법을 AI가 인식', S2, 500, INK2)])
    tw = (LW_ - 16 - 8) / 2
    th = 110
    for i, (k, n, s_) in enumerate(COMP):
        r_, c_ = divmod(i, 2)
        tx, ty = cx0 + 8 + c_ * (tw + 8), ly0 + 62 + r_ * (th + 8)
        kit.rbox(ax, tx, ty, tw, th, r=7, fc=WHITE, ec=edge, lw=1.1, z=4)
        comp_icon(ax, tx + tw / 2 - 28, ty + 10, 56, 38, k, edge)
        stack(ax, tx + tw / 2, ty + 80, [(n, S1, 700, INK), (s_, S2, 500, INK2)])
    # 04 추천
    rx0 = cx0 + LW_ + 36
    RW = P1_ - 14 - rx0
    ry0, ry1 = 232, 410
    kit.rbox(ax, rx0, ry0, RW, ry1 - ry0, r=8, fc=fill, ec=edge, lw=1.3, z=3)
    hr = [('04 ', S2, 700, edge), ('추천', S1, 700, INK), ('  장소 맞춤', S2, 500, INK2)]
    kit.say(ax, rx0 + RW / 2, base(hr, ry0 + 22), hr, ha='center', z=6)
    for i, t in enumerate(REC):
        box(ax, rx0 + 10, ry0 + 38 + i * 34, RW - 20, 30, [(t, S1, 600, INK)], 'plum', solid=False, r=6, lw=1.0, z=4)
    kit.arrow(ax, [(cx0 + LW_, 300), (rx0, 300)])
    # 03 학습 → 04 추천
    px_ = xs[2][0] + xs[2][1] / 2
    ax_ = min(max(px_, rx0 + 30), rx0 + RW - 30)
    kit.arrow(ax, [(ax_, 130), (ax_, ry0)])
    lab = [('장소별 유행 패턴', S2, 600, INK2)]
    kit.say(ax, ax_ - 12, base(lab, (bb + ct) / 2), lab, ha='right', z=6)
    # 질문 상자
    qy0, qy1 = 428, 532
    kit.rbox(ax, rx0, qy0, RW, qy1 - qy0, r=10, fc=INK, ec='none', lw=0, z=3)
    stack(ax, rx0 + RW / 2, (qy0 + qy1) / 2, [('“왜 AI는 찍은 사진만 고치고,', S1, 700, WHITE), ('찍기 전에는 도와주지 않는가?”', S1, 700, WHITE),
                                            ('촬영 직전의 30초를 채운다', S2, 600, PINK)], gap=7)
    # 입력 → 엔진
    kit.arrow(ax, [(A[0] + A[1], 382), (P0, 382)])

    # E 출력 — 3D 마네킹 가이드 → 부스 · 앱
    frame(ax, E[0], top, E[1], bot - top, '출력', 'sage')
    ex0, ew = E[0] + 14, E[1] - 28
    sedge, sbg, sfill = TINT['sage']
    my0, my1 = 64, 300
    kit.rbox(ax, ex0, my0, ew, my1 - my0, r=8, fc=sfill, ec=sedge, lw=1.3, z=3)
    kit.rbox(ax, ex0 + 10, my0 + 10, ew - 20, 150, r=6, fc=WHITE, ec=sedge, lw=1.0, z=4)
    gx0, gy0, gw, gh = ex0 + 10, my0 + 10, ew - 20, 150
    for k in (1, 2):
        ax.add_line(Line2D([gx0 + gw * k / 3] * 2, [gy0 + 6, gy0 + gh - 6], color=plu, lw=.9 * kit.PT, ls=(0, (3, 3)), alpha=.6, zorder=4.5))
        ax.add_line(Line2D([gx0 + 6, gx0 + gw - 6], [gy0 + gh * k / 3] * 2, color=plu, lw=.9 * kit.PT, ls=(0, (3, 3)), alpha=.6, zorder=4.5))
    mannequin(ax, gx0 + gw * 2 / 3, gy0 + 14, 1.1, plu)
    stack(ax, ex0 + ew / 2, my0 + 196, [('3D 마네킹 가이드', S1, 700, INK), ('“여기에 이렇게”', S2, 500, INK2)])
    kit.arrow(ax, [(rx0 + RW, 280), (ex0, 280)])
    # 두 채널
    rail = ex0 + 10
    cxw = ex0 + 26
    cw_ = ex0 + ew - cxw
    CH = [(340, ['B2B 부스', ('4컷마다 다른 포즈', S2, 500, INK2), ('테두리 마네킹 + 예시 사진', S2, 500, INK2)]),
          (440, ['B2C 앱', ('라이브뷰 마네킹 오버레이', S2, 500, INK2), ('AI 코칭 · Flutter', S2, 500, INK2)])]
    lab = [('동일 AI 엔진', S2, 700, sedge)]
    kit.say(ax, cxw, base(lab, 320), lab, z=6)
    seg(ax, [(rail, my1), (rail, CH[-1][0] + 46)])
    for y_, rows in CH:
        box(ax, cxw, y_, cw_, 92, [(rows[0], S1, 700, INK)] + rows[1:], 'sage', solid=False)
        kit.arrow(ax, [(rail, y_ + 46), (cxw, y_ + 46)], head=7)
    return fig


# ── 휴대폰 세로 그림 ──────────────────────────────────────────────────────────────────────
def arch_sm():
    W, H = 360, 668
    fig, ax = kit.canvas(W, H)
    MX, MW = 20, 328                                 # 왼쪽 10 줄은 입력 → 엔진 길
    IX, IW = MX + 12, MW - 24
    cx = MX + MW / 2
    T = 16
    hon, sto, plu, sag = (TINT[k][0] for k in ('honey', 'stone', 'plum', 'sage'))

    def mod(y, h, title, tint, sub=None):
        frame(ax, MX, y, MW, h, title, tint, size=T, sub=sub, sub_size=P2)
        return y + h

    # 1 4가지 입력 — 2 × 2
    y1 = 2
    b1 = mod(y1, 144, '4가지 입력', 'honey')
    cw2 = (IW - 6) / 2
    for i, (k, n, s_) in enumerate(INPUTS):
        r_, c_ = divmod(i, 2)
        x0, y0 = IX + c_ * (cw2 + 6), y1 + 40 + r_ * 52
        box(ax, x0, y0, cw2, 46, [[(k[-2:] + ' ', P2, 700, hon), (n, P1, 700, INK)], (s_, P2, 500, INK2)], 'honey', solid=(i == 0), gap=5)

    # 2 학습 파이프라인 — 01 → 02 → 03
    y2 = b1 + 14
    b2 = mod(y2, 92, '학습 파이프라인', 'stone', sub='Instance Segmentation')
    PLs = [[[('01 ', P2, 700, sto), ('수집', P1, 700, INK)], ('위치 · 해시태그', P2, 500, INK2)],
           [[('02 ', P2, 700, sto), ('분리', P1, 700, INK)], ('Mask R-CNN · SAM', P2, 500, INK2)],
           [[('03 ', P2, 700, sto), ('학습', P1, 700, INK)], ('장소별 패턴', P2, 500, INK2)]]
    pws = [max(rw(runs_of(r)) for r in rows) + 16 for rows in PLs]
    g = (IW - sum(pws)) / 2
    x = IX
    pcs = []
    for i, (rows, w) in enumerate(zip(PLs, pws)):
        box(ax, x, y2 + 40, w, 46, rows, 'stone', gap=5)
        if i:
            kit.arrow(ax, [(x - g, y2 + 63), (x, y2 + 63)], head=6)
        pcs.append(x + w / 2)
        x += w + g

    # 3 PicPose AI 엔진
    y3 = b2 + 26
    b3 = mod(y3, 210, 'PicPose AI 엔진', 'plum', sub='촬영 직전의 30초를 채운다')
    kit.arrow(ax, [(pcs[2], y2 + 86), (pcs[2], y3)], head=7)               # 03 학습 → 엔진
    lab = [('장소별 패턴', P2, 600, INK2)]
    kit.say(ax, pcs[2] - 9, base(lab, (b2 + y3) / 2), lab, ha='right', z=6)
    l1 = [('배경 분석 · 구도 인식', P2, 700, plu)]
    kit.say(ax, IX, base(l1, y3 + 45), l1, z=6)
    tw = (IW - 18) / 4
    edge = plu
    for i, (k, n, s_) in enumerate(COMP):
        tx, ty = IX + i * (tw + 6), y3 + 56
        kit.rbox(ax, tx, ty, tw, 58, r=7, fc=WHITE, ec=edge, lw=1.1, z=4)
        comp_icon(ax, tx + tw / 2 - 19, ty + 7, 38, 22, k, edge)
        r1 = [(n, P1, 700, INK)]
        kit.say(ax, tx + tw / 2, base(r1, ty + 43), r1, ha='center', z=6)
    kit.arrow(ax, [(IX + 2 * tw + 9, y3 + 114), (IX + 2 * tw + 9, y3 + 128)], head=6)
    l2 = [('04 추천', P2, 700, plu), ('  장소 맞춤', P2, 500, INK2)]
    kit.say(ax, IX, base(l2, y3 + 137), l2, z=6)
    for i, t in enumerate(REC):
        r_, c_ = divmod(i, 2)
        box(ax, IX + c_ * (cw2 + 6), y3 + 147 + r_ * 30, cw2, 27, [(t, P2, 600, INK)], 'plum', solid=False, r=6, lw=1.0, z=4)
    # 입력 → 엔진(왼쪽 길)
    seg(ax, [(MX, y1 + 92), (10, y1 + 92), (10, y3 + 85)])
    kit.arrow(ax, [(10, y3 + 85), (MX, y3 + 85)], head=6)

    # 4 출력
    y4 = b3 + 14
    kit.arrow(ax, [(cx, b3), (cx, y4)], head=7)
    b4 = mod(y4, H - 2 - y4, '출력', 'sage')
    sedge, sbg, sfill = TINT['sage']
    kit.rbox(ax, IX, y4 + 38, IW, 54, r=8, fc=sfill, ec=sedge, lw=1.2, z=3)
    kit.rbox(ax, IX + 8, y4 + 43, 60, 44, r=5, fc=WHITE, ec=sedge, lw=1.0, z=4)
    mannequin(ax, IX + 38, y4 + 46, .35, plu)
    stack(ax, IX + 82, y4 + 65, [('3D 마네킹 가이드', P1, 700, INK), ('“여기에 이렇게”', P2, 500, INK2)], ha='left', gap=5)
    lab = [('동일 AI 엔진', P2, 700, sedge)]
    kit.say(ax, IX + IW - 10, base(lab, y4 + 65), lab, ha='right', z=6)
    fy = y4 + 102
    seg(ax, [(cx, y4 + 92), (cx, fy)])
    c1, c2 = IX + cw2 / 2, IX + cw2 + 6 + cw2 / 2
    seg(ax, [(c1, fy), (c2, fy)])
    for c_ in (c1, c2):
        kit.arrow(ax, [(c_, fy), (c_, fy + 12)], head=6)
    CHs = [['B2B 부스', ('4컷마다 다른 포즈', P2, 500, INK2)], ['B2C 앱', ('라이브 마네킹 · AI 코칭', P2, 500, INK2)]]
    for i, rows in enumerate(CHs):
        box(ax, IX + i * (cw2 + 6), fy + 12, cw2, 44, [(rows[0], P1, 700, INK), rows[1]], 'sage', solid=False, gap=4.5)
    return fig


def build():
    kit.save(arch(), 'ai-pose-guide-arch.svg')
    kit.save(arch_sm(), 'ai-pose-guide-arch-sm.svg')


if __name__ == '__main__':
    kit.start()
    build()
