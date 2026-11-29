"""세잎(SAFE) — 작업자 자세감지 iOS 앱(worker-posture-ios) 처리 흐름도.

  worker-posture-ios-arch.svg / -arch-sm.svg  카메라 프레임 → YOLO 보호구 탐지(Vision · Core ML, 5클래스 · 클래스별 임계값)
                                              → IoU 매칭 → EMA 트래킹 → 착용 판정(helmetOK · vestOK) → 화면 라벨,
                                              그리고 같은 프레임 → MoveNet 17개 키포인트 → 관절 각도(세 점 사잇각) →
                                              각도 버퍼 평균 → RULA · REBA(+정적 · 반복) · OWAS(작업물 무게 가중치)
                                              → 기준 점수(RULA ≥ 5 · REBA ≥ 8 · OWAS ≥ 3) 이상이면 점수와 화면 캡처 저장.

사실의 근거: Notion '작업자 자세감지 iOS 앱' 페이지의 처리 흐름 · Swift 원문 코드(PPEClasses · PPEParams · BodyPart ·
PoseAngle · RULA/REBA/OWASEvaluator)와 public/media/projects/worker-posture-ios/01 · 03.webp(앱 이름 · 화면 라벨),
briefs/projects.json worker-posture-ios. 처리 순서는 Notion의 '카메라 프레임 → YOLO → MoveNet → 관절 각도 → 자세 점수'
그대로 그린다. MoveNet이 Core ML로 돌았는지는 기록이 없어 'Vision · Core ML'은 YOLO에만 붙인다.
TwistAndBending 보정 · 버퍼 평가 주기 · 데이터셋 · 정확도는 기록이 없어 그리지 않는다.
뼈대 그림(17점)은 MoveNet 키포인트 17개(코 · 눈 · 귀 · 어깨 · 팔꿈치 · 손목 · 엉덩이 · 무릎 · 발목)를 나타낸 기호다.
"""
import math
from matplotlib.patches import Circle, Arc
from matplotlib.lines import Line2D
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
import kit
from kit import INK, INK2, MUTE, LINE, TINT

WHITE = '#FFFDF9'
DASH = (0, (5, 3))
LANE = ('#8C7B6E', '#F8F4EE', '#E4DBCF')
WEAR = '#4C8744'                                     # 착용 클래스
NOWEAR = '#B5472C'                                   # 미착용 클래스
SAFE = '#EC6A28'                                     # 세잎 브랜드 주황(01.webp 컬러 시스템 ec6a28)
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


def skeleton(ax, x, y, w, h, color, r=2.6, lw=1.6):
    """MoveNet 17개 키포인트 뼈대 기호 — (x, y, w, h) 칸 안에"""
    P = {'nose': (0, 6), 'leye': (-3.5, 3), 'reye': (3.5, 3), 'lear': (-8, 5), 'rear': (8, 5),
         'lsh': (-15, 22), 'rsh': (15, 22), 'lel': (-21, 42), 'rel': (21, 42), 'lwr': (-24, 61), 'rwr': (24, 61),
         'lhip': (-9, 60), 'rhip': (9, 60), 'lkn': (-11, 84), 'rkn': (11, 84), 'lan': (-12, 107), 'ran': (12, 107)}
    E = [('lsh', 'rsh'), ('lsh', 'lel'), ('lel', 'lwr'), ('rsh', 'rel'), ('rel', 'rwr'), ('lsh', 'lhip'), ('rsh', 'rhip'),
         ('lhip', 'rhip'), ('lhip', 'lkn'), ('lkn', 'lan'), ('rhip', 'rkn'), ('rkn', 'ran'),
         ('nose', 'leye'), ('nose', 'reye'), ('leye', 'lear'), ('reye', 'rear')]
    sx, sy = w / 52, h / 110
    s = min(sx, sy)
    ox, oy = x + w / 2, y + (h - 110 * s) / 2 - 1 * s
    pt = {k: (ox + vx * s, oy + vy * s) for k, (vx, vy) in P.items()}
    for a, b in E:
        ax.add_line(Line2D([pt[a][0], pt[b][0]], [pt[a][1], pt[b][1]], color=color, lw=lw * kit.PT, alpha=.75, zorder=5,
                           solid_capstyle='round'))
    for k, (px, py) in pt.items():
        ax.add_patch(Circle((px, py), r, fc=WHITE, ec=color, lw=1.3 * kit.PT, zorder=5.2))
    return len(pt)


