"""자작차 동아리 BAJA · EV · Formula(baja-ev-formula) — 제작 흐름도.

  baja-ev-formula-arch.svg / -arch-sm.svg  제작 흐름(2024.03 – 2024.12 · 원광대 기계공학과 자작차 동아리 '메카니즘'):
                                           1 CATIA 설계(프레임 · 주요 부품, 하중 분산 · 공간 배치 · 배선/배관) —도면→
                                           2 가공(선반 · 밀링 · 그라인더 · 용접기, 1mm 단위 정밀 가공) —부품→
                                           3 조립(프레임 · 서스펜션 · 브래킷) —완성 차량→ 4 주행 테스트(BAJA · EV · Formula),
                                           조립 → 설계 되돌림 '설계 – 제작 간극 조율'.
                                           아래: 팀워크 개선(문제: 교류 부족 → 해결: 중간고사 직후 전체 모임 주선 →
                                           결과: 정보 공유 증가 · 부품 간섭 · 조립 순서 사전 조율 · 작업 속도 · 완성도 향상) —조립 순서 조율→ 3 조립,
                                           차종별 중점(BAJA 내구성 · 험지 주행 성능, EV 친환경 동력계 · 배터리 시스템, Formula 고속 주행 · 공기역학).

근거: 조사 결과(alldiag/mobility) baja-ev-formula의 사실 목록 — Notion 2c7faf73…(활동 기간, 정밀 가공 및 장비 운용,
3D CAD 설계, 다종 차량 제작 참여, 문제 상황 · 해결 과정 · 결과), projects.json tools · role, briefs.json troubles.
'모름' 항목 — 동아리 인원, 주로 맡은 차량과 부품 범위, 차량 사양(엔진 · 모터 · 배터리 · 무게 · 프레임 재질 · 서스펜션 형식),
대회 성적과 참가 연도, 모임 날짜 — 은 그리지 않는다.
"""
import math
from matplotlib.patches import Circle
from matplotlib.lines import Line2D
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
import kit
from kit import INK, INK2, MUTE, TINT

WHITE = '#FFFDF9'
DASH = (0, (5, 3))
B, Hn, N = 'blue', 'honey', 'stone'          # 제작 흐름 · 팀워크 · 차종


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

def badge(ax, cx, cy, n, size=13.5, fc=INK, color=WHITE, r=None):
    """번호 동그라미"""
    r = r or size * .85
    ax.add_patch(Circle((cx, cy), r, fc=fc, ec='none', zorder=7))
    a, d = ext(R(str(n), size, 700))
    kit.text(ax, cx, cy + (a - d) / 2, str(n), size, 700, color, ha='center', z=8)


def stage(ax, x, y, w, h, n, title, subs, tint, ts=16, ss=13.5, gap=7):
    """단계 상자 — 첫 줄은 번호 동그라미 + 이름, 아래는 보조 줄"""
    edge, bg, fill = TINT[tint]
    kit.rbox(ax, x, y, w, h, r=8, fc=fill, ec=edge, lw=1.3, z=3)
    rows = [R(title, ts, 700)] + [R(s, ss, 500, INK2) for s in subs]
    ex = [ext(r) for r in rows]
    tot = sum(a + d for a, d in ex) + gap * (len(rows) - 1)
    cy = y + h / 2
    yy = cy - tot / 2
    bd = ts * 1.3                                    # 동그라미 지름
    tw = kit.width(title, ts, 700)
    gx = x + w / 2 - (bd + 8 + tw) / 2
    for i, (r, (a, d)) in enumerate(zip(rows, ex)):
        if i == 0:
            kit.say(ax, gx + bd + 8, yy + a, r, z=6)
            badge(ax, gx + bd / 2, yy + (a + d) / 2, n, size=14, fc=edge, r=bd / 2)
        else:
            kit.say(ax, x + w / 2, yy + a, r, ha='center', z=6)
        yy += a + d + gap


STAGES = [('CATIA 설계', ['프레임 · 주요 부품', '하중 분산 · 공간 배치', '배선 · 배관 고려']),
          ('가공', ['선반 · 밀링', '그라인더 · 용접기', '1mm 단위 정밀 가공']),
          ('조립', ['프레임 · 서스펜션 · 브래킷']),
          ('주행 테스트', ['BAJA · EV · Formula'])]
FLOW = ['도면', '부품', '완성 차량']
CARS = [('BAJA', '오프로드 내연기관', '내구성 · 험지 주행 성능'),
        ('EV', '전기', '친환경 동력계 · 배터리 시스템'),
        ('Formula', '레이싱', '고속 주행 · 공기역학')]
