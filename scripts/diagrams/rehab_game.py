"""스마트 헬스케어 재활 게임(rehab-game) — 문제에서 수상까지의 과정도.

  rehab-game-arch.svg / -arch-sm.svg
      문제(병동 환자의 재활 = 반복 운동 · 치료 과정이 단조롭게 느껴질 수 있음 · 재활 동작 × 게임 경험으로 참여 유도 방안 탐색)
      → 서비스 개념(대상 · 상호작용 · 목표, 치료 참여를 보조하는 서비스 아이디어)
      → 구현 · Unity × C#(카메라 시점 기반 VR 기기 동작 원리 → 사용자 움직임을 실시간 반영하는 모션 제어 →
        오브젝트 상호작용 · 물리 엔진 · UI → 전체 흐름을 고려한 게임 구조)
      → 성과(2023.08.31 · 2023 스마트헬스케어 SW비교과 경진대회 · 원광대학교 SW중심대학사업단 주최 ·
        우수상(SW중심대학사업단장상) · 장학금 80만 원)
      아래 띠: 재활 동작 × 리듬 게임 → 치료 참여 · 운동 지속

사실의 근거: Notion 프로젝트 페이지(문제 정의 · 서비스 개념), Notion '2023' 수상 정리(스마트헬스케어 항목 — C# · Unity ·
VR 동작 원리 · 실시간 모션 제어 · 상호작용 · 물리 엔진 · UI · 게임 구조), 상장(media/projects/rehab-game/06.webp),
awards.json · projects.json(tools · metrics).
리듬 판정 시간창 · 난이도 조절 · 센서 · 점수 규칙 · 임상 효과는 구현 기록이 없어 그리지 않는다.
글자: 넓은 그림 본문 15 px · 보조 13.5 px 이상, 휴대폰 그림 본문 14 px · 보조 12.5 px 이상.
"""
import math
from matplotlib.patches import Circle, Polygon
from matplotlib.lines import Line2D
import kit
from kit import INK, INK2, MUTE, TINT

WHITE = '#FFFDF9'
ST, HO, BL, SA = 'stone', 'honey', 'blue', 'sage'
ASC, DSC = .78, .08          # 한글 잉크 위 · 아래(글자 크기 비율)


# ── 조각 ────────────────────────────────────────────────────────────────────────────────
def _runs(r):
    return r if isinstance(r, list) else [r]


def say(ax, x, cy, runs, ha='left', z=6):
    """한 줄 — 글 잉크의 위아래 가운데가 cy. 폭을 돌려준다"""
    runs = _runs(runs)
    sz = max(r[1] for r in runs)
    return kit.say(ax, x, cy + (ASC - DSC) / 2 * sz, runs, ha=ha, z=z)


def stack(ax, x, cy, rows, gap=6, ha='center', z=6):
    """여러 줄 — 줄마다 (글, 크기, 굵기, 색) 또는 그 목록. 묶음의 잉크 가운데가 cy"""
    hs = [max(r[1] for r in _runs(row)) * (ASC + DSC) for row in rows]
    y = cy - (sum(hs) + gap * (len(rows) - 1)) / 2
    for row, h in zip(rows, hs):
        sz = max(r[1] for r in _runs(row))
        kit.say(ax, x, y + sz * ASC, _runs(row), ha=ha, z=z)
        y += h + gap


def seg(ax, pts, color=INK2, lw=1.5, ls='-', z=4):
    xs, ys = zip(*pts)
    ax.add_line(Line2D(xs, ys, color=color, lw=lw * kit.PT, ls=ls, zorder=z, solid_capstyle='butt', dash_capstyle='butt'))


def box(ax, x, y, w, h, rows, tint, solid=True, gap=6, lw=1.3, r=8):
    edge, bg, fill = TINT[tint]
    kit.rbox(ax, x, y, w, h, r=r, fc=fill if solid else WHITE, ec=edge, lw=lw, z=3)
    stack(ax, x + w / 2, y + h / 2, rows, gap=gap)