def angle_icon(ax, bx, by, color, size=S2, scale=1.0):
    """세 점 a · b · c와 꼭짓점 b의 사잇각 θ"""
    a = (bx - 22 * scale, by - 34 * scale)
    c = (bx + 44 * scale, by - 10 * scale)
    for p in (a, c):
        ax.add_line(Line2D([bx, p[0]], [by, p[1]], color=color, lw=1.6 * kit.PT, zorder=5, solid_capstyle='round'))
    t1 = math.degrees(math.atan2(a[1] - by, a[0] - bx))
    t2 = math.degrees(math.atan2(c[1] - by, c[0] - bx))
    ax.add_patch(Arc((bx, by), 26 * scale, 26 * scale, theta1=min(t1, t2), theta2=max(t1, t2), ec=color, lw=1.4 * kit.PT, zorder=5))
    for p in (a, (bx, by), c):
        ax.add_patch(Circle(p, 3.0 * scale, fc=color, ec='none', zorder=5.2))
    return a, c


def table_row(ax, x0, x1, cy, dot, name, val, vcol, size=S2):
    ax.add_patch(Circle((x0 + 4, cy), 3.6, fc=dot, ec='none', zorder=6))
    r1 = [(name, size, 600, INK)]
    kit.say(ax, x0 + 14, base(r1, cy), r1, z=6)
    r2 = [(val, size, 700, vcol)]
    kit.say(ax, x1, base(r2, cy), r2, ha='right', z=6)


PPE = [('Person', '0.80', INK2), ('Hardhat', '0.60', WEAR), ('NO-Hardhat', '0.80', NOWEAR),
       ('Safety Vest', '0.60', WEAR), ('NO-Safety Vest', '0.80', NOWEAR)]
ANG = ['목', '허리', '위팔', '아래팔', '다리', '골반']


