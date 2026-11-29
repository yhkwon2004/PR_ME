"""이동형 의료차량 제안(ev-medical) — 제안 흐름도(2024 · 2025 두 줄).

  ev-medical-arch.svg / -arch-sm.svg  2024 자율주행 로봇제작 및 스마트 모빌리티 아이디어 경진대회(원광모빌리티 5인 · 우수상 2024.08.31):
                                      투석 치료가 어려운 환자(지방 고등급 의료기관 부족) → 실측 EV 3D 모델링(Fusion 360 ·
                                      침상 · 장비 캐비닛 · 후면 개방부) → 도입 가능성 계산(전력 소모량 · 배터리 용량 · 이동 거리)
                                      → 이동 의료 차량 서비스(이동형 헌혈 차량과 비슷한 개념) ⇢ 기대효과(의료 접근성 향상 ·
                                      환자 편의성 증대).
                                      2025 JST 공유대학 미래수송기기 아이디어 해커톤(기계공학과 협업 · 전주 · 약 35명 · 우수상 2025.02.14):
                                      심부전 환자(환자 상태를 고려한 공간 · 이송 · 응급 대응) → 차량 구조 · 구동 메커니즘 설계
                                      (EV 구조 기반) → 이동형 의료차량 시스템(이송 · 응급 치료 · 자율주행이 가능한 아이디어).
                                      아래: 임상 적용 · 성능 검증 전의 제안 단계.

근거: 조사 결과(alldiag/mobility) ev-medical의 사실 목록 — Notion cccfaf73… · 2024/2025 수상 정리, 상장(award-2024-08-31 ·
award-2025-02-14), JST 보도, 사진 01 · 02(Fusion 360 'ST1 v1' 모델), briefs.json problem · team.
'모름' 항목 — 본인 담당 범위, 2025 팀 구성, 실측 EV 차종, 계산값 · 계산식, '자율주행 가능' 기능 범위 — 은 그리지 않는다.
2024안과 2025안은 같은 주제의 두 대회로만 나란히 놓고, 한쪽이 다른 쪽에서 이어졌다는 화살표는 긋지 않는다.
"""
from matplotlib.patches import Circle, Polygon
from matplotlib.lines import Line2D
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
import kit
from kit import INK, INK2, MUTE, TINT

WHITE = '#FFFDF9'
DASH = (0, (5, 3))
B, P, S = 'blue', 'plum', 'sage'          # 2024 · 2025 · 기대효과


# ── 공용 조각 ────────────────────────────────────────────────────────────────────────────
def ext(runs):
    """한 줄 글(runs)의 잉크 위(asc) · 아래(desc) 높이"""
    asc = desc = 0
    for t, sz, wt, _ in runs:
        e = TextPath((0, 0), t, size=sz, prop=FontProperties(family='Pretendard', weight=kit.ic.WEIGHT[wt])).get_extents()
        asc, desc = max(asc, e.y1), max(desc, -e.y0)
    return asc, desc


def stack(ax, x, cy, rows, gap=7, ha='center'):
    """여러 줄(각 줄은 runs)을 잉크 기준으로 cy 가운데에 — 줄 사이 잉크 간격 gap"""
    ex = [ext(r) for r in rows]
    tot = sum(a + d for a, d in ex) + gap * (len(rows) - 1)
    y = cy - tot / 2
    for r, (a, d) in zip(rows, ex):
        kit.say(ax, x, y + a, r, ha=ha, z=6)
        y += a + d + gap
    return tot


def R(s, size=15, weight=600, color=INK):
    return [(s, size, weight, color)]


def box(ax, x, y, w, h, rows, tint, solid=True, gap=7, r=8):
    edge, bg, fill = TINT[tint]
    kit.rbox(ax, x, y, w, h, r=r, fc=fill if solid else WHITE, ec=edge, lw=1.3, z=3)
    stack(ax, x + w / 2, y + h / 2, rows, gap)


def frame(ax, x, y, w, h, title, tint, size=17, sub=None, sub_size=13.5):
    """kit.module + 이름 옆 작은 글(sub)"""
    kit.module(ax, x, y, w, h, title, tint, size=size)
    if sub:
        kit.text(ax, x + 18 + kit.width(title, size, 700) + 10, y + 14 + size, sub, sub_size, 500, MUTE)


def head_cy(y, size=17):
    """모듈 이름 줄의 잉크 가운데 높이"""
    a, d = ext(R('대회', size, 700))
    return y + 14 + size - (a - d) / 2