TEAM = [('문제', '교류 부족', ['팀 구성 약 2달, 서로 이름도 모름', '분담 비효율 · 중복 제작 · 일정 지연']),
        ('해결', '전체 모임 주선', ['중간고사 직후', '작업 이야기 · 관심사 · 경험 공유']),
        ('결과', '정보 공유 증가', ['부품 간섭 · 조립 순서 사전 조율', '작업 속도 · 완성도 향상'])]


# ── 1. 제작 흐름(넓은 그림) ──────────────────────────────────────────────────────────────
def arch_wide():
    W, H = 1100, 544
    fig, ax = kit.canvas(W, H)
    ms, ss, ts = 15, 13.5, 17
    m0, m1 = 16, 236                         # 제작 흐름 모듈
    b0, b1 = 270, 528                        # 아랫줄 모듈
    frame(ax, 16, m0, W - 32, m1 - m0, '제작 흐름', B, size=ts,
          sub='2024.03 – 2024.12 · 원광대 기계공학과 자작차 동아리 메카니즘')
    sw, sg = 204, 72
    sy, sh = 62, 112
    xs = [34 + i * (sw + sg) for i in range(4)]
    cy = sy + sh / 2
    for i, (x, (t, subs)) in enumerate(zip(xs, STAGES)):
        stage(ax, x, sy, sw, sh, i + 1, t, subs, B)
        if i:
            arw(ax, [(xs[i - 1] + sw, cy), (x, cy)])
            label(ax, x - sg / 2, cy - 15, FLOW[i - 1])
    # 조립 → 설계 되돌림(점선) — 이름 자리에서 선을 끊는다
    ry = sy + sh + 32
    s3x = xs[2] + 44
    s1c = xs[0] + sw / 2
    lab = '설계 – 제작 간극 조율'
    lw_ = kit.width(lab, ss, 600)
    lcx = xs[1] + sw / 2
    edge = TINT[B][0]
    ax.add_line(Line2D([s3x, s3x, lcx + lw_ / 2 + 10], [sy + sh, ry, ry], color=edge, lw=1.6 * kit.PT, ls=(0, (4, 3)), zorder=4))
    kit.arrow(ax, [(lcx - lw_ / 2 - 10, ry), (s1c, ry), (s1c, sy + sh)], color=edge, ls=(0, (4, 3)))
    ax._arrows = getattr(ax, '_arrows', []) + [[(s3x, sy + sh), (s1c, sy + sh)]]
    label(ax, lcx, ry, lab, ss, 600, edge)

    # 팀워크 개선
    tx1 = 772
    frame(ax, 16, b0, tx1 - 16, b1 - b0, '팀워크 개선', Hn, size=ts, sub='팀장이 아니었지만 직접 주선')
    tw, tg = 210, (tx1 - 16 - 36 - 3 * 210) / 2
    ty, th = b0 + 84, 118
    txs = [34 + i * (tw + tg) for i in range(3)]
    for i, (x, (k, t, subs)) in enumerate(zip(txs, TEAM)):
        label(ax, x + tw / 2, ty - 18, k, ss, 700, TINT[Hn][0])
        box(ax, x, ty, tw, th, [R(t, 16, 700)] + [R(s, ss, 500, INK2) for s in subs], Hn, gap=9)
        if i:
            arw(ax, [(txs[i - 1] + tw, ty + th / 2), (x, ty + th / 2)])
    # 결과 → 3 조립
    ax_ = xs[2] + sw - 50
    arw(ax, [(ax_, ty), (ax_, sy + sh)])
    label(ax, ax_ + 10, (m1 + b0) / 2, '조립 순서 조율', ha='left')

    # 차종별 중점
    cx0 = tx1 + 24
    frame(ax, cx0, b0, W - 16 - cx0, b1 - b0, '차종별 중점', N, size=ts)
    cw = W - 16 - cx0 - 36
    ch, cg = 58, 12
    cy0 = b0 + 54
    for i, (name, kind, focus) in enumerate(CARS):
        y = cy0 + i * (ch + cg)
        edge_, bg_, fill_ = TINT[N]
        kit.rbox(ax, cx0 + 18, y, cw, ch, r=8, fc=WHITE, ec=edge_, lw=1.3, z=3)
        stack(ax, cx0 + 34, y + ch / 2, [[(name, 16, 700, INK), ('  ' + kind, ss, 500, MUTE)], R(focus, ss, 500, INK2)], gap=7, ha='left')
    # 4 주행 테스트 → 차종
    dx = xs[3] + sw / 2
    arw(ax, [(dx, sy + sh), (dx, b0)])
    label(ax, dx + 10, (m1 + b0) / 2, '3종 차량', ha='left')
    return fig