# ── 넓은 그림 ────────────────────────────────────────────────────────────────────────────
def arch():
    W, H = 1100, 540
    fig, ax = kit.canvas(W, H)
    top, sbot, fbot = 16, 424, 524          # 위 · 짧은 모듈 아래 · 긴 모듈 아래
    A = (12, 130); B = (171, 250); C = (450, 220); D = (699, 204); E = (932, 156)
    frame(ax, A[0], top, A[1], sbot - top, '입력', 'stone')
    frame(ax, B[0], top, B[1], fbot - top, '보호구 탐지', 'honey')
    frame(ax, C[0], top, C[1], sbot - top, '관절 추정', 'blue')
    frame(ax, D[0], top, D[1], sbot - top, '자세 평가', 'plum')
    frame(ax, E[0], top, E[1], fbot - top, '기록', 'sage')
    hon, blu, plu, sag = (TINT[k][0] for k in ('honey', 'blue', 'plum', 'sage'))

    # A 입력
    ax0, aw = A[0] + 14, A[1] - 28
    box(ax, ax0, 66, aw, 52, ['카메라 프레임', ('실시간', S2, 500, INK2)], 'stone')
    box(ax, ax0, 136, aw, 52, [('추론 중이면', S2, 500, INK2), ('프레임 건너뜀', S2, 500, INK2)], 'stone', solid=False)

    # B 보호구 탐지 — YOLO 5클래스 · 임계값 → IoU 매칭 → EMA 트래킹 → 착용 판정
    bx0, bw = B[0] + 14, B[1] - 28
    bcx = bx0 + bw / 2
    edge, bg, fill = TINT['honey']
    kit.rbox(ax, bx0, 66, bw, 200, r=8, fc=fill, ec=edge, lw=1.3, z=3)
    stack(ax, bcx, 92, [('YOLO 보호구 탐지', S1, 700, INK), ('Vision · Core ML · 5클래스', S2, 500, INK2)])
    px0, px1 = bx0 + 8, bx0 + bw - 8
    kit.rbox(ax, px0, 116, px1 - px0, 140, r=6, fc=WHITE, ec=edge, lw=1.0, z=4)
    hr = [('클래스', S2, 600, MUTE)]
    kit.say(ax, px0 + 12, base(hr, 130), hr, z=6)
    hr2 = [('임계값', S2, 600, MUTE)]
    kit.say(ax, px1 - 10, base(hr2, 130), hr2, ha='right', z=6)
    seg(ax, [(px0 + 8, 141), (px1 - 8, 141)], color=LINE, lw=1.0, z=5)
    for i, (n, v, c) in enumerate(PPE):
        table_row(ax, px0 + 8, px1 - 10, 156 + i * 21, c, n, v, c)
    kit.arrow(ax, [(bcx, 266), (bcx, 284)])
    box(ax, bx0, 284, bw, 50, ['IoU 매칭', ('Person과 IoU ≥ 0.10', S2, 500, INK2)], 'honey')
    kit.arrow(ax, [(bcx, 334), (bcx, 352)])
    box(ax, bx0, 352, bw, 50, ['EMA 트래킹', ('α 0.4 · 미관측 2프레임 허용', S2, 500, INK2)], 'honey')
    kit.arrow(ax, [(bcx, 402), (bcx, 438)])
    box(ax, bx0, 438, bw, 52, [('helmetOK · vestOK', S1, 700, INK), ('allOK = 둘 다 착용', S2, 500, INK2)], 'honey', solid=False)
    kit.arrow(ax, [(ax0 + aw, 92), (bx0, 92)])

    # C 관절 추정 — MoveNet 17점 → 관절 각도
    cx0, cw = C[0] + 14, C[1] - 28
    ccx = cx0 + cw / 2
    edge, bg, fill = TINT['blue']
    kit.rbox(ax, cx0, 66, cw, 132, r=8, fc=fill, ec=edge, lw=1.3, z=3)
    skeleton(ax, cx0 + 12, 76, 62, 112, blu)
    stack(ax, cx0 + 90, 132, [('MoveNet', S1, 700, INK), ('17개 키포인트', S2, 500, INK2)], ha='left')
    kit.arrow(ax, [(bx0 + bw, 132), (cx0, 132)])
    kit.arrow(ax, [(ccx, 198), (ccx, 220)])
    kit.rbox(ax, cx0, 220, cw, 180, r=8, fc=WHITE, ec=edge, lw=1.3, z=3)
    hr = [('관절 각도 계산', S1, 700, INK)]
    kit.say(ax, ccx, base(hr, 236), hr, ha='center', z=6)
    bxv, byv = ccx - 18, 292
    a_, c_ = angle_icon(ax, bxv, byv, blu)
    for t, (tx, ty), ha in (('a', (a_[0] - 9, a_[1] + 4), 'right'), ('b', (bxv - 9, byv + 4), 'right'), ('c', (c_[0] + 9, c_[1] + 4), 'left')):
        kit.text(ax, tx, ty + 1, t, S2, 700, blu, ha=ha)
    kit.text(ax, bxv + 16, byv - 9, 'θ', S2, 700, INK, ha='left')
    fr = [('θ = acos(ab·cb / |ab||cb|)', S2, 600, INK)]
    kit.say(ax, ccx, base(fr, 318), fr, ha='center', z=6)
    chw = (cw - 16 - 12) / 3
    for i, t in enumerate(ANG):
        r_, c_i = divmod(i, 3)
        box(ax, cx0 + 8 + c_i * (chw + 6), 332 + r_ * 34, chw, 28, [(t, S2, 600, INK)], 'blue', r=6, lw=1.0, z=4)

    # D 자세 평가 — 버퍼 평균 → RULA · REBA · OWAS, 무게 가중치
    dx0, dw = D[0] + 14, D[1] - 28
    kit.rbox(ax, dx0, 66, dw, 194, r=10, fc=WHITE, ec=plu, lw=1.3, z=2)
    ex0, ew = dx0 + 8, dw - 16
    EV = [(74, 50, ['RULA', ('Table A · B · C', S2, 500, INK2)]),
          (130, 66, ['REBA', ('+ 정적 · 반복 자세', S2, 500, INK2), ('1분 = 2초 × 30', S2, 500, MUTE)]),
          (202, 50, ['OWAS', ('4차원 표 · 1~4등급', S2, 500, INK2)])]
    for y_, h_, rows in EV:
        box(ax, ex0, y_, ew, h_, [(rows[0], S1, 700, INK)] + rows[1:], 'plum')
    bfw = 124
    box(ax, dx0, 284, bfw, 52, ['각도 버퍼 평균', ('평균 각도로 평가', S2, 500, INK2)], 'plum')
    kit.arrow(ax, [(dx0 + bfw / 2, 284), (dx0 + bfw / 2, 260)])
    box(ax, dx0, 356, dw, 52, ['작업물 무게 선택', ('가중치로 반영', S2, 500, INK2)], 'plum', solid=False)
    wx = dx0 + bfw + (dw - bfw) / 2
    kit.arrow(ax, [(wx, 356), (wx, 260)])
    kit.arrow(ax, [(cx0 + cw, 310), (dx0, 310)])

    # E 기록 — 기준 점수 이상이면 캡처 · 화면 라벨
    ex_, ew_ = E[0] + 14, E[1] - 28
    TH = ['RULA ≥ 5', 'REBA ≥ 8', 'OWAS ≥ 3']
    chw_ = 96
    rail = ex_ + chw_ + 16
    for (y_, h_, rows), t in zip(EV, TH):
        cy = y_ + h_ / 2
        box(ax, ex_, cy - 16, chw_, 32, [(t, S1, 700, INK)], 'sage')
        kit.arrow(ax, [(ex0 + ew, cy), (ex_, cy)])
        seg(ax, [(ex_ + chw_, cy), (rail, cy)])
    seg(ax, [(rail, EV[0][0] + EV[0][1] / 2), (rail, 290)])
    kit.arrow(ax, [(rail, 290), (rail, 312)])
    box(ax, ex_, 312, ew_, 52, ['화면 캡처 저장', ('점수와 함께 기록', S2, 500, INK2)], 'sage', solid=False)
    box(ax, ex_, 438, ew_, 52, ['화면 표시', ('Helmet · Vest 라벨', S2, 500, INK2)], 'sage', solid=False)
    # 보호구 착용 상태 → 화면 라벨(짧은 모듈 아래 길)
    kit.arrow(ax, [(bx0 + bw, 464), (ex_, 464)])
    lab = [('보호구 착용 상태', S2, 600, INK2)]
    kit.say(ax, (bx0 + bw + ex_) / 2, base(lab, 446), lab, ha='center', z=6)

    # 앱 꼬리표
    kit.rbox(ax, A[0], 446, A[1], 70, r=12, fc=WHITE, ec=SAFE, lw=1.4, z=2)
    stack(ax, A[0] + A[1] / 2, 481, [('세잎 (SAFE)', S1, 700, '#C4561C'), ('iOS · Swift 앱', S2, 500, INK2)])
    return fig