def frame(ax, x, y, w, h, title, tint, sub=None, size=17, sub_size=13.5):
    kit.module(ax, x, y, w, h, title, tint, size=size)
    if sub:
        kit.text(ax, x + 18 + kit.width(title, size, 700) + 10, y + 14 + size, sub, sub_size, 500, MUTE)


def badge(ax, cx, cy, n, color, r=11, size=13.5):
    ax.add_patch(Circle((cx, cy), r, fc=color, ec='none', zorder=6))
    say(ax, cx, cy, [(str(n), size, 700, WHITE)], ha='center', z=7)


def medal(ax, cx, cy, r, color, fill):
    for s in (-1, 1):
        ax.add_patch(Polygon([(cx + s * r * .15, cy), (cx + s * r * .95, cy), (cx + s * r * .75, cy + r * 2.0),
                              (cx + s * r * .45, cy + r * 1.6), (cx + s * r * .15, cy + r * 2.0)],
                             closed=True, fc=color, ec='none', zorder=6))
    ax.add_patch(Circle((cx, cy), r, fc=fill, ec=color, lw=1.6 * kit.PT, zorder=6.5))
    ax.add_patch(Circle((cx, cy), r * .55, fc='none', ec=color, lw=1.1 * kit.PT, zorder=6.6))


def pill(ax, x, cy, s, tint, size=15, pad=16, h=38, weight=700):
    edge, bg, fill = TINT[tint]
    tw = kit.width(s, size, weight)
    kit.rbox(ax, x, cy - h / 2, tw + 2 * pad, h, r=h / 2, fc=fill, ec=edge, lw=1.3, z=3)
    say(ax, x + pad, cy, [(s, size, weight, INK)])
    return tw + 2 * pad


def M(s, size=15, w=700, c=INK):
    return (s, size, w, c)


def S(s, size=13.5, w=500, c=INK2):
    return (s, size, w, c)