def pill(ax, x, cy, runs, fc=INK, ha='left', pad=11):
    """어두운 알약 — 글 위아래 8.5 px"""
    w = sum(kit.width(t, sz, wt) for t, sz, wt, _ in runs) + 2 * pad
    a, d = ext(runs)
    h = a + d + 17
    x0 = x - w if ha == 'right' else x - w / 2 if ha == 'center' else x
    kit.rbox(ax, x0, cy - h / 2, w, h, r=h / 2, fc=fc, ec='none', lw=0, z=7)
    kit.say(ax, x0 + pad, cy + (a - d) / 2, runs, z=8)
    return x0, w, h


def label(ax, x, cy, s, size=13.5, weight=600, color=INK2, ha='center'):
    a, d = ext(R(s, size, weight))
    kit.text(ax, x, cy + (a - d) / 2, s, size, weight, color, ha=ha)


def arw(ax, pts, **kw):
    kit.arrow(ax, pts, **kw)
    if not hasattr(ax, '_arrows'):
        ax._arrows = []
    ax._arrows.append(pts)


def lead(ax, pts):
    """그림 풀이 지시선 — 가는 선 + 시작점(그림 쪽) 점"""
    xs, ys = zip(*pts)
    ax.add_line(Line2D(xs, ys, color=INK2, lw=1.0 * kit.PT, zorder=9))
    ax.add_patch(Circle(pts[0], 2.6, fc=INK2, ec='none', zorder=9.1))


# ── 그림 기호 ──────────────────────────────────────────────────────────────────────────

Y24 = [('투석 치료가 어려운 환자', ['지방 고등급 의료기관 부족']),
       ('실측 EV 3D 모델링', ['Fusion 360', '내부 구조 재구현']),
       ('도입 가능성 계산', ['전력 소모량 · 배터리 용량', '이동 거리']),
       ('이동 의료 차량 서비스', ['이동형 헌혈 차량과', '비슷한 개념'])]
Y25 = [('심부전 환자', ['환자 상태를 고려한 공간', '이송 · 응급 대응']),
       ('차량 구조 · 구동 메커니즘 설계', ['기계공학과 협업 · EV 구조 기반']),
       ('이동형 의료차량 시스템', ['심부전 환자 이송 · 응급 치료', '자율주행이 가능한 아이디어'])]


def lead(ax, pts):
    """그림 풀이 지시선 — 가는 선 + 시작점(그림 쪽) 점"""
    xs, ys = zip(*pts)
    ax.add_line(Line2D(xs, ys, color=INK2, lw=1.0 * kit.PT, zorder=9))
    ax.add_patch(Circle(pts[0], 2.4, fc=INK2, ec='none', zorder=9.1))


def van(ax, x, y, s=1.0):
    """옆을 잘라 본 의료 EV 기호(앞이 왼쪽) — 운전석 · 장비 캐비닛 · 침상 · 열린 뒤쪽(점선).
    사진 01 · 02의 'ST1 v1' 모델 구성을 나타내는 기호일 뿐 치수가 아니다. 지시선 시작점을 돌려준다"""
    P_ = lambda X, Y: (x + X * s, y + Y * s)
    be, bbg, bf = TINT[B]
    ne, nbg, nf = TINT['stone']
    he, hbg, hf = TINT['honey']
    # 짐칸 안쪽 바탕
    ax.add_patch(Polygon([P_(80, 4), P_(214, 4), P_(214, 58), P_(80, 58)], closed=True, fc=bbg, ec='none', zorder=3.1))
    # 차체 윤곽(뒤쪽은 열림)
    out = [(214, 58), (14, 58), (8, 42), (12, 32), (40, 25), (62, 4), (214, 4)]
    ax.add_line(Line2D(*zip(*[P_(*q) for q in out]), color=INK2, lw=1.5 * kit.PT, zorder=3.6, solid_joinstyle='round'))
    ax.add_patch(Polygon([P_(*q) for q in out], closed=True, fc=WHITE, ec='none', zorder=3.0))
    ax.add_line(Line2D(*zip(P_(214, 4), P_(214, 58)), color=INK2, lw=1.3 * kit.PT, ls=(0, (3, 3)), zorder=3.6))
    # 운전석 칸막이 · 바닥 · 앞 유리
    ax.add_line(Line2D(*zip(P_(80, 4), P_(80, 58)), color=INK2, lw=1.2 * kit.PT, zorder=3.6))
    ax.add_line(Line2D(*zip(P_(80, 50), P_(214, 50)), color=INK2, lw=1.0 * kit.PT, zorder=3.6))
    ax.add_patch(Polygon([P_(44, 27), P_(62, 9), P_(72, 9), P_(72, 27)], closed=True, fc=bf, ec=be, lw=1.0 * kit.PT, zorder=3.5))
    # 장비 캐비닛 · 침상(+ 베개)
    kit.rbox(ax, *P_(86, 10), 16 * s, 40 * s, r=2, fc=hf, ec=he, lw=1.0, z=3.7)
    for k in (18, 26):
        ax.add_patch(Circle(P_(94, k), 1.6 * s, fc=he, ec='none', zorder=3.8))
    kit.rbox(ax, *P_(112, 37), 84 * s, 13 * s, r=2, fc=nf, ec=ne, lw=1.0, z=3.7)
    kit.rbox(ax, *P_(184, 31), 11 * s, 6 * s, r=2, fc=WHITE, ec=ne, lw=.9, z=3.8)
    # 바퀴 · 바닥
    for wx in (40, 176):
        ax.add_patch(Circle(P_(wx, 60), 12 * s, fc=INK2, ec='none', zorder=3.9))
        ax.add_patch(Circle(P_(wx, 60), 4.5 * s, fc=nf, ec='none', zorder=4.0))
    ax.add_line(Line2D(*zip(P_(0, 72), P_(222, 72)), color=ne, lw=1.0 * kit.PT, zorder=2.9))
    return {'rear': P_(214, 4), 'cab': P_(102, 26), 'bed': P_(196, 47)}