# ── 1-sm. 제작 흐름(휴대폰 세로) ─────────────────────────────────────────────────────────
def arch_phone():
    W = 360
    ms, ss, ts = 14, 12.5, 16
    L, Rr = 22, 338
    ix, iw = L + 16, Rr - L - 32
    lane = 350
    band = 27
    m0 = 6
    rh, rg = 45, 12
    m1 = m0 + 44 + 4 * rh + 3 * rg + 12
    c0 = m1 + band
    c1 = c0 + 44 + 3 * 29 + 2 * 6 + 12
    t0 = c1 + band
    t1 = t0 + 44 + 3 * 34 + 2 * 12 + 12
    H = t1 + 6
    assert 520 <= H <= 680, H
    fig, ax = kit.canvas(W, H)

    frame(ax, L, m0, Rr - L, m1 - m0, '제작 흐름', B, size=ts, sub='2024.03 – 12 · 동아리 메카니즘', sub_size=ss)
    subs = [['하중 분산 · 공간 배치 · 배선/배관'], ['선반 · 밀링 · 그라인더 · 용접기'], ['설계 – 제작 간극 조율'], ['BAJA · EV · Formula 3종']]
    heads = ['프레임 · 주요 부품', '1mm 단위 정밀', '프레임 · 서스펜션 · 브래킷', None]
    edge, bg, fill = TINT[B]
    ys = []
    for i, ((t, _), sb, hd) in enumerate(zip(STAGES, subs, heads)):
        y = m0 + 44 + i * (rh + rg)
        ys.append(y)
        kit.rbox(ax, ix, y, iw, rh, r=7, fc=fill, ec=edge, lw=1.2, z=3)
        badge(ax, ix + 20, y + rh / 2, i + 1, size=12.5, fc=edge, r=10)
        r1 = [(t, ms, 700, INK)] + ([('  ' + hd, ss, 500, INK2)] if hd else [])
        stack(ax, ix + 40, y + rh / 2, [r1, R(sb[0], ss, 500, INK2)], gap=5, ha='left')
        if i:
            arw(ax, [(ix + 20, ys[i - 1] + rh), (ix + 20, y)], head=7)

    # 차종별 중점
    frame(ax, L, c0, Rr - L, c1 - c0, '차종별 중점', N, size=ts)
    for i, (name, kind, focus) in enumerate(CARS):
        y = c0 + 44 + i * 35
        kit.rbox(ax, ix, y, iw, 29, r=7, fc=WHITE, ec=TINT[N][0], lw=1.2, z=3)
        runs = [(name, ms, 700, INK), ('  ' + focus, ss, 500, INK2)]
        a, d = ext(runs)
        kit.say(ax, ix + 12, y + 14.5 + (a - d) / 2, runs, z=6)
    dx = 200
    arw(ax, [(dx, ys[3] + rh), (dx, c0)], head=7)
    label(ax, dx + 9, (m1 + c0) / 2, '3종 차량', ss, ha='left')

    # 팀워크 개선
    frame(ax, L, t0, Rr - L, t1 - t0, '팀워크 개선', Hn, size=ts, sub='팀장이 아니었지만 직접 주선', sub_size=ss)
    rows = [[('교류 부족', ms, 700, INK), ('  팀 구성 약 2달', ss, 500, INK2)],
            [('전체 모임 주선', ms, 700, INK), ('  중간고사 직후', ss, 500, INK2)],
            [('정보 공유', ms, 700, INK), ('  부품 간섭 · 조립 순서 조율', ss, 500, INK2)]]
    he, hb, hf = TINT[Hn]
    tys = []
    for i, r in enumerate(rows):
        y = t0 + 44 + i * 46
        tys.append(y)
        kit.rbox(ax, ix, y, iw, 34, r=7, fc=hf, ec=he, lw=1.2, z=3)
        a, d = ext(r)
        kit.say(ax, ix + 12, y + 17 + (a - d) / 2, r, z=6)
        if i:
            arw(ax, [(ix + 40, tys[i - 1] + 34), (ix + 40, y)], head=7)
    # 정보 공유 → 3 조립(오른쪽 길)
    y3 = ys[2] + rh / 2
    yt = tys[2] + 17
    arw(ax, [(ix + iw, yt), (lane, yt), (lane, y3), (ix + iw, y3)], head=7)
    label(ax, lane - 9, (c1 + t0) / 2, '조립 순서 조율', ss, ha='right')
    return fig


def build():
    kit.save(arch_wide(), 'baja-ev-formula-arch.svg')
    kit.save(arch_phone(), 'baja-ev-formula-arch-sm.svg')