# ── 넓은 그림 ──────────────────────────────────────────────────────────────────────────
def wide():
    W, H = 1100, 536
    fig, ax = kit.canvas(W, H)
    T, B = 16, 424
    X = [(16, 214), (258, 240), (526, 320), (874, 210)]
    AY = 238                                    # 모듈 사이 화살표 높이

    # 1. 문제
    x, w = X[0]
    frame(ax, x, T, w, B - T, '문제', ST)
    bx, bw = x + 18, w - 36
    ys = [(68, 88), (194, 88), (320, 88)]
    box(ax, bx, ys[0][0], bw, ys[0][1], [M('병동 환자의 재활'), S('반복 운동 수행이 필요')], ST, solid=False)
    box(ax, bx, ys[1][0], bw, ys[1][1], [M('치료 과정'), S('단조롭게 느껴질 수 있음')], ST)
    box(ax, bx, ys[2][0], bw, ys[2][1], [M('참여를 이끌 방안'), S('재활 동작 × 게임 경험')], ST, solid=False)
    for (y0, h0), (y1, _) in zip(ys, ys[1:]):
        kit.arrow(ax, [(bx + bw / 2, y0 + h0), (bx + bw / 2, y1)], head=8)

    # 2. 서비스 개념
    x, w = X[1]
    frame(ax, x, T, w, B - T, '서비스 개념', HO)
    bx, bw = x + 18, w - 36
    for i, (k, v) in enumerate([('대상', '병동에서 재활하는 환자'), ('상호작용', '재활 활동 → 리듬 게임'), ('목표', '운동 몰입 · 재활 지속')]):
        y = 68 + i * 92
        box(ax, bx, y, bw, 72, [S(k, 13.5, 600, MUTE), M(v)], HO, solid=i != 1, gap=8)
    kit.rbox(ax, bx, 346, 4, 48, r=2, fc=TINT[HO][0], ec='none', lw=0, z=3)
    stack(ax, bx + 16, 370, [S('치료 참여를 보조하는', 14, 600, INK), S('서비스 아이디어', 14, 600, INK)], gap=7, ha='left')

    # 3. 구현 · Unity × C#
    x, w = X[2]
    frame(ax, x, T, w, B - T, '구현', BL, sub='Unity · C#')
    bx, bw = x + 18, w - 36
    rows = [([M('VR 헤드셋'), S('카메라 시점 기반 동작 원리 분석')], False),
            ([M('모션 제어'), S('사용자 움직임을 실시간 반영')], True),
            ([M('Unity 게임'), S('오브젝트 상호작용 · 물리 엔진 · UI')], True),
            ([M('게임 구조 설계'), S('전체 흐름을 고려한 구성')], False)]
    for i, (rr, solid) in enumerate(rows):
        y = 68 + i * 92
        box(ax, bx, y, bw, 64, rr, BL, solid=solid)
        if i:
            kit.arrow(ax, [(bx + bw / 2, y - 28), (bx + bw / 2, y)], head=8)

    # 4. 성과
    x, w = X[3]
    frame(ax, x, T, w, B - T, '성과', SA, sub='2023.08.31')
    bx, bw = x + 18, w - 36
    edge, bg, fill = TINT[SA]
    box(ax, bx, 68, bw, 108, [M('2023 스마트헬스케어'), M('SW비교과 경진대회'), S('원광대학교'), S('SW중심대학사업단 주최')],
        SA, solid=False, gap=5)
    kit.rbox(ax, bx, 196, bw, 132, r=8, fc=fill, ec=edge, lw=1.3, z=3)
    medal(ax, bx + bw / 2, 222, 13, edge, WHITE)
    say(ax, bx + bw / 2, 274, [('우수상', 18, 800, INK)], ha='center')
    say(ax, bx + bw / 2, 302, [S('SW중심대학사업단장상')], ha='center')
    box(ax, bx, 348, bw, 60, [[('장학금 ', 15, 600, INK2), ('80만 원', 17, 800, INK)]], SA, solid=False)

    # 모듈 사이 흐름
    for (x0, w0), (x1, _) in zip(X, X[1:]):
        kit.arrow(ax, [(x0 + w0, AY), (x1, AY)], head=9)

    # 아래 띠 — 핵심 아이디어
    cy = 482
    parts = [('재활 동작', ST), ('리듬 게임', HO), ('치료 참여 · 운동 지속', SA)]
    lab = '핵심 아이디어'
    lw_ = kit.width(lab, 15, 700)
    ws = [kit.width(s, 15, 700) + 32 for s, _ in parts]
    gx, ga = 40, 56                              # '×' 칸 · 화살표 칸
    total = lw_ + 28 + ws[0] + gx + ws[1] + ga + ws[2]
    x = (W - total) / 2
    say(ax, x, cy, [(lab, 15, 700, INK2)])
    x += lw_ + 28
    x += pill(ax, x, cy, parts[0][0], parts[0][1])
    say(ax, x + gx / 2, cy, [('×', 17, 700, INK2)], ha='center')
    x += gx
    x += pill(ax, x, cy, parts[1][0], parts[1][1])
    kit.arrow(ax, [(x + 10, cy), (x + ga - 10, cy)], head=8)
    x += ga
    pill(ax, x, cy, parts[2][0], parts[2][1])
    return fig