def rows(t, subs, ms=15, ss=13.5):
    return [R(t, ms, 700)] + [R(s, ss, 500, INK2) for s in subs]


# ── 1. 제안 흐름(넓은 그림) ──────────────────────────────────────────────────────────────
def arch_wide():
    W, H = 1100, 560
    fig, ax = kit.canvas(W, H)
    ms, ss, ts = 15, 13.5, 17
    cw, cg = 225, 44
    xs = [34 + i * (cw + cg) for i in range(4)]

    # ── 2024
    l0, l1 = 16, 300
    frame(ax, 16, l0, W - 32, l1 - l0, '2024 · 자율주행 로봇제작 및 스마트 모빌리티 아이디어 경진대회', B, size=ts, sub='원광모빌리티 5인')
    pill(ax, W - 16 - 18, head_cy(l0, ts), [('우수상', ss, 700, WHITE), ('  2024.08.31', ss, 500, '#DCE6EE')], fc=TINT[B][0], ha='right')
    by, bh = l0 + 52, 100
    for i, (x, (t, subs)) in enumerate(zip(xs, Y24)):
        box(ax, x, by, cw, bh, rows(t, subs), B, gap=8)
        if i:
            arw(ax, [(xs[i - 1] + cw, by + bh / 2), (x, by + bh / 2)])
    # 실측 EV 모델의 실내 구성 — 3D 모델링 상자에서 점선
    py0, py1 = by + bh + 24, l1 - 16
    px0, px1 = xs[0], xs[1] + cw
    kit.rbox(ax, px0, py0, px1 - px0, py1 - py0, r=8, fc=WHITE, ec=TINT[B][0], lw=1.3, z=2.5)
    kit.text(ax, px0 + 16, py0 + 26, 'ST1 v1 모델', ss, 700, INK2)
    kit.text(ax, px0 + 16, py0 + 46, '실내 구성', ss, 500, MUTE)
    vx = px0 + 112
    pts = van(ax, vx, py0 + 12, s=1.0)
    colx = vx + 214 + 44
    for key, name in (('rear', '후면 개방부'), ('cab', '장비 캐비닛'), ('bed', '침상')):
        qx, qy = pts[key]
        lead(ax, [(qx, qy), (colx - 8, qy)])
        label(ax, colx, qy, name, 15, 600, INK, ha='left')
    c2 = xs[1] + cw / 2
    arw(ax, [(c2, by + bh), (c2, py0)], ls=(0, (4, 3)), color=TINT[B][0])
    # 기대효과
    se, sb, sf = TINT[S]
    eh = 40
    ey = (py0 + py1) / 2 - eh / 2
    runs = [('기대효과', ss, 700, se), ('   의료 접근성 향상 · 환자 편의성 증대', ms, 600, INK)]
    ew = sum(kit.width(t, sz, wt) for t, sz, wt, _ in runs) + 36
    ex0 = xs[3] + cw - ew
    kit.rbox(ax, ex0, ey, ew, eh, r=8, fc=sf, ec=se, lw=1.3, z=3)
    a, d = ext(runs)
    kit.say(ax, ex0 + 18, ey + eh / 2 + (a - d) / 2, runs, z=6)
    c4 = xs[3] + cw / 2
    arw(ax, [(c4, by + bh), (c4, ey)], ls=(0, (4, 3)), color=se)

    # ── 2025
    m0, m1 = 322, 506
    frame(ax, 16, m0, W - 32, m1 - m0, '2025 · JST 공유대학 미래수송기기 아이디어 해커톤', P, size=ts, sub='기계공학과 협업 · 전주 · 약 35명 참가')
    pill(ax, W - 16 - 18, head_cy(m0, ts), [('우수상', ss, 700, WHITE), ('  2025.02.14', ss, 500, '#EADCEE')], fc=TINT[P][0], ha='right')
    my, mh = m0 + 52, 104
    spans = [(xs[0], cw), (xs[1], 2 * cw + cg), (xs[3], cw)]
    for i, ((x, w), (t, subs)) in enumerate(zip(spans, Y25)):
        box(ax, x, my, w, mh, rows(t, subs), P, gap=8)
        if i:
            px, pw = spans[i - 1]
            arw(ax, [(px + pw, my + mh / 2), (x, my + mh / 2)])

    # ── 단계
    label(ax, W / 2, 532, '임상 적용 · 성능 검증 전의 제안 단계', ss, 500, MUTE)
    return fig