# ── 휴대폰 세로 그림 ──────────────────────────────────────────────────────────────────────
def arch_sm():
    W = 360
    MX, MW = 12, 324                                # 오른쪽 348 줄은 보호구 상태가 내려가는 길
    IX, IW = MX + 12, MW - 24
    cx = MX + MW / 2
    T = 16
    hon, blu, plu, sag = (TINT[k][0] for k in ('honey', 'blue', 'plum', 'sage'))
    H = 664
    fig, ax = kit.canvas(W, H)

    def mod(y, h, title, tint, sub=None):
        frame(ax, MX, y, MW, h, title, tint, size=T, sub=sub, sub_size=P2)
        return y + h

    def link(y0, y1, x=None):
        kit.arrow(ax, [(x or cx, y0), (x or cx, y1)], head=7)

    # 1 입력
    y = 2
    b = mod(y, 78, '입력', 'stone', sub='추론 중이면 프레임 건너뜀')
    w1 = kit.width('카메라 프레임', P1, 600) + 24
    box(ax, IX, y + 40, w1, 30, [('카메라 프레임', P1, 600, INK)], 'stone')
    bw_ = IW - w1 - 12
    kit.rbox(ax, IX + w1 + 12, y + 40, bw_, 30, r=8, fc=WHITE, ec=SAFE, lw=1.3, z=3)
    rr = [('세잎 (SAFE)', P1, 700, '#C4561C'), ('  iOS · Swift', P2, 500, INK2)]
    kit.say(ax, IX + w1 + 12 + bw_ / 2, base(rr, y + 55), rr, ha='center', z=6)

    # 2 보호구 탐지 — 클래스 · 임계값 → IoU 매칭 → EMA → 착용 판정
    y = b + 14
    link(b, y)
    b = mod(y, 158, '보호구 탐지', 'honey', sub='YOLO · Vision · Core ML')
    kit.rbox(ax, IX, y + 38, IW, 72, r=7, fc=WHITE, ec=hon, lw=1.0, z=3)
    TB = [('사람 0.80', INK2, 'Person'), ('착용 0.60', WEAR, 'Hardhat · Safety Vest'), ('미착용 0.80', NOWEAR, 'NO-Hardhat · NO-Safety Vest')]
    for i, (k, col, v) in enumerate(TB):
        cy = y + 53 + i * 21
        r1 = [(k, P2, 700, col)]
        kit.say(ax, IX + 10, base(r1, cy), r1, z=6)
        r2 = [(v, P1, 600, INK)]
        kit.say(ax, IX + 88, base(r2, cy), r2, z=6)
    it = [('IoU 매칭', 600), ('EMA 트래킹', 600), ('helmetOK · vestOK', 700)]
    ws = [kit.width(t, P1, wt) + 16 for t, wt in it]
    g = (IW - sum(ws)) / 2
    x = IX
    ry = y + 118
    for i, ((t, wt), w) in enumerate(zip(it, ws)):
        box(ax, x, ry, w, 30, [(t, P1, wt, INK)], 'honey', solid=(i < 2))
        if i:
            kit.arrow(ax, [(x - g, ry + 15), (x, ry + 15)], head=6)
        x += w + g
    okx, oky = IX + IW, ry + 15                     # 착용 판정 → 오른쪽 길

    # 3 관절 추정 — 뼈대 · 17점 · 세 점 사잇각 · 각도 6종
    y = b + 14
    link(b, y)
    b = mod(y, 150, '관절 추정', 'blue', sub='MoveNet')
    edge, bg, fill = TINT['blue']
    kit.rbox(ax, IX, y + 38, 62, 104, r=8, fc=fill, ec=edge, lw=1.2, z=3)
    skeleton(ax, IX + 6, y + 44, 50, 92, blu, r=2.2, lw=1.4)
    rx0 = IX + 74
    r1 = [('17개 키포인트', P1, 700, INK), ('  → 관절 각도', P2, 500, INK2)]
    kit.say(ax, rx0, base(r1, y + 48), r1, z=6)
    fr = [('θ = acos(ab·cb / |ab||cb|)', P2, 600, INK)]
    kit.say(ax, rx0, base(fr, y + 70), fr, z=6)
    chw = (IX + IW - rx0 - 12) / 3
    for i, t in enumerate(ANG):
        r_, c_ = divmod(i, 3)
        box(ax, rx0 + c_ * (chw + 6), y + 84 + r_ * 31, chw, 27, [(t, P2, 600, INK)], 'blue', r=6, lw=1.0)

    # 4 자세 평가
    y = b + 14
    link(b, y)
    b = mod(y, 94, '자세 평가', 'plum', sub='버퍼 평균 · 작업물 무게 가중치')
    EVs = [[('RULA', P1, 700, INK)], [('REBA', P1, 700, INK), ('  + 정적 · 반복', P2, 500, INK2)], [('OWAS', P1, 700, INK)]]
    ews = [rw(e) + 22 for e in EVs]
    eg = (IW - sum(ews)) / 2
    ecs = []
    x = IX
    for e, w in zip(EVs, ews):
        box(ax, x, y + 40, w, 44, [e, ('1분 = 2초 × 30', P2, 500, MUTE)] if len(e) > 1 else [e], 'plum', gap=4.5)
        ecs.append(x + w / 2)
        x += w + eg
    ebot = y + 84

    # 5 기록
    y = b + 14
    b = mod(y, 130, '기록', 'sage')
    TH = ['RULA ≥ 5', 'REBA ≥ 8', 'OWAS ≥ 3']
    tws = [kit.width(t, P1, 700) + 16 for t in TH]
    ty = y + 40
    for c_, t, w in zip(ecs, TH, tws):
        x0 = min(max(c_ - w / 2, IX), IX + IW - w)
        box(ax, x0, ty, w, 30, [(t, P1, 700, INK)], 'sage')
        kit.arrow(ax, [(x0 + w / 2, ebot), (x0 + w / 2, ty)], head=7)
    cap = [('화면 캡처 저장', P1, 600, INK)]
    cw_ = rw(cap) + 20
    ly = ty + 50
    ym = ty + 40
    tcs = []
    for c_, w in zip(ecs, tws):
        x0 = min(max(c_ - w / 2, IX), IX + IW - w)
        tcs.append(x0 + w / 2)
        seg(ax, [(x0 + w / 2, ty + 30), (x0 + w / 2, ym)])
    seg(ax, [(tcs[0], ym), (tcs[-1], ym)])
    kit.arrow(ax, [(IX + cw_ / 2, ym), (IX + cw_ / 2, ly)], head=6)
    box(ax, IX, ly, cw_, 32, [cap], 'sage', solid=False)
    dsp = [('화면 표시', P1, 600, INK), ('  Helmet · Vest 라벨', P2, 500, INK2)]
    dw_ = rw(dsp) + 20
    dx_ = IX + IW - dw_
    kit.rbox(ax, dx_, ly, dw_, 32, r=8, fc=WHITE, ec=sag, lw=1.3, z=3)
    kit.say(ax, dx_ + dw_ / 2, base(dsp, ly + 16), dsp, ha='center', z=6)
    # 보호구 착용 상태 — 오른쪽 길로 화면 표시까지
    seg(ax, [(okx, oky), (348, oky), (348, ly + 16)])
    kit.arrow(ax, [(348, ly + 16), (dx_ + dw_, ly + 16)], head=7)
    return fig


def build():
    kit.save(arch(), 'worker-posture-ios-arch.svg')
    kit.save(arch_sm(), 'worker-posture-ios-arch-sm.svg')


if __name__ == '__main__':
    kit.start()
    build()