# ── 휴대폰 세로 그림 ────────────────────────────────────────────────────────────────────
def phone():
    W = 360
    ms, ss, ts = 14, 12.5, 16
    L, R = 10, 350
    IX, IW = L + 14, R - L - 28
    G = 16                                       # 모듈 사이(화살표)
    rh, rg = 30, 6
    head_ = 38                                   # 모듈 이름 칸

    def m(s, size=ms, w=700, c=INK):
        return (s, size, w, c)

    def s_(s, size=ss, w=500, c=INK2):
        return (s, size, w, c)

    def rows_box(y0, items, tint, key_w):
        """이름 | 설명 두 칸 줄"""
        edge, bg, fill = TINT[tint]
        for i, (k, v, solid) in enumerate(items):
            y = y0 + i * (rh + rg)
            kit.rbox(ax, IX, y, IW, rh, r=7, fc=fill if solid else WHITE, ec=edge, lw=1.2, z=3)
            say(ax, IX + 10, y + rh / 2, [m(k)])
            say(ax, IX + key_w, y + rh / 2, [s_(v)])
        return y0 + len(items) * (rh + rg) - rg

    a0 = 4
    a1 = a0 + head_ + 3 * rh + 2 * rg + 10
    b0 = a1 + G
    b1 = b0 + head_ + 3 * rh + 2 * rg + 10
    c0 = b1 + G
    c1 = c0 + head_ + 52 + 8 + rh + 6 + rh + 10
    d0 = c1 + G
    d1 = d0 + head_ + 58 + 8 + rh + 10
    H = d1 + 4
    assert 520 <= H <= 680, H
    fig, ax = kit.canvas(W, H)

    # 1. 문제
    frame(ax, L, a0, R - L, a1 - a0, '문제', ST, size=ts)
    rows_box(a0 + head_, [('병동 재활', '반복 운동 수행이 필요', False),
                          ('치료 과정', '단조롭게 느껴질 수 있음', True),
                          ('방안 탐색', '재활 동작 × 게임 경험', False)], ST, 96)

    # 2. 서비스 개념
    frame(ax, L, b0, R - L, b1 - b0, '서비스 개념', HO, size=ts, sub='치료 참여 보조', sub_size=ss)
    rows_box(b0 + head_, [('대상', '병동에서 재활하는 환자', False),
                          ('상호작용', '재활 활동 → 리듬 게임', True),
                          ('목표', '운동 몰입 · 재활 지속', False)], HO, 96)

    # 3. 구현
    frame(ax, L, c0, R - L, c1 - c0, '구현', BL, size=ts, sub='Unity · C#', sub_size=ss)
    edge, bg, fill = TINT[BL]
    cw, ga = (IW - 2 * 18) / 3, 18
    y = c0 + head_
    chain = [([m('VR 헤드셋'), s_('카메라 시점')], False), ([m('모션 제어'), s_('실시간 반영')], True),
             ([m('Unity 게임'), s_('C# 구현')], True)]
    for i, (rr, solid) in enumerate(chain):
        x = IX + i * (cw + ga)
        box(ax, x, y, cw, 52, rr, BL, solid=solid, gap=5)
        if i:
            kit.arrow(ax, [(x - ga, y + 26), (x, y + 26)], head=6)
    y += 52 + 8
    kit.rbox(ax, IX, y, IW, rh, r=7, fc=WHITE, ec=edge, lw=1.2, z=3)
    say(ax, IX + IW / 2, y + rh / 2, [s_('Unity — '), s_('오브젝트 상호작용 · 물리 엔진 · UI')], ha='center')
    y += rh + 6
    kit.rbox(ax, IX, y, IW, rh, r=7, fc=WHITE, ec=edge, lw=1.2, z=3)
    say(ax, IX + IW / 2, y + rh / 2, [m('게임 구조 설계'), s_('  전체 흐름을 고려')], ha='center')

    # 4. 성과
    frame(ax, L, d0, R - L, d1 - d0, '성과', SA, size=ts, sub='2023.08.31', sub_size=ss)
    edge, bg, fill = TINT[SA]
    y = d0 + head_
    kit.rbox(ax, IX, y, IW, 58, r=8, fc=fill, ec=edge, lw=1.3, z=3)
    medal(ax, IX + 24, y + 22, 11, edge, WHITE)
    say(ax, IX + 46, y + 19, [('우수상', 16, 800, INK)])
    say(ax, IX + 46, y + 41, [s_('SW중심대학사업단장상')])
    say(ax, IX + IW - 12, y + 29, [('장학금 ', ss, 600, INK2), ('80만 원', 15, 800, INK)], ha='right')
    y += 66
    kit.rbox(ax, IX, y, IW, rh, r=7, fc=WHITE, ec=edge, lw=1.2, z=3)
    say(ax, IX + IW / 2, y + rh / 2, [s_('2023 스마트헬스케어 SW비교과 경진대회')], ha='center')

    # 모듈 사이 흐름
    for y0, y1 in ((a1, b0), (b1, c0), (c1, d0)):
        kit.arrow(ax, [(W / 2, y0), (W / 2, y1)], head=7)
    return fig


def build():
    kit.save(wide(), 'rehab-game-arch.svg')
    kit.save(phone(), 'rehab-game-arch-sm.svg')


if __name__ == '__main__':
    kit.start()
    build()