# ── 1-sm. 제안 흐름(휴대폰 세로) ─────────────────────────────────────────────────────────
def arch_phone():
    W = 360
    ms, ss, ts = 14, 12.5, 16
    L, Rr = 22, 338
    ix, iw = L + 16, Rr - L - 32
    hd = 64                                  # 모듈 위 끝 → 첫 상자(이름 줄 + 날짜 줄)
    rh, rg = 46, 14
    l0 = 6
    l1 = l0 + hd + 4 * rh + 3 * rg + 22 + 32 + 12
    m0 = l1 + 14
    m1 = m0 + hd + 3 * rh + 2 * rg + 12
    H = m1 + 40
    assert 520 <= H <= 680, H
    fig, ax = kit.canvas(W, H)

    def lane(y0, y1, title, tint, when):
        frame(ax, L, y0, Rr - L, y1 - y0, title, tint, size=ts)
        edge = TINT[tint][0]
        pill(ax, Rr - 16, head_cy(y0, ts), R('우수상', ss, 700, WHITE), fc=edge, ha='right')
        kit.text(ax, L + 18, y0 + 52, when, ss, 500, MUTE)

    def row(y, t, sub, tint):
        edge, bg, fill = TINT[tint]
        kit.rbox(ax, ix, y, iw, rh, r=7, fc=fill, ec=edge, lw=1.2, z=3)
        stack(ax, ix + 14, y + rh / 2, [R(t, ms, 700), R(sub, ss, 500, INK2)], gap=6, ha='left')

    # 2024
    lane(l0, l1, '2024 아이디어 경진대회', B, '2024.08.31 · 원광모빌리티 5인')
    subs = ['지방 고등급 의료기관 부족', 'Fusion 360 · 침상 · 장비 캐비닛', '전력 소모량 · 배터리 용량 · 이동 거리', '이동형 헌혈 차량과 비슷한 개념']
    ys = []
    for i, ((t, _), sb) in enumerate(zip(Y24, subs)):
        y = l0 + hd + i * (rh + rg)
        ys.append(y)
        row(y, t, sb, B)
        if i:
            arw(ax, [(ix + 28, ys[i - 1] + rh), (ix + 28, y)], head=7)
    se, sb_, sf = TINT[S]
    ey = ys[3] + rh + 22
    kit.rbox(ax, ix, ey, iw, 32, r=7, fc=sf, ec=se, lw=1.2, z=3)
    runs = [('기대효과', ss, 700, se), ('  의료 접근성 · 환자 편의성 향상', 13, 600, INK)]
    a, d = ext(runs)
    kit.say(ax, ix + 12, ey + 16 + (a - d) / 2, runs, z=6)
    arw(ax, [(ix + iw - 40, ys[3] + rh), (ix + iw - 40, ey)], head=7, ls=(0, (4, 3)), color=se)

    # 2025
    lane(m0, m1, '2025 JST 해커톤', P, '2025.02.14 · 기계공학과 협업 · 전주')
    subs = ['환자 상태를 고려한 공간 · 응급 대응', '기계공학과 협업 · EV 구조 기반', '이송 · 응급 치료 · 자율주행 아이디어']
    ys = []
    for i, ((t, _), sb) in enumerate(zip(Y25, subs)):
        y = m0 + hd + i * (rh + rg)
        ys.append(y)
        row(y, t, sb, P)
        if i:
            arw(ax, [(ix + 28, ys[i - 1] + rh), (ix + 28, y)], head=7)

    label(ax, W / 2, m1 + 20, '임상 적용 · 성능 검증 전의 제안 단계', ss, 500, MUTE)
    return fig


def build():
    kit.save(arch_wide(), 'ev-medical-arch.svg')
    kit.save(arch_phone(), 'ev-medical-arch-sm.svg')
